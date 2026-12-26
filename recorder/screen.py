"""Draws the 128x64 status screen."""

import math

from PIL import Image, ImageDraw, ImageFont

SIZE = (128, 64)
METER_FLOOR_DB = -48
METER_LEFT = 10
TARGET_DB = -6  # tick on the meters: keep the loudest moments near or below it


def decibels(level):
    return 20 * math.log10(level) if level > 0 else -math.inf


def clock(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}"


def hours(seconds):
    minutes = int(seconds) // 60
    return f"{minutes // 60}h{minutes % 60:02d}m"


class Screen:
    def __init__(self, font_path):
        self.small = ImageFont.truetype(font_path, 10)
        self.large = ImageFont.truetype(font_path, 20)

    def message(self, title, *lines):
        image = Image.new("1", SIZE)
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 127, 13), fill=1)
        draw.text((64, 7), title, font=self.small, fill=0, anchor="mm")
        for row, line in enumerate(lines):
            draw.text((64, 26 + 13 * row), line, font=self.small, fill=1, anchor="mm")
        return image

    def status(self, status, address, clock_ok):
        if status.error:
            return self.message(status.error, "Recording stopped", "Files are kept")
        if not status.device_ok:
            waiting = "REC will resume" if status.recording else "Check the USB cable"
            return self.message("NO AUDIO DEVICE", "Connect the UCA222", waiting)

        image = Image.new("1", SIZE)
        draw = ImageDraw.Draw(image)
        if status.clipping:
            draw.rectangle((0, 0, 127, 12), fill=1)
            title = "REC CLIP! TURN DOWN" if status.recording else "CLIP! TURN DOWN"
            draw.text((64, 6), title, font=self.small, fill=0, anchor="mm")
        elif status.recording:
            draw.ellipse((1, 2, 9, 10), fill=1)
            draw.text((13, 6), "REC", font=self.small, fill=1, anchor="lm")
            draw.text((127, 6), f"{hours(status.remaining)} left", font=self.small, fill=1, anchor="rm")
        else:
            draw.text((0, 6), "READY", font=self.small, fill=1, anchor="lm")
            if not clock_ok:
                draw.text((127, 6), "NO CLOCK", font=self.small, fill=1, anchor="rm")

        if status.recording:
            draw.text((64, 24), clock(status.elapsed), font=self.large, fill=1, anchor="mm")
        else:
            draw.text((0, 24), hours(status.remaining), font=self.large, fill=1, anchor="lm")
            draw.text((127, 27), "left", font=self.small, fill=1, anchor="rm")

        for top, name, level in ((36, "L", status.levels[0]), (45, "R", status.levels[1])):
            self._meter(draw, top, name, level)

        peak = decibels(status.peak)
        peak_text = f"{peak:.0f}dB" if peak > -99 else "--dB"
        draw.text((0, 59), address or "No Wi-Fi", font=self.small, fill=1, anchor="lm")
        draw.text((127, 59), peak_text, font=self.small, fill=1, anchor="rm")
        return image

    def _meter(self, draw, top, name, level):
        draw.text((0, top + 3), name, font=self.small, fill=1, anchor="lm")
        width = 127 - METER_LEFT

        def position(db):
            return METER_LEFT + round(width * min(1, max(0, 1 - db / METER_FLOOR_DB)))

        draw.line((METER_LEFT, top + 6, 127, top + 6), fill=1)
        level_db = decibels(level)
        if level_db > METER_FLOOR_DB:
            draw.rectangle((METER_LEFT, top, position(level_db), top + 6), fill=1)
        tick = position(TARGET_DB)
        draw.line((tick, top, tick, top + 6), fill=0 if level_db > TARGET_DB else 1)
