#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "mido", "soundfile"]
# ///
"""Build original Logic Sampler instruments, their audio and diagnostic MIDI locally."""

import argparse
import csv
import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

try:
    import mido
    import numpy as np
    import soundfile as sf
    import _instruments as synth
except ImportError as exc:
    raise SystemExit(
        f"{exc}. Use a Python environment with mido, numpy, scipy and soundfile."
    )

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "sampler"
PLACEHOLDER = b"@SAMPLES@".ljust(256, b"\0")


def write_bank(folder, name, rows, recipes, sample_path):
    """Relink just the fixed-size folder fields in these bundled instrument maps."""
    bank = f"PM {name}.exs"
    data = (ASSETS / (bank + ".in")).read_bytes()
    if not rows or data.count(PLACEHOLDER) != len(rows):
        raise ValueError(f"Zone count mismatch in {bank}")
    for row in rows:
        path = Path(row["File"])
        if (
            path.parent != Path("Samples")
            or path.suffix != ".wav"
            or data.count(path.name.encode() + b"\0") != 2
        ):
            raise ValueError(f"Unexpected sample {path} in {bank}")
        x = synth.render(name, int(row["Root note"]), **recipes[path.stem])
        # In these templates the sample frame count is 68 bytes past its header name.
        header = data.index(path.name.encode() + b"\0")
        frames = struct.unpack_from("<I", data, header + 68)[0]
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
            delay = step - 120
        gap = (
            8160
            if name
            in ("Tremolo Rise", "Distant Thunder", "Suspended Bronze", "Silken Air")
            else 4800
        )
        track.append(mido.MetaMessage("end_of_track", time=delay + gap))
        start += step * len(rows) + gap
    midi.save(target)


def build(target, selected):
    target = target.expanduser()
    if target.exists() or target.is_symlink():
        raise ValueError(f"Choose a new folder. Destination already exists: {target}")
    target = target.resolve()
    sample_path = str(target / "Samples").encode("utf-8")
    if len(sample_path) > 255:
        raise ValueError(
            "Choose a shorter path. The Samples folder must fit in 255 UTF-8 bytes."
        )
    banks = {name: [] for name in selected or sorted(synth.VOICES)}
    recipes = json.loads((ASSETS / "recipes.json").read_text(encoding="utf-8"))
    with (ASSETS / "voices.csv").open(encoding="utf-8", newline="") as table:
        reader = csv.DictReader(table)
        fields = reader.fieldnames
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
            writer = csv.DictWriter(table, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            for name, rows in banks.items():
                print(f"{name} ({len(rows)} zones)", flush=True)
                write_bank(folder, name, rows, recipes, sample_path)
                writer.writerows(rows)
        audition(banks, folder / "Audition.mid")
        if target.exists() or target.is_symlink():
            raise ValueError(f"Destination now exists: {target}")
        folder.rename(target)
    print(f"Built {len(banks)} instruments in {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, nargs="?", help="A NEW folder in its final location"
    )
    parser.add_argument(
        "--only",
        action="append",
        metavar="NAME",
        choices=sorted(synth.VOICES),
        help="Build only this exact instrument name. Repeatable.",
    )
    parser.add_argument(
        "--list", action="store_true", help="List available instruments and exit"
    )
    args = parser.parse_args()
    if args.list:
        print("\n".join(sorted(synth.VOICES)))
        return
    if args.destination is None:
        parser.error("Choose a new destination folder or use --list.")
    try:
        build(args.destination, args.only)
    except (ValueError, OSError, csv.Error, sf.LibsndfileError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
