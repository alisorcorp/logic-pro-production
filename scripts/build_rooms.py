#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile"]
# ///
"""Synthesize stereo convolution impulses locally without reading any audio."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from _industrial_dsp import room_impulse
from _instruments import RATE, decay, impulse, noise, times


def orchestral_room():
    """Composite of the three independent responses in the orchestral send."""
    rng = np.random.default_rng(470519)
    result = np.zeros((round(4.8 * RATE), 2), dtype="float32")
    for pre, length, lo, hi, level in (
        (0.041, 3.70, 175, 1550, 0.75),
        (0.027, 2.93, 1550, 9600, 0.86),
        (0.100, 4.80, 168, 4260, 0.28),
    ):
        h = impulse(rng, length, pre, lo, hi)
        h /= np.sqrt((h**2).sum(axis=0)) / np.sqrt((hi - lo) / (RATE / 2))
        result[: len(h)] += h.astype("float32") * level
    return result


def vowel_reflections():
    """Four clusters per side with no feedback. Feed this from the held vowels."""
    rng = np.random.default_rng(1016)
    t = times(0.92)
    response = np.zeros((len(t), 2))
    for channel in (0, 1):
        for center, width, amount in (
            (0.063 + 0.016 * channel, 0.11, 0.59),
            (0.134 - 0.012 * channel, 0.15, 0.76),
            (0.210 + 0.031 * channel, 0.21, 0.63),
            (0.320 - 0.018 * channel, 0.36, 0.44),
        ):
            window = np.exp(-0.5 * ((t - center) / (0.275 * width)) ** 2)
            window *= 1 - np.exp(-np.maximum(0, t - 0.036) / 0.027)
            response[:, channel] += rng.standard_normal(len(t)) * window * amount
        response[:, channel] /= np.sqrt((response[:, channel] ** 2).sum())
    return response.astype("float32")


def hall(rng, long):
    """Different starts and decay times for the bass, mids, air and late bloom."""
    t = times(6.7)
    result = np.zeros((len(t), 2), dtype="float32")
    for lo, hi, pre, length, level in (
        (135, 445, 0.054, 4.99, 0.73),
        (445, 2080, 0.031, 4.30, 0.89),
        (2080, 8400, 0.022, 2.67, 0.84),
        (220, 3600, 0.174, 4.98, 0.30),
    ):
        if long:
            length *= 1.27
            pre += 0.017
        envelope = decay(np.maximum(t - pre, 0), length / 6.91, 0.018 + 0.01 * level)
        h = (
            np.column_stack([noise(rng, t, lo, hi) for _ in range(2)])
            * envelope[:, None]
        )
        h /= np.sqrt((h * h).sum(axis=0))
        result += h * np.sqrt((hi - lo) / (RATE / 2)) * level
    # A handful of discrete reflections separate the two sides early in the tail.
    for left, right, level in (
        (25.7, 37.8, 0.123),
        (48, 41.1, 0.14),
        (69.8, 55.9, 0.114),
        (101, 95, -0.081),
        (115.7, 131.3, 0.067),
        (171, 163, -0.048),
    ):
        result[round(left * 0.001 * RATE), 0] += level
        result[round(right * 0.001 * RATE), 1] += level
    return result


def build(target):
    target = target.expanduser()
    if target.exists() or target.is_symlink():
        raise ValueError(f"Choose a new folder. Destination already exists: {target}")
    target = target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(89722)
    rooms = {
        "PM Hall": orchestral_room(),
        "PM Vowel Reflections": vowel_reflections(),
        "NY Cathedral": hall(rng, False),
        "NY String Hall": hall(rng, True),
        "VD Choir Vault": room_impulse(5.35, 0.042, 240, 7800),
        "VD Steel Room": room_impulse(1.12, 0.012, 707, 11500),
    }
    with TemporaryDirectory(dir=target.parent) as tmp:
        folder = Path(tmp) / "Rooms"
        folder.mkdir()
        for name, audio in rooms.items():
            if not np.isfinite(audio).all() or not 0 < np.max(np.abs(audio)) < 1:
                raise ValueError(f"Invalid impulse for {name}")
            sf.write(folder / (name + ".wav"), audio, RATE, subtype="FLOAT")
            print(f"{name}  {len(audio) / RATE:.2f} s")
        if target.exists() or target.is_symlink():
            raise ValueError(f"Destination now exists: {target}")
        folder.rename(target)
    print(f"Built {len(rooms)} stereo impulses in {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="New folder for the impulse responses"
    )
    try:
        build(parser.parse_args().destination)
    except (OSError, ValueError, sf.LibsndfileError) as exc:
        parser.error(str(exc))
