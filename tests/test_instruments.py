"""Verify the published maps and exercise the portable instrument builder."""

import csv
import json
from pathlib import Path
import plistlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

import mido
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SAMPLER = ASSETS / "sampler"
ATMOSPHERES = ASSETS / "atmospheres"
BUILDER = ROOT / "scripts" / "build_instruments.py"


class PublishedSettings(unittest.TestCase):
    def test_guide_note_ranges(self):
        guide = (ROOT / "references/patches.md").read_text(encoding="utf-8")
        lines = [
            line.split("|") for line in guide.splitlines() if line.startswith("| ")
        ]
        with (SAMPLER / "voices.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        with (ATMOSPHERES / "voices.csv").open(newline="", encoding="utf-8") as f:
            rows.extend(csv.DictReader(f))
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

    def run_tool(self, *args, code=0, executable=sys.executable):
        result = subprocess.run(
            [executable, *args],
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

    def test_shared_sample_maps(self):
        # These offsets apply only to the bundled NY templates.
        with (ATMOSPHERES / "voices.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 195)
        files = {Path(row["File"]).stem for row in rows}
        self.assertEqual(len(files), 102)
        self.assertEqual(
            files, set(json.loads((ATMOSPHERES / "recipes.json").read_text()))
        )
        for name in {r["Name"] for r in rows}:
            expected = [r for r in rows if r["Name"] == name]
            data = (ATMOSPHERES / f"NY {name}.exs.in").read_bytes()
            for bad in [b"/Users/", b"/private/", b"/Volumes/", b"/Library/"]:
                self.assertNotIn(bad, data)
            offsets = 0
            samples = []
            zones = []
            while offsets < len(data):
                size = 84 + struct.unpack_from("<I", data, offsets + 4)[0]
                block = data[offsets : offsets + size]
                self.assertEqual(len(block), size)
                self.assertEqual(block[16:20], b"TBOS")
                if block[3] == 1:
                    zones.append(block)
                if block[3] == 3:
                    filename = block[20:84].split(b"\0")[0].decode()
                    self.assertEqual(filename, block[420:676].split(b"\0")[0].decode())
                    self.assertEqual(block[164:420], b"@SAMPLES@".ljust(256, b"\0"))
                    samples.append((filename, struct.unpack_from("<I", block, 88)[0]))
                offsets += size
            self.assertEqual(len(zones), len(expected))
            self.assertEqual(len(samples), len({r["File"] for r in expected}))
            for row, block in zip(expected, zones):
                self.assertEqual(block[84] & 1, 1)
                actual = (block[85], block[90], block[91], max(1, block[93]), block[94])
                self.assertEqual(
                    actual,
                    tuple(
                        int(row[k])
                        for k in (
                            "Root note",
                            "First note",
                            "Last note",
                            "Low velocity",
                            "High velocity",
                        )
                    ),
                )
                self.assertEqual(
                    struct.unpack_from("<b", block, 88)[0], int(row["Level (dB)"])
                )
                self.assertEqual(
                    struct.unpack_from("<f", block, 208)[0], int(row["Level (dB)"])
                )
                index = struct.unpack_from("<I", block, 176)[0]
                self.assertEqual(
                    samples[index],
                    (Path(row["File"]).name, struct.unpack_from("<I", block, 100)[0]),
                )
            # Cover every attack, including the velocity boundaries absent from Audition.mid.
            for note in range(128):
                splits = sorted(
                    (int(r["Low velocity"]), int(r["High velocity"]))
                    for r in expected
                    if int(r["First note"]) <= note <= int(r["Last note"])
                )
                if splits:
                    self.assertEqual(
                        [v for low, high in splits for v in range(low, high + 1)],
                        list(range(1, 128)),
                    )

    def test_mixed_bank_and_audition_spacing(self):
        folder = self.root / "Two rooms"
        self.run_tool(
            BUILDER, folder, "--only", "Hollow Wood", "--only", "Lantern Pulse"
        )
        self.assertEqual(len(list((folder / "Samples").glob("NY *.wav"))), 8)
        self.assertTrue((folder / "NY Lantern Pulse.exs").is_file())
        self.assertTrue((folder / "PM Hollow Wood.exs").is_file())
        result = self.run_tool(
            ROOT / "scripts/check_zones.py",
            folder / "Audition.mid",
            folder / "Sampler Zones.csv",
            "--media-root",
            folder,
        )
        self.assertIn("49/49 zones uniquely triggered, 0 gaps, 0 overlaps", result)
        midi = mido.MidiFile(folder / "Audition.mid")
        starts = []
        now = 0
        for msg in midi.tracks[2]:
            now += msg.time
            if msg.type == "note_on":
                starts.append(now)
        self.assertEqual(len(starts), 40)
        self.assertGreater(
            starts[0], sum(m.time for m in midi.tracks[1] if m.type != "end_of_track")
        )
        self.assertGreater(min(np.diff(starts)), 1.47 * 960)

    def test_zither_input_is_optional_and_explicit(self):
        out = self.root / "Out"
        a = self.run_tool(
            BUILDER,
            out,
            "--only",
            "Qanun - Dark Silk",
            "--zither-dir",
            self.root,
            code=2,
        )
        self.assertIn("Zither F1.wav", a)
        self.assertFalse(out.exists())
        a = self.run_tool(
            BUILDER, out, "--only", "Dusk Current", "--zither-dir", self.root, code=2
        )
        self.assertIn("requires Qanun", a)
        self.assertFalse(out.exists())

    @unittest.skipUnless(
        sys.platform == "darwin" and shutil.which("xcrun"), "macOS and Swift required"
    )
    def test_offline_sampler_plays_the_expected_takes(self):
        if subprocess.run(["xcode-select", "-p"], capture_output=True).returncode:
            self.skipTest("No selected developer tools")
        folder = self.root / "Glass test"
        self.run_tool(BUILDER, folder, "--only", "Bowed Glass")
        command = ("swift", "-O", ROOT / "scripts/check_sampler.swift", folder)
        result = self.run_tool(*command, "--edges", executable="xcrun")
        self.assertIn("10 zones, 30/30 triggers matched", result)
        # Name another valid take at a different pitch. The EXS still plays the first.
        manifest = folder / "Sampler Zones.csv"
        text = manifest.read_text(encoding="utf-8")
        manifest.write_text(
            text.replace("Porcelain 55 0", "Porcelain 62 1", 1), encoding="utf-8"
        )
        result = self.run_tool(*command, executable="xcrun", code=1)
        self.assertIn("key 55, velocity 41", result)
        self.assertIn("9/10 triggers matched", result)

    def test_convolution_files(self):
        dest = self.root / "Hall"
        builder = ROOT / "scripts/build_rooms.py"
        self.run_tool(builder, dest)
        lengths = {
            "NY String Hall": 6.7,
            "NY Cathedral": 6.7,
            "PM Hall": 4.8,
            "PM Vowel Reflections": 0.92,
        }
        self.assertEqual({p.stem for p in dest.iterdir()}, set(lengths))
        for name, seconds in lengths.items():
            f = dest / (name + ".wav")
            data, rate = sf.read(f)
            self.assertEqual(rate, 48000)
            self.assertEqual(data.shape, (round(rate * seconds), 2))
            self.assertEqual(sf.info(f).subtype, "FLOAT")
            self.assertTrue(np.isfinite(data).all())
            self.assertLess(np.max(np.abs(data)), 1.0)
            self.assertGreater(np.max(np.abs(data)), 0.001)
            self.assertFalse(np.array_equal(data[:, 0], data[:, 1]))
            self.assertLess(np.std(data[-rate // 10 :]), np.std(data[: rate // 2]))
        self.assertIn("already exists", self.run_tool(builder, dest, code=2))
