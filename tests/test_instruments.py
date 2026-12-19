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
INDUSTRIAL = ASSETS / "industrial"
BUILDER = ROOT / "scripts" / "build_instruments.py"


class PublishedSettings(unittest.TestCase):
    def test_guide_note_ranges(self):
        guide = (ROOT / "references/patches.md").read_text(encoding="utf-8")
        guide += (ROOT / "references/industrial.md").read_text(encoding="utf-8")
        lines = [
            row.split("|")
            for table in guide.split("\n\n")
            if table.startswith("| Instrument | MIDI notes |")
            for row in table.splitlines()[2:]
        ]
        with (SAMPLER / "voices.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        with (ATMOSPHERES / "voices.csv").open(newline="", encoding="utf-8") as f:
            rows.extend(csv.DictReader(f))
        with (INDUSTRIAL / "voices.csv").open(newline="", encoding="utf-8") as f:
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
        self.verify_templates(ATMOSPHERES, "NY", 195, 102)

    def test_industrial_maps(self):
        self.verify_templates(INDUSTRIAL, "VD", 2044, 2044)
        names = self.run_tool(
            BUILDER, "--list", "--collection", "industrial"
        ).splitlines()
        self.assertEqual(len(names), 29)
        self.assertEqual(
            set(names),
            {p.name[3:-7] for p in INDUSTRIAL.glob("*.exs.in")},
        )

    def verify_templates(self, source, prefix, zone_count, sample_count):
        # These offsets apply only to the bundled NY and VD templates.
        with (source / "voices.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), zone_count)
        files = {Path(row["File"]).stem for row in rows}
        self.assertEqual(len(files), sample_count)
        self.assertEqual(files, set(json.loads((source / "recipes.json").read_text())))
        for name in {r["Name"] for r in rows}:
            expected = [r for r in rows if r["Name"] == name]
            data = (source / f"{prefix} {name}.exs.in").read_bytes()
            for bad in [b"/Users/", b"/private/", b"/Volumes/", b"/Library/"]:
                self.assertNotIn(bad, data)
            offsets = 0
            samples = []
            zones = []
            groups = []
            while offsets < len(data):
                size = 84 + struct.unpack_from("<I", data, offsets + 4)[0]
                block = data[offsets : offsets + size]
                self.assertEqual(len(block), size)
                self.assertEqual(block[16:20], b"TBOS")
                if block[3] == 1:
                    zones.append(block)
                if block[3] == 2:
                    groups.append(block)
                if block[3] == 3:
                    filename = block[20:84].split(b"\0")[0].decode()
                    self.assertEqual(filename, block[420:676].split(b"\0")[0].decode())
                    self.assertEqual(block[164:420], b"@SAMPLES@".ljust(256, b"\0"))
                    samples.append((filename, struct.unpack_from("<I", block, 88)[0]))
                offsets += size
            self.assertEqual(len(zones), len(expected))
            self.assertEqual(len(samples), len({r["File"] for r in expected}))
            self.assertEqual(
                struct.unpack_from("<4I", data, 88),
                (len(zones), len(groups), len(samples), 1),
            )
            if len(zones) > 256:
                self.assertEqual(len(groups), 2)
                assigned = [struct.unpack_from("<i", z, 172)[0] for z in zones]
                self.assertEqual(set(assigned), {0, 1})
                self.assertLessEqual(max(assigned.count(0), assigned.count(1)), 256)
                lower = {z[85] for z, g in zip(zones, assigned) if g == 0}
                upper = {z[85] for z, g in zip(zones, assigned) if g == 1}
                self.assertLess(max(lower), min(upper))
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
                    struct.unpack_from("<b", block, 88)[0],
                    int(row.get("Level (dB)", 0)),
                )
                self.assertEqual(
                    struct.unpack_from("<f", block, 208)[0],
                    int(row.get("Level (dB)", 0)),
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

    @unittest.skipUnless(
        sys.platform == "darwin" and shutil.which("xcrun"), "macOS and Swift required"
    )
    def test_sampler_isolates_instruments_and_validates_the_mx_source(self):
        if subprocess.run(["xcode-select", "-p"], capture_output=True).returncode:
            self.skipTest("No selected developer tools")
        folder = self.root / "Bows and bass"
        self.run_tool(BUILDER, folder, "--only", "Bass Bows", "--only", "Carbide")
        result = self.run_tool(
            "swift",
            "-O",
            ROOT / "scripts/check_sampler.swift",
            folder,
            "--edges",
            executable="xcrun",
        )
        self.assertIn("2 instruments, 100 zones, 300/300 triggers matched", result)
        dest = self.root / "MX"
        # Refuse an effect as a synth base before creating a folder or hosting an AU.
        result = self.run_tool(
            "swift",
            ROOT / "scripts/build_massive.swift",
            ASSETS / "audio-units" / "VD Scream Parallel.aupreset",
            dest,
            executable="xcrun",
            code=2,
        )
        self.assertIn("Expected a Massive X", result)
        self.assertFalse(dest.exists())

    def test_industrial_timing_and_switches(self):
        folder = self.root / "VD"
        self.run_tool(
            BUILDER,
            folder,
            "--only",
            "Air Brake",
            "--only",
            "Whiteout",
            "--only",
            "Foil Hats",
        )
        status = self.run_tool(
            ROOT / "scripts/check_zones.py",
            folder / "Audition.mid",
            folder / "Sampler Zones.csv",
            "--media-root",
            folder,
        )
        self.assertIn("26/26 zones uniquely triggered, 0 gaps, 0 overlaps", status)
        samples = folder / "Samples"
        for key, beats in ((60, 14), (61, 17), (62, 12)):
            x, rate = sf.read(samples / f"VD Whiteout {key} 98.wav")
            self.assertEqual(len(x), round(rate * 60 * beats / 132))
            self.assertTrue(np.any(x[-rate // 2 :]))
            self.assertLess(np.std(x[-rate // 2 :]), np.std(x[: rate // 2]) * 0.15)
        self.assertLess(
            sf.info(samples / "VD Air Brake 37 90.wav").frames,
            sf.info(samples / "VD Air Brake 38 90.wav").frames,
        )
        # A single bank build restores the exact noise stream of a mixed build.
        alone = self.root / "Hat"
        self.run_tool(BUILDER, alone, "--only", "Foil Hats")
        for path in (alone / "Samples").glob("*.wav"):
            self.assertEqual(path.read_bytes(), (samples / path.name).read_bytes())

    def test_pulse_and_offbeat_are_distinct(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import _industrial as bank
        finally:
            sys.path.pop(0)
        recipes = json.loads((INDUSTRIAL / "recipes.json").read_text())

        def take(name, stem, pitch):
            return bank.render(name, pitch, **recipes[stem])

        def level(x, a, b):
            return np.sqrt(np.mean(x[round(48000 * a) : round(48000 * b)] ** 2))

        on, off = [take("Halation", f"VD Halation 64 {v}", 64) for v in (70, 84)]
        self.assertEqual(on.shape, off.shape)
        self.assertLess(level(on, 0.04, 0.13), level(off, 0.04, 0.13) * 0.8)
        self.assertGreater(level(on, 0.22, 0.31), level(off, 0.22, 0.31) * 1.3)
        self.assertLess(level(on, 0.45, 0.54), level(off, 0.45, 0.54) * 0.8)
        # The echo continues after a short MIDI trigger would have ended.
        self.assertGreater(level(on, 0.9, 1.02), 0.001)
        for name in ("Siren Array", "Smoke Strings"):
            steady = take(name, f"VD {name} 60 94", 60)
            pulse = take(name, f"VD Pulse {name} 60 94", 60)
            self.assertEqual(steady.shape, pulse.shape)
            self.assertLess(level(pulse, 0.45, 0.54), level(steady, 0.45, 0.54) * 0.7)
            self.assertAlmostEqual(
                level(pulse, 0.66, 0.75), level(steady, 0.66, 0.75), places=5
            )

    def test_effect_and_synth_controls(self):
        folder = ASSETS / "audio-units"
        effect = plistlib.loads((folder / "VD Scream Parallel.aupreset").read_bytes())
        self.assertEqual(effect["name"], "VD Scream Parallel")
        self.assertEqual(effect["subtype"].to_bytes(4, "big"), b"Scrm")
        self.assertEqual(effect["manufacturer"].to_bytes(4, "big"), b"Cure")
        np.testing.assert_allclose(
            struct.unpack_from("<6d", effect["data"], 8),
            [0.918, 0.24, 0.246, 0.72, 1, 0.29],
            rtol=1e-6,
        )
        with (folder / "massive-x.tsv").open(encoding="utf-8", newline="") as f:
            knobs = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(len({r["ID"] for r in knobs}), 26)
        for row in knobs:
            for name in ["Cinder", "Inferno"]:
                self.assertTrue(0 <= float(row[name + " value"]) <= 1)
                self.assertTrue(row[name + " display"])
        self.assertTrue(any(r["Cinder value"] != r["Inferno value"] for r in knobs))

    def test_groove_matches_the_chosen_instruments_and_plays_through_the_tail(self):
        folder = self.root / "Demo"
        names = self.run_tool(BUILDER, "--list", "--demo").splitlines()
        self.run_tool(BUILDER, folder, "--demo")
        status = self.run_tool(
            ROOT / "scripts/check_zones.py",
            folder / "Groove.mid",
            folder / "Sampler Zones.csv",
            "--media-root",
            folder,
        )
        self.assertIn("9 tracks", status)
        self.assertIn("0 gaps, 0 overlaps", status)
        midi = mido.MidiFile(folder / "Groove.mid")
        self.assertEqual([t.name for t in midi.tracks[1:]], names)
        self.assertEqual(set(p.stem[3:] for p in folder.glob("*.exs")), set(names))
        events = {}
        for track in midi.tracks:
            now = 0
            for msg in track:
                now += msg.time
                if msg.type == "note_on" and msg.velocity:
                    events.setdefault(
                        track.name, (now / midi.ticks_per_beat, msg.velocity)
                    )
        self.assertEqual(events["Whiteout"][0], 16)
        self.assertEqual(events["Halation"], (16.5, 84))
        x, rate = sf.read(folder / "Groove.wav")
        self.assertLess(abs(len(x) / rate - midi.length), 0.001)
        self.assertGreater(np.std(x[round(32 * 60 / 132 * rate) :]), 0.0001)
        self.assertAlmostEqual(np.max(abs(x)), 10 ** (-2 / 20), places=5)
        self.assertEqual(sf.info(folder / "Groove.wav").subtype, "PCM_24")
        self.run_tool(BUILDER, folder, "--demo", "--only", "Halation", code=2)

    def test_convolution_files(self):
        dest = self.root / "Hall"
        builder = ROOT / "scripts/build_rooms.py"
        self.run_tool(builder, dest)
        lengths = {
            "VD Choir Vault": 5.35,
            "VD Steel Room": 1.12,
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
