#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile"]
# ///
"""Create a level-matched A/B listening WAV and a timing sheet without changing the inputs."""

import argparse
import csv
import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from check_master import loudness


def excerpt(source, start, count, rate):
    position = round(start * rate)
    if start < 0 or position + count > source.frames:
        raise ValueError(f"Excerpt at {start:g} s is outside {source.name}")
    source.seek(position)
    audio = source.read(count, always_2d=True)
    if len(audio) != count or not np.isfinite(audio).all():
        raise ValueError(f"Invalid audio in {source.name}")
    # Apply both fades before measuring. A and B get identical envelopes.
    for side, seconds in ((audio, 0.06), (audio[::-1], 0.30)):
        length = round(rate * seconds)
        side[:length] *= np.sin(np.linspace(0, np.pi / 2, length))[:, None] ** 2
    return audio


def meter(audio, rate, scratch, subtype):
    sf.write(scratch, audio, rate, subtype=subtype)
    lu, _, peak = loudness(scratch)
    if not math.isfinite(peak) or not math.isfinite(lu) or lu <= -70:
        raise ValueError("Excerpt is silent or below the loudness gate")
    return lu, peak


def compare(first, second, target, pairs):
    if target.exists() or target.is_symlink():
        raise ValueError(f"Choose a new destination folder: {target}")
    if not shutil.which("ffmpeg"):
        raise ValueError("FFmpeg with the ebur128 filter must be on PATH")
    if not first.is_file() or not second.is_file():
        raise ValueError("Supply two local audio files")
    with sf.SoundFile(first) as a, sf.SoundFile(second) as b:
        rate = a.samplerate
        if rate != b.samplerate or a.channels != b.channels or a.channels not in (1, 2):
            raise ValueError("Use matching rates and channel counts, mono or stereo")
        if any(
            x.format not in {"WAV", "WAVEX", "RF64", "AIFF", "FLAC"} for x in (a, b)
        ):
            raise ValueError("Use PCM WAV, AIFF or FLAC sources")
        target = target.resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        gap = np.zeros((round(0.5 * rate), a.channels))
        with TemporaryDirectory(dir=target.parent) as tmp:
            scratch = Path(tmp) / "meter.wav"
            out = Path(tmp) / "Listening"
            out.mkdir()
            with (
                sf.SoundFile(
                    out / "Comparison.wav", "x", rate, a.channels, subtype="PCM_24"
                ) as audio,
                (out / "Cues.csv").open("x", newline="", encoding="utf-8") as stream,
            ):
                table = csv.writer(stream)
                table.writerow(
                    [
                        "Pair",
                        "Take",
                        "Listen from (s)",
                        "Source start (s)",
                        "Length (s)",
                        "Gain (dB)",
                        "LUFS",
                        "dBTP",
                    ]
                )
                for number, (ta, tb, seconds) in enumerate(pairs, 1):
                    if not all(map(math.isfinite, (ta, tb, seconds))) or seconds < 1:
                        raise ValueError(
                            "Supply finite times and at least one second per clip"
                        )
                    count = round(seconds * rate)
                    clips = [
                        excerpt(src, start, count, rate)
                        for src, start in ((a, ta), (b, tb))
                    ]
                    readings = [meter(x, rate, scratch, "FLOAT") for x in clips]
                    # Turn down only. Leave at least 2 dB of predicted peak headroom.
                    goal = min(lu - max(0, peak + 2) for lu, peak in readings)
                    measured = []
                    for tag, start, clip, (lu, _) in zip(
                        "AB", (ta, tb), clips, readings
                    ):
                        gain = goal - lu
                        clip *= 10 ** (gain / 20)
                        if np.max(abs(clip)) >= 1:
                            raise ValueError(f"Pair {number} would clip")
                        check, pk = meter(clip, rate, scratch, "PCM_24")
                        measured.append(check)
                        if pk > -1.8:
                            raise ValueError(f"Pair {number} needs more peak headroom")
                        cue = audio.tell() / rate
                        table.writerow(
                            [
                                number,
                                tag,
                                round(cue, 6),
                                round(start * rate) / rate,
                                count / rate,
                                round(gain, 1),
                                check,
                                pk,
                            ]
                        )
                        print(
                            f"Pair {number} {tag} at {cue:.3f} s   {check:.1f} LUFS   {pk:.1f} dBTP"
                        )
                        audio.write(clip)
                        audio.write(gap)
                    if abs(measured[0] - measured[1]) > 0.201:
                        raise ValueError(
                            f"Pair {number} differs by more than 0.2 LU after matching. Try a different window."
                        )
            if target.exists() or target.is_symlink():
                raise ValueError(f"Destination now exists: {target}")
            out.rename(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path, help="Source for take A")
    parser.add_argument("second", type=Path, help="Source for take B")
    parser.add_argument("destination", type=Path, help="New output directory")
    parser.add_argument(
        "--pair",
        type=float,
        nargs=3,
        action="append",
        metavar=("A_START", "B_START", "DURATION"),
        required=True,
        help="Start times and duration in seconds. Repeat for more passages.",
    )
    args = parser.parse_args()
    try:
        compare(
            args.first.expanduser(),
            args.second.expanduser(),
            args.destination.expanduser(),
            args.pair,
        )
    except (ValueError, OSError, OverflowError, sf.LibsndfileError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
