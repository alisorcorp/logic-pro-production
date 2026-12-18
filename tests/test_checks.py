"""Exercise the command line with generated audio and MIDI. No DAW or plug-ins needed."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import mido
import numpy as np
import soundfile as sf

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class CheckTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def run_check(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, SCRIPTS / self.script, *args],
            cwd=self.root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        self.assertEqual(result.returncode, code, result.stdout)
        return result.stdout


class BounceTest(CheckTest):
    script = "check_bounce.py"

    def save(self, name, data, rate=48000):
        sf.write(self.root / name, data, rate, subtype="FLOAT")

    def test_sum_and_locate_late_difference(self):
        # Cross the read block boundary with activity on both sides.
        a = np.zeros((150000, 2))
        a[120000:140000] = [0.125, -0.25]
        b = np.zeros_like(a)
        b[130000:, 1] = 0.5
        self.save("mix.wav", a + b)
        self.save("a.wav", a)
        self.save("b.wav", b)
        args = ["mix.wav", "--stems", "a.wav", "b.wav", "--band", "20", "120", "--at", "2.75"]
        result = self.run_check(*args)
        self.assertIn("Sample-exact match", result)
        self.assertEqual(result.count("difference RMS -inf"), 2)
        self.assertEqual(result.count("50 ms RMS dBFS"), 2)
        b[131072, 0] = 0.125
        b[144000, 1] = 0
        self.save("b.wav", b)
        result = self.run_check(*args)
        self.assertIn("First unequal frame 131072", result)
        self.assertIn("-6.02 dBFS at 3.000000 s (channel 2)", result)

    def test_reject_invalid_stem_sets(self):
        self.save("mix.wav", np.zeros(1000))
        self.save("stem.wav", np.zeros(1000))
        self.save("short.wav", np.zeros(999))
        self.save("stereo.wav", np.zeros((1000, 2)))
        self.save("rate.wav", np.zeros(1000), rate=44100)
        for files in [("mix.wav",), ("stem.wav", "stem.wav"), ("short.wav",),
                      ("stereo.wav",), ("rate.wav",), ("stem.wav", "--offset", "1")]:
            with self.subTest(files=files):
                self.run_check("mix.wav", "--stems", *files, code=2)

    def test_reference_offset_in_both_directions(self):
        x = np.zeros(5000)
        x[400] = 0.5
        self.save("dry.wav", x)
        self.save("padded.wav", np.pad(x, (100, 0)))
        for first, second, offset in [("dry.wav", "padded.wav", "100"), ("padded.wav", "dry.wav", "-100")]:
            result = self.run_check(first, "--compare", second, "--offset", offset, "--band", "30", "90")
            self.assertIn("Sample-exact match", result)
            self.assertIn("difference RMS -inf", result)


class ZoneTest(CheckTest):
    script = "check_zones.py"

    def setUp(self):
        super().setUp()
        midi = mido.MidiFile()
        midi.add_track("Tempo")
        track = midi.add_track("Keys")
        for note, velocity in [(60, 1), (61, 79), (60, 80), (61, 127)]:
            track.append(mido.Message("pitchwheel", pitch=-240, time=5))
            track.append(mido.Message("note_on", note=note, velocity=velocity, time=5))
            track.append(mido.Message("note_on", note=note, velocity=0, time=40))
        midi.add_track("Synth").append(mido.Message("note_on", note=40, velocity=100))
        midi.save(self.root / "test.mid")

    def write_map(self, split=80, name="Keys"):
        with (self.root / "map.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "First note", "Last note", "Low velocity", "High velocity", "File"])
            writer.writerow([name, 60, 61, 1, 79, "soft.wav"])
            writer.writerow([name, 60, 61, split, 127, "hard.wav"])

    def test_edges_and_files(self):
        self.write_map()
        self.run_check("test.mid", "map.csv", "--media-root", ".", code=2)
        for filename in ["soft.wav", "hard.wav"]:
            sf.write(self.root / filename, np.zeros(64), 48000)
        result = self.run_check("test.mid", "map.csv", "--media-root", ".", "--track", "Keys")
        self.assertIn("Synth", result)
        self.assertIn("4 note-ons, 2/2 zones", result)

    def test_gap_and_overlap_include_midi_position(self):
        self.write_map(81)
        result = self.run_check("test.mid", "map.csv", code=1)
        self.assertIn("tick 110 note 60 velocity 80: gap", result)
        self.write_map(79)
        result = self.run_check("test.mid", "map.csv", code=1)
        self.assertIn("tick 60 note 61 velocity 79: overlap at CSV lines [2, 3]", result)

    def test_no_false_pass_on_mismatched_map(self):
        self.write_map(name="Typo")
        self.run_check("test.mid", "map.csv", code=2)
        self.write_map(128)
        self.run_check("test.mid", "map.csv", code=2)


if __name__ == "__main__":
    unittest.main()
