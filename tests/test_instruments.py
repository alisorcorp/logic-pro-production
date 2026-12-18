"""Verify the published maps and exercise the portable instrument builder."""

import csv
import json
from pathlib import Path
import plistlib
import struct
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SAMPLER = ASSETS / "sampler"
BUILDER = ROOT / "scripts" / "build_instruments.py"


class PublishedSettings(unittest.TestCase):
    def test_guide_note_ranges(self):
        guide = (ROOT / "references/patches.md").read_text(encoding="utf-8")
        lines = [
            line.split("|") for line in guide.splitlines() if line.startswith("| ")
        ]
        with (SAMPLER / "voices.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for name in {r["Name"] for r in rows}:
            with self.subTest(name=name):
                spans = [line[2].strip() for line in lines if line[1].strip() == name]
                self.assertEqual(len(spans), 1)
                documented = set()
                for span in spans[0].split(", "):
                    bounds = [int(n) for n in span.split("–")]
                    documented.update(range(bounds[0], bounds[-1] + 1))
                mapped = set()
                for r in rows:
                    if r["Name"] == name:
                        mapped.update(
                            range(int(r["First note"]), int(r["Last note"]) + 1)
                        )
                self.assertEqual(documented, mapped)

    def test_pocket_strings(self):
        presets = sorted((ASSETS / "pocket-strings").glob("*.aupreset"))
        self.assertEqual(len(presets), 8)
        for path in presets:
            with self.subTest(name=path.stem):
                plist = plistlib.loads(path.read_bytes())
                self.assertEqual(plist["name"], path.stem)
                state = json.loads(plist["jucePluginState"])
                self.assertEqual(state["general"]["pluginName"], "Pocket Strings")
                self.assertNotIn("preset", state)
                self.assertNotIn("date", state["general"])
                for field in ("data", "jucePluginState"):
                    for label in (b"/Users/", b"/Library/", b"/private/", b".crow"):
                        self.assertNotIn(label, plist[field])
                cc = state["additionalState"]["midiAssignments"]
                self.assertEqual({m["cc"] for m in cc}, {1, 11})
                controls = {v["key"]: v["valueText"] for v in state["dsp_settings"]}
                self.assertEqual(controls["fx_reverb_bypass"], "On")
                technique = {"PM Cello Spiccato": 2, "PM Pizzicato": 3}.get(
                    path.stem, 1
                )
                for i in (1, 2, 3):
                    self.assertEqual(
                        controls[f"technique_{i}"], "On" if i == technique else "Off"
                    )

    def test_maps_match_every_zone(self):
        """These offsets cover only the bundled EXS templates, not arbitrary instruments."""
        with (SAMPLER / "voices.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 429)
        names = {Path(r["File"]).stem for r in rows}
        self.assertEqual(len(names), len(rows))
        self.assertEqual(names, set(json.loads((SAMPLER / "recipes.json").read_text())))
        banks = sorted(SAMPLER.glob("*.exs.in"))
        self.assertEqual(len(banks), 21)
        for bank in banks:
            name = bank.name.removeprefix("PM ").removesuffix(".exs.in")
            expected = {Path(r["File"]).stem: r for r in rows if r["Name"] == name}
            self.assertTrue(expected, name)
            data = bank.read_bytes()
            self.assertNotIn(b"/Users/", data)
            self.assertNotIn(b"/private/", data)
            offset = 0
            zones, samples = {}, {}
            while offset < len(data):
                size = 84 + struct.unpack_from("<I", data, offset + 4)[0]
                block = data[offset : offset + size]
                self.assertEqual(len(block), size)
                self.assertEqual(block[16:20], b"TBOS")
                title = block[20:84].split(b"\0")[0].decode()
                if block[3] == 1:
                    row = expected[title]
                    self.assertEqual(block[84] & 1, 1)
                    actual = (
                        block[85],
                        block[90],
                        block[91],
                        max(1, block[93]),
                        block[94],
                    )
                    self.assertEqual(
                        actual,
                        tuple(
                            int(row[key])
                            for key in (
                                "Root note",
                                "First note",
                                "Last note",
                                "Low velocity",
                                "High velocity",
                            )
                        ),
                    )
                    zones[title] = struct.unpack_from("<I", block, 100)[0]
                if block[3] == 3:
                    self.assertEqual(block[164:420], b"@SAMPLES@".ljust(256, b"\0"))
                    self.assertEqual(title, block[420:676].split(b"\0")[0].decode())
                    samples[Path(title).stem] = struct.unpack_from("<I", block, 88)[0]
                offset += size
            self.assertEqual(set(expected), set(samples))
            self.assertEqual(samples, zones)


class BuildTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def run_tool(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, *args],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.assertEqual(result.returncode, code, result.stdout)
        return result.stdout

    def test_selected_banks_playable_media_and_audition(self):
        target = self.root / "Música Test"
        self.run_tool(
            BUILDER, target, "--only", "Hollow Wood", "--only", "Tremolo Rise"
        )
        files = list((target / "Samples").glob("*.wav"))
        self.assertEqual(len(files), 10)
        self.assertEqual(len(list(target.glob("*.exs"))), 2)
        for path in files:
            with sf.SoundFile(path) as src:
                self.assertEqual(
                    (src.samplerate, src.channels, src.subtype), (48000, 2, "PCM_24")
                )
                peak = np.max(np.abs(src.read()))
                self.assertGreater(peak, 0)
                self.assertLess(peak, 1)
        for bank in target.glob("*.exs"):
            template = (SAMPLER / (bank.name + ".in")).read_bytes()
            directory = str(target / "Samples").encode().ljust(256, b"\0")
            self.assertEqual(
                bank.read_bytes(),
                template.replace(b"@SAMPLES@".ljust(256, b"\0"), directory),
            )
        result = self.run_tool(
            ROOT / "scripts/check_zones.py",
            target / "Audition.mid",
            target / "Sampler Zones.csv",
            "--media-root",
            target,
        )
        self.assertIn("10/10 zones uniquely triggered, 0 gaps, 0 overlaps", result)
        self.assertIn("already exists", self.run_tool(BUILDER, target, code=2))
        self.assertEqual(len(list((target / "Samples").glob("*.wav"))), 10)

    def test_bad_destinations(self):
        too_long = self.root / ("é" * 119) / "Sampler"
        self.assertIn("255 UTF-8 bytes", self.run_tool(BUILDER, too_long, code=2))
        self.assertFalse(too_long.parent.exists())
        link = self.root / "link"
        link.symlink_to(self.root / "unbuilt")
        self.assertIn("already exists", self.run_tool(BUILDER, link, code=2))
        self.assertFalse((self.root / "unbuilt").exists())
