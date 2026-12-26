"""Crash-tolerant WAV files: 16-bit, 44.1 kHz, stereo."""

import logging
import os
import re
import struct
from datetime import datetime

log = logging.getLogger(__name__)

RATE = 44100
CHANNELS = 2
FRAME_BYTES = 2 * CHANNELS
HEADER_BYTES = 44
PARTIAL = ".partial"
SEQUENCE_FILE = ".sequence"


def header(data_bytes):
    return struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_bytes, b"WAVE", b"fmt ", 16, 1, CHANNELS, RATE,
        RATE * FRAME_BYTES, FRAME_BYTES, 16, b"data", data_bytes,
    )


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def next_sequence(directory):
    """Return a number never used before, even if older recordings were deleted."""
    path = directory / SEQUENCE_FILE
    try:
        last = int(path.read_text())
    except (FileNotFoundError, ValueError):
        last = 0
    for entry in directory.iterdir():
        if match := re.match(r"REC_(\d+)", entry.name):
            last = max(last, int(match[1]))
    temporary = path.with_suffix(".tmp")
    with open(temporary, "w") as file:
        file.write(str(last + 1))
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(path)
    return last + 1


class WavWriter:
    """Writes NAME.wav.partial and renames it to NAME.wav once it is complete."""

    def __init__(self, directory, clock_ok):
        name = f"REC_{next_sequence(directory):04d}"
        if clock_ok:
            name += datetime.now().strftime("_%Y%m%d_%H%M%S")
        self.path = directory / f"{name}.wav"
        self.partial = directory / f"{name}.wav{PARTIAL}"
        self.frames = 0
        self._file = open(self.partial, "xb", buffering=0)
        self._write(header(0))
        self.sync()
        sync_directory(directory)

    def _write(self, data):
        view = memoryview(data)
        while view:
            view = view[self._file.write(view):]

    def write(self, data):
        self._write(data)
        self.frames += len(data) // FRAME_BYTES

    def sync(self):
        os.fsync(self._file.fileno())

    def close(self):
        self._file.close()
        return finalize(self.partial)


def finalize(partial):
    """Write the real header and drop the .partial suffix. Returns None if there is no audio."""
    data_bytes = (partial.stat().st_size - HEADER_BYTES) // FRAME_BYTES * FRAME_BYTES
    if data_bytes <= 0:
        partial.unlink()
        return None
    path = partial.with_name(partial.name.removesuffix(PARTIAL))
    if path.exists():
        raise FileExistsError(path)
    with open(partial, "r+b") as file:
        file.truncate(HEADER_BYTES + data_bytes)
        file.write(header(data_bytes))
        file.flush()
        os.fsync(file.fileno())
    partial.rename(path)
    sync_directory(path.parent)
    return path


def recover(directory):
    """Finish recordings cut short by a crash or power loss."""
    recovered = []
    for partial in sorted(directory.glob(f"REC_*.wav{PARTIAL}")):
        try:
            if path := finalize(partial):
                recovered.append(path)
        except OSError:
            # One damaged file must not stop the recorder from starting.
            log.exception("Could not recover %s", partial.name)
    return recovered
