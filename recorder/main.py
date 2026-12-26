#!/usr/bin/env python3
"""Field recorder service: buttons, OLED and capture."""

import ctypes
import logging
import os
import queue
import signal
import socket
import subprocess
import time
from pathlib import Path

from capture import Recorder, arecord_command
from screen import Screen
from wav import recover

log = logging.getLogger("field-recorder")

REC_PIN, STOP_PIN, POWER_PIN = 17, 27, 22
POWER_HOLD = 3.0
REFRESH = 0.2
SAVED_SECONDS = 5.0
DIM_AFTER = 120.0
DISPLAY_RETRY = 10.0
TIME_ERROR = 5  # adjtimex result for an unsynchronized clock


class Clock:
    """Remembers whether network time has set the clock since this service started."""

    def __init__(self):
        self._ok = False

    def ok(self):
        if not self._ok:
            # An all-zero timex struct only reads the state. 512 bytes exceeds its size.
            result = ctypes.CDLL(None).adjtimex(ctypes.create_string_buffer(512))
            self._ok = result not in (-1, TIME_ERROR)
        return self._ok


class Display:
    """OLED output that never stops the recorder if the screen is missing or unplugged."""

    def __init__(self, address, rotate):
        self._address, self._rotate = address, rotate
        self._device = None
        self._dim = False
        self._retry_at = 0.0

    def show(self, image, dim=False, keep=False):
        try:
            if self._device is None:
                if time.monotonic() < self._retry_at:
                    return
                from luma.core.interface.serial import i2c
                from luma.oled.device import ssd1306
                self._device = ssd1306(i2c(port=1, address=self._address), rotate=self._rotate)
                self._dim = False
            if dim != self._dim:
                self._device.contrast(1 if dim else 127)
                self._dim = dim
            self._device.persist = keep
            self._device.display(image)
        except Exception as error:
            log.warning("Display unavailable: %s", error)
            self._device = None
            self._retry_at = time.monotonic() + DISPLAY_RETRY


def local_address():
    """This device's address on the network, or an empty string. Sends no traffic."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))
            return probe.getsockname()[0]
        except OSError:
            return ""


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    from gpiozero import Button

    directory = Path(os.environ.get("RECORDINGS_DIR", "/srv/recordings"))
    screen = Screen(os.environ.get(
        "FONT_PATH", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))
    display = Display(int(os.environ.get("OLED_ADDRESS", "3c"), 16),
                      int(os.environ.get("OLED_ROTATE", "0")))
    display.show(screen.message("FIELD RECORDER", "Starting"))

    for path in recover(directory):
        log.info("Recovered %s", path.name)

    clock = Clock()
    recorder = Recorder(
        directory, arecord_command(os.environ.get("CAPTURE_DEVICE", "hw:CARD=CODEC,DEV=0")), clock.ok)

    events = queue.SimpleQueue()
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, lambda *_: events.put("quit"))
    rec, stop = Button(REC_PIN, bounce_time=0.03), Button(STOP_PIN, bounce_time=0.03)
    power = Button(POWER_PIN, bounce_time=0.03, hold_time=POWER_HOLD)
    rec.when_pressed = lambda: events.put("rec")
    stop.when_pressed = lambda: events.put("stop")
    power.when_pressed = lambda: events.put("wake")
    power.when_held = lambda: events.put("power")

    recorder.open()
    address, address_at = "", 0.0
    active_at = time.monotonic()
    saved_until = 0.0
    was_recording = False
    try:
        while True:
            try:
                event = events.get(timeout=REFRESH)
            except queue.Empty:
                event = None
            now = time.monotonic()
            if event:
                active_at = now
            if event == "quit":
                return
            if event == "power":
                display.show(screen.message("SHUTTING DOWN", "Saving"))
                recorder.close()
                display.show(screen.message("SHUTTING DOWN", "Unplug when the",
                                            "green light on the", "Pi goes out"), keep=True)
                subprocess.run(["systemctl", "poweroff"], check=True)
                events.get()  # systemd sends SIGTERM next
                return
            if event == "rec":  # one button is enough: REC also stops
                recorder.stop() if recorder.status().recording else recorder.start()
            elif event == "stop":
                recorder.stop()

            if now - address_at >= 5 or not address_at:
                address, address_at = local_address(), now
            status = recorder.status()
            if was_recording and not status.recording:
                saved_until = now + SAVED_SECONDS
            was_recording = status.recording
            if status.recording or status.clipping or status.error:
                active_at = now

            if now < saved_until and status.saved and not status.error:
                quality = (f"Clipped {status.clip_count / 10:.1f}s" if status.clip_count
                           else "No clipping")
                minutes, seconds = divmod(int(status.elapsed), 60)
                image = screen.message("SAVED", "_".join(Path(status.saved).stem.split("_")[:2]), f"{minutes}m {seconds:02d}s", quality)
            else:
                image = screen.status(status, address, clock.ok())
            display.show(image, dim=now - active_at > DIM_AFTER)
    finally:
        recorder.close()


if __name__ == "__main__":
    main()
