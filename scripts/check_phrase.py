#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["mido"]
# ///
"""Check a locked phrase or a deliberately empty MIDI passage without opening Logic."""

import argparse
from collections import Counter
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

import mido


class Note(NamedTuple):
    start: Fraction
    end: Fraction
    pitch: int
    channel: int
    velocity: int


def read_part(path, name):
    midi = mido.MidiFile(path)
    if midi.type == 2 or midi.ticks_per_beat <= 0:
        raise ValueError(f"{path}: use a synchronous, ticks-per-quarter MIDI file")
    tracks = [t for t in midi.tracks if t.name == name]
    if len(tracks) != 1:
        raise ValueError(
            f"{path}: expected one track named {name!r}, found {len(tracks)}"
        )
    ppq = midi.ticks_per_beat
    tempos = {}
    for tr in midi.tracks:
        tick = 0
        for msg in tr:
            tick += msg.time
            if msg.type == "set_tempo":
                q = Fraction(tick, ppq)
                if not msg.tempo or tempos.setdefault(q, msg.tempo) != msg.tempo:
                    raise ValueError(
                        f"{path}: invalid or conflicting tempo at quarter {q}"
                    )
    notes, held, other = [], {}, []
    tick = 0
    for msg in tracks[0]:
        tick += msg.time
        if msg.type not in {"note_on", "note_off"}:
            if not msg.is_meta:
                other.append((Fraction(tick, ppq), msg))
            continue
        key = (msg.channel, msg.note)
        where = f"{path}: tick {tick}, channel {msg.channel + 1}, key {msg.note}"
        if msg.type == "note_on" and msg.velocity:
            if key in held:
                raise ValueError(
                    f"{where}: ambiguous same-key overlap, check retrigger order"
                )
            held[key] = (tick, msg.velocity)
        else:
            if key not in held:
                raise ValueError(f"{where}: unpaired release")
            onset, velocity = held.pop(key)
            if onset >= tick:
                raise ValueError(f"{where}: zero-length note")
            notes.append(
                Note(
                    Fraction(onset, ppq),
                    Fraction(tick, ppq),
                    msg.note,
                    msg.channel + 1,
                    velocity,
                )
            )
    if held:
        channel, pitch = next(iter(held))
        raise ValueError(
            f"{path}: missing note-off on channel {channel + 1}, key {pitch}"
        )
    return notes, sorted(tempos.items()), other


def section(notes, start, width, args):
    # Include a sounding pickup even if the selection starts after its note-on.
    result = Counter()
    for n in notes:
        if width is not None and (n.start >= start + width or n.end <= start):
            continue
        result[
            Note(
                n.start - start,
                n.end - start,
                n.pitch,
                0 if args.ignore_channel else n.channel,
                0 if args.ignore_velocity else n.velocity,
            )
        ] += 1
    return result


def tempo_curve(tempos, origin, first, last):
    # Include tempo inherited at the first sounding instant. Ignore redundant writes.
    active = 500000
    changes = []
    for position, value in tempos:
        at = position - origin
        if at >= last:
            break
        if at <= first:
            active = value
        elif value != (changes[-1][1] if changes else active):
            changes.append((at, value))
    return [(first, active), *changes]


def describe(note):
    detail = f"key {note.pitch} on {note.start} off {note.end}"
    if note.channel:
        detail += f" channel {note.channel}"
    if note.velocity:
        detail += f" velocity {note.velocity}"
    return detail


def check(args):
    if args.expect_empty:
        if args.revision or args.at or args.ignore_velocity or args.ignore_channel:
            raise ValueError(
                "Use --expect-empty with one file, --track and optionally --span"
            )
    elif args.revision is None:
        raise ValueError("Provide a revision to compare or use --expect-empty")
    original, tempo_a, events = read_part(args.source, args.track)
    if args.span:
        left, right = args.span
        width = right - left
        if left < 0 or width <= 0:
            raise ValueError("Use a nonnegative start and a later end")
    else:
        if args.at:
            raise ValueError("--at requires --span so extra notes can be detected")
        left, width = Fraction(0), None
    expected = section(original, left, width, args)
    if args.expect_empty:
        # An incoming note ending exactly at the left edge is already released.
        # Include controller writes, bends and program changes on a muted lane.
        messages = [
            (at, msg)
            for at, msg in events
            if width is None or left <= at < left + width
        ]
        print(
            f"{args.track!r} from quarter {left}: {sum(expected.values())} intersecting notes, "
            f"{len(messages)} other non-meta events"
        )
        for note in sorted(expected)[:5]:
            print("  " + describe(note))
        for at, msg in messages[:5]:
            print(f"  quarter {at - left}: {msg}")
        print("Check pedal state, one-shot tails and returns in audio separately.")
        return int(bool(expected or messages))
    edited, tempo_b, _ = read_part(args.revision, args.track)
    if not expected:
        raise ValueError("No source notes in this selection")
    first = min(Fraction(0), min(n.start for n in expected))
    last = max(width or 0, max(n.end for n in expected))
    curve = tempo_curve(tempo_a, left, first, last)
    failed = False
    for placement in args.at or [left]:
        if placement < 0:
            raise ValueError("Destinations must be nonnegative")
        actual = section(edited, placement, width, args)
        print(f"{args.track!r} at quarter {placement}: {sum(actual.values())} notes")
        if expected != actual:
            failed = True
            for label, diff in [
                ("missing", expected - actual),
                ("unexpected", actual - expected),
            ]:
                for note, count in sorted(diff.items())[:5]:
                    print(f"  {label} {count} × {describe(note)}")
        other = tempo_curve(tempo_b, placement, first, last)
        if curve != other:
            failed = True
            print("  Tempo differs within the selection or a held note")
    if not failed:
        fields = ["pitches", "starts", "releases"]
        if not args.ignore_velocity:
            fields.append("velocities")
        if not args.ignore_channel:
            fields.append("channels")
        print("Match on " + ", ".join(fields) + " and local tempo.")
    return int(failed)


def position(text):
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("Use quarter notes, e.g. 28 or 57/2") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Approved MIDI export")
    parser.add_argument("revision", type=Path, nargs="?", help="Revised MIDI export")
    parser.add_argument(
        "--expect-empty",
        action="store_true",
        help="Require no intersecting notes or other non-meta events in one file",
    )
    parser.add_argument(
        "--track", required=True, help="Unique MIDI track name in each file"
    )
    parser.add_argument(
        "--span",
        type=position,
        nargs=2,
        metavar=("START", "END"),
        help="Source interval in quarter notes, counting from zero, end excluded",
    )
    parser.add_argument(
        "--at",
        type=position,
        action="append",
        metavar="START",
        help="Destination in quarter notes. Repeat to check returns.",
    )
    parser.add_argument(
        "--ignore-velocity",
        action="store_true",
        help="Allow changes to attack velocity",
    )
    parser.add_argument(
        "--ignore-channel", action="store_true", help="Allow reassigned MIDI channels"
    )
    args = parser.parse_args()
    try:
        return check(args)
    except (OSError, ValueError, EOFError, KeyError, IndexError, TypeError) as exc:
        parser.error(str(exc) or "Incomplete MIDI input")


if __name__ == "__main__":
    raise SystemExit(main())
