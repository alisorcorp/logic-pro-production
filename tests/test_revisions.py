"""Exercise MIDI edit checks and the paired listening-copy workflow."""

import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import mido
import numpy as np
import soundfile as sf

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class ToolTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def tool(self, name, *args, code=0):
        result = subprocess.run(
            [sys.executable, SCRIPTS / name, *map(str, args)],
            cwd=self.root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.assertEqual(result.returncode, code, result.stdout)
        self.assertNotIn("Traceback", result.stdout)
        return result.stdout


def phrase(start=0, scale=1, drift=0, velocity=65):
    # A tied-over pickup, a same-key reattack, then a chord crossing the right edge.
    return [
        (start + scale * t + (drift if t == 1320 else 0), pitch, v)
        for t, pitch, v in (
            (120, 55, velocity),
            (480, 55, 0),
            (480, 55, 74),
            (720, 55, 0),
            (840, 60, 58),
            (840, 64, 61),
            (1320, 64, 0),
            (1440, 60, 0),
        )
    ]


class EditTest(ToolTest):
    def write(
        self,
        name,
        events,
        ppq=480,
        tempos=((0, 800000),),
        channel=0,
        copies=1,
        kind=1,
        explicit_off=False,
    ):
        mid = mido.MidiFile(type=kind, ticks_per_beat=ppq)
        conductor = mid.add_track("Tempo")
        prev = 0
        for tick, value in tempos:
            conductor.append(
                mido.MetaMessage("set_tempo", tempo=value, time=tick - prev)
            )
            prev = tick
        for _ in range(copies):
            tr = mid.add_track("Bows")
            prev = 0
            for tick, pitch, velocity in sorted(events, key=lambda event: event[0]):
                msg = "note_off" if explicit_off and velocity == 0 else "note_on"
                tr.append(
                    mido.Message(
                        msg,
                        channel=channel,
                        note=pitch,
                        velocity=velocity,
                        time=tick - prev,
                    )
                )
                prev = tick
        mid.save(self.root / name)

    def compare(self, *opts, code=0):
        return self.tool(
            "check_phrase.py", "A.mid", "B.mid", "--track", "Bows", *opts, code=code
        )

    def setUp(self):
        super().setUp()
        self.write("A.mid", phrase())

    def test_return_preserves_pickup_retrigger_and_release_across_ppqs(self):
        window = ("--span", "1/2", "5/2", "--at", "0.5", "--at", "9/2")
        first = phrase(scale=2)
        first[4], first[5] = first[5], first[4]
        notes = first + [(2880, 48, 77), (4320, 48, 0)]
        self.write(
            "B.mid",
            notes + phrase(3840, 2),
            960,
            tempos=((0, 800000), (1560, 800000)),
            explicit_off=True,
        )
        self.assertEqual(self.compare(*window).count("4 notes"), 2)
        self.write("B.mid", notes + phrase(3840, 2, drift=-1), 960)
        result = self.compare(*window, code=1)
        self.assertIn("missing 1 × key 64", result)
        self.assertIn("off 2159/960", result)

    def test_velocity_and_channel_are_separate_opt_ins(self):
        self.write("B.mid", phrase(velocity=34), channel=3)
        for args in ((), ("--ignore-velocity",), ("--ignore-channel",)):
            self.assertIn("unexpected", self.compare(*args, code=1))
        self.assertIn("Match", self.compare("--ignore-channel", "--ignore-velocity"))

    def test_inherited_tempo_and_held_notes(self):
        for tempos in (((0, 650000),), ((0, 800000), (1300, 700000))):
            self.write("B.mid", phrase(), tempos=tempos)
            result = self.compare("--span", "1/2", "2", code=1)
            self.assertIn("Tempo differs", result)
        self.write("B.mid", phrase(), tempos=((0, 800000), (1440, 700000)))
        self.assertIn("Match", self.compare())

    def test_invalid_performances(self):
        for message, notes, options in (
            ("expected one track", phrase(), {"copies": 0}),
            ("found 2", phrase(), {"copies": 2}),
            ("synchronous", phrase(), {"kind": 2}),
            ("unpaired release", [(80, 60, 0)], {}),
            ("zero-length", [(0, 60, 90), (0, 60, 0)], {}),
            ("missing note-off", phrase()[:-1], {}),
            ("same-key overlap", [(0, 60, 60), (20, 60, 62)], {}),
            ("conflicting tempo", phrase(), {"tempos": ((0, 700000), (0, 800000))}),
        ):
            with self.subTest(message=message):
                self.write("B.mid", notes, **options)
                self.assertIn(message, self.compare(code=2))
        (self.root / "B.mid").write_bytes(b"MThd")
        self.compare(code=2)

    def test_strict_empty_track_and_section_boundaries(self):
        def empty(*args, code=0):
            return self.tool(
                "check_phrase.py",
                "B.mid",
                "--track",
                "Bows",
                "--expect-empty",
                *args,
                code=code,
            )

        span = ("--span", "1", "2")
        self.write("B.mid", [])
        self.assertIn("0 intersecting", empty())
        self.write("B.mid", [(0, 50, 100), (480, 50, 0), (960, 55, 90), (1000, 55, 0)])
        self.assertIn("0 intersecting", empty(*span))
        self.write("B.mid", [(0, 50, 100), (481, 50, 0), (959, 55, 90), (1000, 55, 0)])
        result = empty(*span, code=1)
        self.assertIn("2 intersecting", result)
        self.assertIn("key 50 on -1 off 1/480", result)
        self.assertIn("key 55 on 479/480", result)
        self.write("B.mid", [])
        path = self.root / "B.mid"
        midi = mido.MidiFile(path)
        midi.tracks[1].insert(
            1, mido.Message("control_change", control=7, value=50, time=480)
        )
        midi.save(path)
        self.assertIn("control=7", empty(*span, code=1))
        self.assertIn("0 other", empty("--span", "0", "1"))
        empty("--at", "4", code=2)
        self.compare("--expect-empty", code=2)
        self.write("B.mid", [], copies=0)
        empty(code=2)

    def test_changed_articulation_fails_with_identical_timing(self):
        self.write("A.mid", phrase(velocity=70))
        self.write("B.mid", phrase(velocity=84))
        output = self.compare(code=1)
        self.assertIn("velocity 70", output)
        self.assertIn("velocity 84", output)
        self.assertIn("Match", self.compare("--ignore-velocity"))

    def test_bad_windows(self):
        self.write("B.mid", phrase())
        for args in (
            ("--at", "4"),
            ("--span", "3", "1"),
            ("--span", "4", "6"),
            ("--span", "1/0", "2"),
            ("--span", "1", "2", "--at", "-1"),
        ):
            with self.subTest(args=args):
                self.compare(*args, code=2)


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required for loudness")
class ListeningTest(ToolTest):
    rate = 48000

    def setUp(self):
        super().setUp()
        self.a, self.b, self.output = [
            self.root / p for p in ("Prélude.wav", "B.wav", "A B")
        ]
        t = np.arange(self.rate) / self.rate
        low = np.sin(2 * np.pi * 220 * t)
        high = np.sin(2 * np.pi * 440 * t)
        sf.write(self.a, np.r_[low, high] * 0.97, self.rate, subtype="PCM_24")
        sf.write(self.b, np.r_[low, high] * 0.13, self.rate, subtype="PCM_24")

    def compare(self, *pairs, code=0):
        return self.tool(
            "make_comparison.py",
            self.a,
            self.b,
            self.output,
            "--pair",
            *pairs,
            code=code,
        )

    def test_order_cues_gaps_and_headroom(self):
        sources = (self.a.read_bytes(), self.b.read_bytes())
        self.compare(0, 1, 1, "--pair", 1, 0, 1)
        self.assertEqual(sources, (self.a.read_bytes(), self.b.read_bytes()))
        audio = self.output / "Comparison.wav"
        self.assertEqual(sf.info(audio).subtype, "PCM_24")
        samples, rate = sf.read(audio)
        self.assertEqual((len(samples), rate), (6 * self.rate, self.rate))
        with (self.output / "Cues.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([row["Take"] for row in rows], list("ABAB"))
        for i, (row, freq) in enumerate(zip(rows, (220, 440, 440, 220))):
            start = i * 3 * rate // 2
            self.assertEqual(float(row["Listen from (s)"]), start / rate)
            self.assertEqual(float(row["Source start (s)"]), int(freq == 440))
            self.assertLessEqual(float(row["Gain (dB)"]), 0)
            self.assertLessEqual(float(row["dBTP"]), -1.8)
            self.assertAlmostEqual(
                float(row["LUFS"]), float(rows[i ^ 1]["LUFS"]), delta=0.201
            )
            self.assertFalse(samples[start + rate : start + 3 * rate // 2].any())
            self.assertEqual(
                np.argmax(abs(np.fft.rfft(samples[start : start + rate]))), freq
            )
        original = audio.read_bytes()
        self.assertIn("new destination", self.compare(0, 0, 1, code=2))
        self.assertEqual(original, audio.read_bytes())

    def test_no_incomplete_exports(self):
        for args in (
            (0, 0, 0.2),
            ("nan", 0, 1),
            (-1, 0, 1),
            (0, 0, 1, "--pair", 0, 2, 1),
        ):
            self.compare(*args, code=2)
            self.assertFalse(self.output.exists())
        sf.write(self.b, np.zeros(self.rate), 44100)
        self.assertIn("matching", self.compare(0, 0, 1, code=2))
        sf.write(self.b, np.zeros(self.rate), self.rate)
        self.assertIn("silent", self.compare(0, 0, 1, code=2))
        self.assertFalse(self.output.exists())
