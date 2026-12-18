#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["mido"]
# ///
"""Check note and velocity coverage for single-layer Sampler maps, without opening Logic."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

try:
    import mido
except ImportError as exc:
    raise SystemExit(f"{exc}. Use a Python environment with mido.")


BOUNDS = ("First note", "Last note", "Low velocity", "High velocity")


def load_zones(path, selected, media_root):
    """Index by exact track name and pitch. Keep row numbers for actionable errors."""
    zones = defaultdict(lambda: defaultdict(list))
    rows = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        required = {"Name", *BOUNDS}
        if media_root:
            required.add("File")
        missing = required - set(fields)
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))
        if len(set(fields)) != len(fields):
            raise ValueError("Duplicate CSV header")
        for row in reader:
            line = reader.line_num
            name = row["Name"]
            if not name or not name.strip() or None in row or None in row.values():
                raise ValueError(f"Malformed zone or missing track name at CSV line {line}")
            if selected and name not in selected:
                continue
            try:
                first, last, low, high = (int(row[k]) for k in BOUNDS)
            except ValueError as exc:
                raise ValueError(f"Expected integer zone bounds at CSV line {line}") from exc
            if not 0 <= first <= last <= 127 or not 0 <= low <= high <= 127 or high == 0:
                raise ValueError(f"Invalid note or velocity interval at CSV line {line}")
            if media_root:
                media = (media_root / row["File"]).resolve()
                if media_root not in media.parents or not media.is_file():
                    raise ValueError(f"Missing file or path outside the media root at CSV line {line}")
            rows.add(line)
            for pitch in range(first, last + 1):
                zones[name][pitch].append((low, high, line))
    absent = selected - zones.keys()
    if absent:
        raise ValueError("No zones for: " + ", ".join(sorted(absent)))
    if not rows:
        raise ValueError("No zone rows to check")
    return zones, rows


def check(midi, zones, rows):
    tracks = {}
    skipped = []
    for number, track in enumerate(midi.tracks, 1):
        if not any(event.type == "note_on" and event.velocity for event in track):
            continue
        if track.name not in zones:
            skipped.append(track.name or f"unnamed track {number}")
            continue
        if track.name in tracks:
            raise ValueError(f"Ambiguous MIDI track name: {track.name!r}")
        tracks[track.name] = track
    if skipped:
        print("Outside this check (no selected map): " + ", ".join(skipped))
    absent = zones.keys() - tracks.keys()
    if absent:
        raise ValueError("No matching MIDI notes for: " + ", ".join(sorted(absent)))

    counts = Counter()
    used = set()
    for name, track in tracks.items():
        tick = 0
        for event in track:
            tick += event.time
            if event.type != "note_on" or not event.velocity:
                continue
            counts["notes"] += 1
            hits = [line for low, high, line in zones[name].get(event.note, ())
                    if low <= event.velocity <= high]
            if len(hits) == 1:
                used.add(hits[0])
                continue
            issue = "overlap" if hits else "gap"
            counts[issue] += 1
            if counts[issue] <= 10:
                detail = f" at CSV lines {hits}" if hits else ""
                print(f"{name!r} tick {tick} note {event.note} velocity {event.velocity}: {issue}{detail}")
    print(f"{len(tracks)} tracks, {counts['notes']} note-ons, {len(used)}/{len(rows)} zones "
          f"uniquely triggered, {counts['gap']} gaps, {counts['overlap']} overlaps")
    return 1 if counts["gap"] or counts["overlap"] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("midi", type=Path, help="Standard MIDI file with named instrument tracks")
    parser.add_argument("zones", type=Path, help="CSV with inclusive key and velocity bounds")
    parser.add_argument("--track", action="append", default=[], help="Check only this exact name. Repeatable.")
    parser.add_argument("--media-root", type=Path, help="Check File paths relative to this directory")
    args = parser.parse_args()
    try:
        root = args.media_root.resolve() if args.media_root else None
        zones, rows = load_zones(args.zones, set(args.track), root)
        return check(mido.MidiFile(args.midi), zones, rows)
    except (ValueError, OSError, EOFError, csv.Error) as exc:
        parser.error(str(exc) or "Incomplete input")


if __name__ == "__main__":
    raise SystemExit(main())
