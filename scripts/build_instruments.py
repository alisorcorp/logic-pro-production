#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "mido", "soundfile"]
# ///
"""Build original Logic Sampler instruments, their audio and diagnostic MIDI locally."""

import argparse
import csv
import json
import math
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

try:
    import mido
    import numpy as np
    import soundfile as sf
    import _instruments as synth
    import _atmospheres as textures
    import _industrial as industrial
    import _industrial_example as example
except ImportError as exc:
    raise SystemExit(
        f"{exc}. Use a Python environment with mido, numpy, scipy and soundfile."
    )

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SOURCES = (
    ("PM", ASSETS / "sampler", synth.VOICES),
    ("NY", ASSETS / "atmospheres", textures.VOICES),
    ("VD", ASSETS / "industrial", industrial.VOICES),
)
COLLECTIONS = {
    "orchestra": sorted(synth.VOICES),
    "atmospheres": sorted(textures.VOICES),
    "industrial": sorted(industrial.VOICES),
    "all": sorted(name for _, _, voices in SOURCES for name in voices),
}
PLACEHOLDER = b"@SAMPLES@".ljust(256, b"\0")


def write_bank(folder, name, rows, recipes, sample_path, zither_dir):
    """Link just the folder fields. Several zones can share one audio file."""
    prefix, source, _ = next(item for item in SOURCES if name in item[2])
    bank = f"{prefix} {name}.exs"
    data = (source / (bank + ".in")).read_bytes()
    samples = {}
    for row in rows:
        path = Path(row["File"])
        root = int(row["Root note"])
        if path.parent != Path("Samples") or path.suffix != ".wav":
            raise ValueError(f"Unexpected sample {path} in {bank}")
        if path in samples and samples[path] != root:
            raise ValueError(f"Inconsistent root for {path} in {bank}")
        samples[path] = root
    if not rows or data.count(PLACEHOLDER) != len(samples):
        raise ValueError(f"Sample count mismatch in {bank}")
    for path, root in samples.items():
        tag = path.name.encode() + b"\0"
        if data.count(tag) != 2:
            raise ValueError(f"Missing sample header for {path} in {bank}")
        settings = recipes[path.stem]
        if name in textures.VOICES:
            x = textures.render(name, root, settings, zither_dir)
        elif name in industrial.VOICES:
            x = industrial.render(name, root, **settings)
        else:
            x = synth.render(name, root, **settings)
        # In these templates the sample frame count is 68 bytes past its header name.
        frames = struct.unpack_from("<I", data, data.index(tag) + 68)[0]
        if x.shape != (frames, 2):
            raise ValueError(f"Sample length or channel mismatch for {path}")
        if not np.isfinite(x).all() or not 0 < np.max(np.abs(x)) < 1:
            raise ValueError(f"Silent, invalid or clipped audio in {path}")
        with (folder / path).open("xb") as stream:
            sf.write(stream, x, synth.RATE, format="WAV", subtype="PCM_24")
    (folder / bank).write_bytes(
        data.replace(PLACEHOLDER, sample_path.ljust(256, b"\0"))
    )


def audition(banks, target):
    """One note per zone, in ascending key and velocity order on separate tracks."""
    midi = mido.MidiFile(type=1, ticks_per_beat=480)
    tempo = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=500000)])
    midi.tracks.append(tempo)
    start = 0
    for i, (name, rows) in enumerate(banks.items()):
        track = mido.MidiTrack()
        track.name = name
        midi.tracks.append(track)
        # Banks play consecutively. Reuse channels after 16 separate instrument tracks.
        channel = i % 16
        step = (
            720
            if name in ("Choir Diction", "Court Harp", "Bass Bows", "Silken Air")
            else 480
        )
        delay = start
        for row in rows:
            note = int(row["Root note"])
            velocity = (int(row["Low velocity"]) + int(row["High velocity"])) // 2
            track.append(
                mido.Message(
                    "note_on", channel=channel, note=note, velocity=velocity, time=delay
                )
            )
            track.append(
                mido.Message(
                    "note_off", channel=channel, note=note, velocity=0, time=120
                )
            )
            if name in textures.VOICES or name in industrial.VOICES:
                # Let each slow one-shot ring out before the next velocity test.
                frames = sf.info(target.parent / row["File"]).frames
                beats = math.ceil(frames / (synth.RATE / 2))  # 120 BPM
                step = midi.ticks_per_beat * (beats + 1)
            delay = step - 120
            start += step
        gap = (
            8160
            if name
            in ("Tremolo Rise", "Distant Thunder", "Suspended Bronze", "Silken Air")
            else 4800
        )
        track.append(mido.MetaMessage("end_of_track", time=delay + gap))
        start += gap
    midi.save(target)


def build(target, selected=None, zither_dir=None, demo=False):
    if selected is None:
        selected = list(example.TRIMS) if demo else COLLECTIONS["orchestra"]
    if demo and set(selected) != set(example.TRIMS):
        raise ValueError("The demo requires its nine instruments")
    if not selected or set(selected) - set(COLLECTIONS["all"]):
        raise ValueError("Choose at least one instrument from --list")
    target = target.expanduser()
    if target.exists() or target.is_symlink():
        raise ValueError(f"Choose a new folder. Destination already exists: {target}")
    target = target.resolve()
    sample_path = str(target / "Samples").encode("utf-8")
    if len(sample_path) > 255:
        raise ValueError(
            "Choose a shorter path. The Samples folder must fit in 255 UTF-8 bytes."
        )
    banks = {name: [] for name in selected}
    if zither_dir is not None:
        if textures.ZITHER not in banks:
            raise ValueError(
                f"--zither-dir requires {textures.ZITHER} in the selection"
            )
        zither_dir = zither_dir.expanduser().resolve(strict=True)
        for tag in ("F1", "F2", "C3"):
            textures._recording(zither_dir, tag)
    if textures.ZITHER in banks:
        print("Zither source:", "local recordings" if zither_dir else "synthesis")
    recipes = {}
    fields = []
    for _, source, voices in SOURCES:
        if not banks.keys() & voices.keys():
            continue
        recipes.update(
            json.loads((source / "recipes.json").read_text(encoding="utf-8"))
        )
        with (source / "voices.csv").open(encoding="utf-8", newline="") as table:
            reader = csv.DictReader(table)
            fields.extend(f for f in reader.fieldnames if f not in fields)
            for row in reader:
                if row["Name"] in banks:
                    banks[row["Name"]].append(row)
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        folder = Path(tmp) / "Pack"
        (folder / "Samples").mkdir(parents=True)
        with (folder / "Sampler Zones.csv").open(
            "w", encoding="utf-8", newline=""
        ) as table:
            writer = csv.DictWriter(
                table, fieldnames=fields, restval="0", lineterminator="\n"
            )
            writer.writeheader()
            for name, rows in banks.items():
                print(f"{name} ({len(rows)} zones)", flush=True)
                write_bank(folder, name, rows, recipes, sample_path, zither_dir)
                writer.writerows(rows)
        audition(banks, folder / "Audition.mid")
        if demo:
            example.write(folder, banks)
        if target.exists() or target.is_symlink():
            raise ValueError(f"Destination now exists: {target}")
        folder.rename(target)
    print(f"Built {len(banks)} instruments in {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, nargs="?", help="A NEW folder in its final location"
    )
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--collection",
        choices=COLLECTIONS,
        help="Build an entire collection. Default: orchestra.",
    )
    selection.add_argument(
        "--demo",
        action="store_true",
        help="Build nine industrial sounds and a short example in WAV and MIDI.",
    )
    selection.add_argument(
        "--only",
        action="append",
        metavar="NAME",
        choices=COLLECTIONS["all"],
        help="Build only this exact instrument name. Repeatable.",
    )
    parser.add_argument(
        "--list", action="store_true", help="List available instruments and exit"
    )
    parser.add_argument(
        "--zither-dir",
        type=Path,
        help="Optional local Alchemy Zither sample folder. Otherwise synthesize every string.",
    )
    args = parser.parse_args()
    selected = (list(example.TRIMS) if args.demo else args.only) or COLLECTIONS[
        args.collection or ("all" if args.list else "orchestra")
    ]
    if args.list:
        print("\n".join(selected))
        return
    if args.destination is None:
        parser.error("Choose a new destination folder or use --list.")
    try:
        build(args.destination, selected, args.zither_dir, demo=args.demo)
    except (ValueError, OSError, csv.Error, sf.LibsndfileError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
