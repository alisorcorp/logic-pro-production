#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile"]
# ///
"""Measure a local PCM master and optionally check decoded AAC and MP3 copies."""

import argparse
import math
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from check_bounce import blocks

import numpy as np
import soundfile as sf

CODECS = (("aac", "192k", "m4a"), ("libmp3lame", "320k", "mp3"))


def ffmpeg(source, *args, level="error"):
    command = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-nostats",
        "-n",
        "-loglevel",
        level,
        "-i",
        str(source),
        "-map",
        "0:a:0",
        *args,
    ]
    result = subprocess.run(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
    )
    if result.returncode:
        raise ValueError("FFmpeg failed. " + result.stderr.strip()[-500:])
    return result.stderr


def loudness(path):
    log = ffmpeg(
        path,
        "-af",
        "ebur128=peak=true:framelog=verbose",
        "-f",
        "null",
        "-",
        level="info",
    )
    summary = log.rpartition("Summary:")[2]
    values = []
    for label in ("I", "LRA", "Peak"):
        match = re.search(rf"\b{label}:\s*([-+]?(?:\d+(?:\.\d+)?|inf))\s", summary)
        if not match:
            raise ValueError(
                f"Missing {label} in FFmpeg loudness summary. Check the ebur128 filter."
            )
        values.append(float(match[1]))
    return values


def level(value):
    return 20 * math.log10(value) if value > 0 else float("-inf")


def report(path, label):
    with sf.SoundFile(path) as src:
        if (
            not len(src)
            or src.channels > 2
            or src.format not in {"WAV", "WAVEX", "AIFF", "RF64", "FLAC"}
        ):
            raise ValueError("Use a nonempty mono or stereo WAV, AIFF or FLAC.")
        peak = estimate = 0.0
        for _, block, block_peak in blocks(src, 0, len(src)):
            peak = max(peak, float(np.max(np.abs(block))))
            estimate = max(estimate, block_peak)
    integrated, spread, true_peak = loudness(path)
    warning = (
        "   CHECK peaks above 0 dB" if max(peak, estimate) > 1 or true_peak > 0 else ""
    )
    print(
        f"{label}: {integrated:.1f} LUFS integrated   {spread:.1f} LU range   "
        f"{level(peak):.3f} dBFS sample   {level(estimate):.3f} dB 4x estimate   "
        f"{true_peak:.1f} dBTP (FFmpeg){warning}",
        flush=True,
    )


def check(path, codecs):
    if not path.is_file():
        raise ValueError(f"Missing local file: {path}")
    if not shutil.which("ffmpeg"):
        raise ValueError("FFmpeg with the ebur128 filter must be on PATH.")
    report(path, path.name)
    if not codecs:
        return
    with TemporaryDirectory(prefix="logic-codecs-") as tmp:
        for encoder, rate, ext in CODECS:
            codec = "AAC" if encoder == "aac" else "MP3"
            encoded = Path(tmp) / f"test.{ext}"
            decoded = Path(tmp) / f"{ext}.wav"
            # Each codec starts from the PCM master. Float preserves overs on decode.
            ffmpeg(
                path, "-map_metadata", "-1", "-c:a", encoder, "-b:a", rate, str(encoded)
            )
            ffmpeg(encoded, "-c:a", "pcm_f32le", "-rf64", "auto", str(decoded))
            report(decoded, f"{codec} {rate} decoded")
            decoded.unlink()
            encoded.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path, help="Mono or stereo WAV, AIFF or FLAC")
    parser.add_argument(
        "--codecs",
        action="store_true",
        help="Also encode and decode AAC 192k and MP3 320k in temporary files",
    )
    args = parser.parse_args()
    try:
        check(args.master.expanduser().resolve(), args.codecs)
    except (OSError, ValueError, sf.LibsndfileError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
