"""Continuous capture: measures levels all the time and writes files on request."""

import fcntl
import logging
import os
import select
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass

import numpy as np

from wav import FRAME_BYTES, RATE, WavWriter

log = logging.getLogger(__name__)

BLOCK_FRAMES = RATE // 10
BLOCK_BYTES = BLOCK_FRAMES * FRAME_BYTES
FULL_SCALE = 32768
CLIP_LEVEL = 32760  # the converter flattens at the limit, so anything this high is clipping
CLIP_HOLD = 3.0  # seconds the warning and peak reading stay up
SYNC_INTERVAL = 5.0  # most audio a power cut can lose
STALL_TIMEOUT = 3.0
RETRY_DELAY = 2.0
RESERVE_BYTES = 200 * 1024 * 1024
MAX_FILE_FRAMES = 3 * 3600 * RATE  # stays under 2 GB, which every WAV reader accepts
PIPE_BYTES = 1024 * 1024  # about 6 s of audio, to ride out slow card writes


def arecord_command(device):
    return ["arecord", "-q", "-D", device, "-t", "raw", "-f", "S16_LE", "-c", "2",
            "-r", str(RATE), "--buffer-time=1000000", "--period-time=100000"]


@dataclass
class Status:
    device_ok: bool
    recording: bool
    elapsed: float  # seconds recorded since REC was pressed
    remaining: float  # seconds that still fit on the card
    levels: tuple  # peak left and right since the last status, 0 to 1
    peak: float  # held peak, 0 to 1
    clipping: bool
    clip_count: int  # tenths of a second that clipped since REC was pressed
    error: str
    saved: str  # name of the last finished file


class Recorder:
    def __init__(self, directory, command, clock_ok, reserve_bytes=RESERVE_BYTES,
                 max_file_frames=MAX_FILE_FRAMES):
        self._directory = directory
        self._command = command
        self._clock_ok = clock_ok
        self._reserve = reserve_bytes
        self._max_frames = max_file_frames
        self._lock = threading.Lock()
        self._quit = threading.Event()
        self._writer = None
        self._synced_at = 0.0
        self._space_checked_at = 0.0
        self._wanted = False
        self._device_ok = False
        self._frames = 0
        self._levels = (0.0, 0.0)
        self._peak = 0.0
        self._peak_at = 0.0
        self._clipped_at = None
        self._clip_count = 0
        self._error = ""
        self._saved = ""
        self._free = shutil.disk_usage(directory).free
        self._thread = threading.Thread(target=self._run, name="capture")

    # Called from the main thread

    def open(self):
        self._thread.start()

    def close(self):
        """Save any active recording and stop capturing."""
        self._quit.set()
        self._thread.join()

    def start(self):
        with self._lock:
            if self._wanted:
                return
            self._error = ""
            if self._free <= self._reserve:
                self._error = "CARD FULL"
                return
            self._frames = self._clip_count = 0
            self._saved = ""
            self._wanted = True

    def stop(self):
        with self._lock:
            self._wanted = False
            self._error = ""

    def status(self):
        now = time.monotonic()
        with self._lock:
            levels, self._levels = self._levels, (0.0, 0.0)
            return Status(
                device_ok=self._device_ok,
                recording=self._wanted,
                elapsed=self._frames / RATE,
                remaining=max(0, self._free - self._reserve) / (RATE * FRAME_BYTES),
                levels=levels,
                peak=self._peak if now - self._peak_at < CLIP_HOLD else max(levels),
                clipping=self._clipped_at is not None and now - self._clipped_at < CLIP_HOLD,
                clip_count=self._clip_count,
                error=self._error,
                saved=self._saved,
            )

    # Capture thread

    def _run(self):
        while not self._quit.is_set():
            try:
                self._capture()
            except Exception:
                log.exception("Capture failed")
            with self._lock:
                self._device_ok = False
            # REC stays requested, so recording resumes in a new file if the device returns.
            self._finish_file()
            self._quit.wait(RETRY_DELAY)

    def _capture(self):
        process = subprocess.Popen(self._command, stdout=subprocess.PIPE, bufsize=0)
        try:
            if hasattr(fcntl, "F_SETPIPE_SZ"):
                fcntl.fcntl(process.stdout, fcntl.F_SETPIPE_SZ, PIPE_BYTES)
            while not self._quit.is_set():
                block = self._read_block(process.stdout.fileno())
                if block is None:
                    return
                self._measure(block)
                self._store(block)
        finally:
            process.terminate()
            try:
                process.wait(2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            process.stdout.close()

    @staticmethod
    def _read_block(fd):
        block = bytearray()
        while len(block) < BLOCK_BYTES:
            if not select.select([fd], [], [], STALL_TIMEOUT)[0]:
                log.warning("Audio device stopped sending data")
                return None
            data = os.read(fd, BLOCK_BYTES - len(block))
            if not data:
                return None
            block += data
        return block

    def _measure(self, block):
        samples = np.frombuffer(block, dtype="<i2").reshape(-1, 2)
        peaks = np.maximum(samples.max(axis=0).astype(int), -samples.min(axis=0).astype(int))
        left, right = (float(peak) / FULL_SCALE for peak in peaks)
        loudest = max(left, right)
        now = time.monotonic()
        with self._lock:
            self._device_ok = True
            self._levels = (max(self._levels[0], left), max(self._levels[1], right))
            if loudest >= self._peak or now - self._peak_at >= CLIP_HOLD:
                self._peak, self._peak_at = loudest, now
            if peaks.max() >= CLIP_LEVEL:
                self._clipped_at = now
                if self._wanted:
                    self._clip_count += 1

    def _store(self, block):
        now = time.monotonic()
        try:
            if now - self._space_checked_at >= SYNC_INTERVAL:
                self._space_checked_at = now
                free = shutil.disk_usage(self._directory).free
                with self._lock:
                    self._free = free
                    if self._wanted and free <= self._reserve:
                        self._wanted = False
                        self._error = "CARD FULL"
            with self._lock:
                wanted = self._wanted
            if not wanted:
                self._finish_file()
                return
            if self._writer is None:
                self._writer = WavWriter(self._directory, self._clock_ok())
                self._synced_at = now
                log.info("Recording to %s", self._writer.path.name)
            self._writer.write(block)
            with self._lock:
                self._frames += BLOCK_FRAMES
            if now - self._synced_at >= SYNC_INTERVAL:
                self._writer.sync()
                self._synced_at = now
            if self._writer.frames >= self._max_frames:
                self._finish_file()  # the next block opens a new file without a gap
        except OSError:
            log.exception("Could not write the recording")
            with self._lock:
                self._wanted = False
                self._error = "WRITE ERROR"
            self._finish_file()

    def _finish_file(self):
        writer, self._writer = self._writer, None
        if writer is None:
            return
        try:
            path = writer.close()
        except OSError:
            # The .partial file stays on the card and is repaired at the next start.
            log.exception("Could not finish %s", writer.partial.name)
            with self._lock:
                self._wanted = False
                self._error = "WRITE ERROR"
            return
        if path:
            log.info("Saved %s", path.name)
            with self._lock:
                self._saved = path.name
