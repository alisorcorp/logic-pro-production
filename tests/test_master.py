"""Test metering and temporary codec round trips on generated PCM."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf

CHECK = Path(__file__).resolve().parents[1] / "scripts" / "check_master.py"


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg not installed")
class MasterTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "Test Master.wav"

    def check(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, CHECK, self.source, *args],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.assertEqual(result.returncode, code, result.stdout)
        return result.stdout

    def test_float_overs_and_silence(self):
        a = np.zeros(144000)
        a[131072] = 1.1
        sf.write(self.source, a, 48000, subtype="FLOAT")
        out = self.check()
        self.assertIn("0.828 dBFS sample", out)
        self.assertIn("CHECK peaks", out)
        a.fill(0)
        sf.write(self.source, a, 48000, subtype="FLOAT")
        out = self.check()
        self.assertIn("-inf dBFS sample", out)
        self.assertNotIn("CHECK peaks", out)

    def test_codecs_leave_original_intact(self):
        encoders = subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        if not all(codec in encoders for codec in (" aac ", " libmp3lame ")):
            self.skipTest("AAC and libmp3lame required")
        tone = 0.5 * np.sin(2 * np.pi * 440 * np.arange(96000) / 48000)
        sf.write(self.source, np.column_stack([tone, tone]), 48000, subtype="PCM_24")
        original = self.source.read_bytes()
        out = self.check("--codecs")
        self.assertIn("-6.021 dBFS sample", out)
        self.assertEqual(out.count("LUFS integrated"), 3)
        self.assertIn("AAC 192k decoded", out)
        self.assertIn("MP3 320k decoded", out)
        self.assertNotIn("CHECK peaks", out)
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(list(self.root.iterdir()), [self.source])

    def test_missing_master(self):
        self.assertIn("Missing local file", self.check(code=2))
