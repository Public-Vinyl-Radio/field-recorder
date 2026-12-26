import sys
import tempfile
import time
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

import wav
from capture import Recorder
from main import RecButton

# Stands in for arecord: an endless frame counter, faster than real time, at a chosen level.
SOURCE = """
import struct, sys, time
right, blocks = int(sys.argv[1]), int(sys.argv[2])
n = 0
while blocks:
    sys.stdout.buffer.write(b"".join(struct.pack("<hh", (n + i) % 1000, right) for i in range(4410)))
    sys.stdout.buffer.flush()
    n += 4410
    blocks -= 1
    time.sleep(0.01)
"""


def source(level=1000, blocks=-1):
    return [sys.executable, "-c", SOURCE, str(level), str(blocks)]


def frames(path):
    with wave.open(str(path)) as file:
        assert (file.getnchannels(), file.getsampwidth(), file.getframerate()) == (2, 2, 44100)
        data = file.readframes(file.getnframes())
        assert len(data) == file.getnframes() * 4
    return [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 4)]


class RecButtonTest(unittest.TestCase):
    def test_tap_toggles(self):
        for recording in (False, True):
            button = RecButton()
            button.down(0, recording)
            self.assertTrue(button.up())

    def test_hold_while_idle_shuts_down_without_recording(self):
        button = RecButton()
        button.down(0, recording=False)
        self.assertFalse(button.hinting(0.2))
        self.assertTrue(button.hinting(1))
        self.assertTrue(button.held(recording=False))
        self.assertFalse(button.up())

    def test_hold_while_recording_does_nothing(self):
        button = RecButton()
        button.down(0, recording=True)
        self.assertFalse(button.hinting(1))
        self.assertFalse(button.held(recording=True))
        self.assertFalse(button.up())

    def test_hold_that_outlasts_a_failed_recording_does_not_shut_down(self):
        button = RecButton()
        button.down(0, recording=True)
        self.assertFalse(button.held(recording=False))

    def test_release_without_a_press_is_ignored(self):
        self.assertFalse(RecButton().up())


class RecorderTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def recorder(self, command, clock_ok=True, **options):
        recorder = Recorder(self.directory, command, lambda: clock_ok, **options)
        recorder.open()
        self.addCleanup(recorder.close)
        self.wait(lambda: recorder.status().device_ok)
        return recorder

    def wait(self, condition):
        deadline = time.monotonic() + 10
        while not condition():
            self.assertLess(time.monotonic(), deadline, "timed out")
            time.sleep(0.01)

    def files(self):
        return sorted(self.directory.glob("*.wav"))

    def assert_continuous(self, values):
        self.assertTrue(all((a + 1) % 1000 == b for a, b in zip(values, values[1:])))

    def test_record_and_stop(self):
        recorder = self.recorder(source())
        self.assertEqual(self.files(), [])
        recorder.start()
        self.wait(lambda: recorder.status().elapsed >= 1)
        self.assertEqual(self.files(), [])  # still .partial
        recorder.stop()
        self.wait(lambda: recorder.status().saved)
        [path] = self.files()
        self.assertRegex(path.name, r"^REC_0001_\d{8}_\d{6}\.wav$")
        values = frames(path)
        self.assertEqual(len(values), round(recorder.status().elapsed * 44100))
        self.assert_continuous(values)

    def test_long_recording_rolls_over_without_a_gap(self):
        recorder = self.recorder(source(), clock_ok=False, max_file_frames=8820)
        recorder.start()
        self.wait(lambda: len(self.files()) >= 3)
        recorder.close()
        paths = self.files()
        self.assertEqual(paths[0].name, "REC_0001.wav")
        self.assert_continuous([value for path in paths for value in frames(path)])

    def test_close_saves_an_active_recording(self):
        recorder = self.recorder(source())
        recorder.start()
        self.wait(lambda: recorder.status().elapsed > 0)
        recorder.close()
        self.assertEqual(len(self.files()), 1)

    def test_lost_device_saves_the_file_and_then_resumes(self):
        recorder = self.recorder(source(blocks=60))
        recorder.start()
        self.wait(lambda: self.files())
        self.assertTrue(recorder.status().recording)
        self.wait(lambda: len(self.files()) >= 2)

    def test_levels_and_clipping(self):
        recorder = self.recorder(source(level=16384))
        status = recorder.status()
        self.assertAlmostEqual(status.peak, 0.5, places=2)
        self.assertFalse(status.clipping)
        for level in (32767, -32768):
            recorder = self.recorder(source(level=level))
            self.assertTrue(recorder.status().clipping)  # visible before recording
            self.assertEqual(recorder.status().clip_count, 0)
            recorder.start()
            self.wait(lambda: recorder.status().clip_count > 0)

    def test_full_card_refuses_to_record(self):
        recorder = self.recorder(source(), reserve_bytes=1 << 62)
        recorder.start()
        self.assertEqual(recorder.status().error, "CARD FULL")
        self.assertFalse(recorder.status().recording)

    def test_recovers_after_power_loss(self):
        audio = bytes(4 * 1000)
        (self.directory / "REC_0004.wav.partial").write_bytes(wav.header(0) + audio + b"xy")
        (self.directory / "REC_0005.wav.partial").write_bytes(b"")
        self.assertEqual([p.name for p in wav.recover(self.directory)], ["REC_0004.wav"])
        self.assertEqual(len(frames(self.directory / "REC_0004.wav")), 1000)
        self.assertEqual(list(self.directory.glob("*.partial")), [])

    def test_numbers_are_not_reused_after_deletion(self):
        self.assertEqual(wav.next_sequence(self.directory), 1)
        self.assertEqual(wav.next_sequence(self.directory), 2)
        (self.directory / "REC_0010.wav").touch()
        self.assertEqual(wav.next_sequence(self.directory), 11)


if __name__ == "__main__":
    unittest.main()
