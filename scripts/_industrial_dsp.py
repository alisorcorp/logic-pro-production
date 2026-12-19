"""Shared Vesper Drive synthesis. Stereo arrays at 48 kHz, times in seconds."""

import numpy as np
from scipy import signal as sg

RATE = 48_000
BPM = 132
STEP_FRAMES = RATE * 60 / (BPM * 4)
TICKS_PER_STEP = 240
STEP = STEP_FRAMES / RATE
BEAT = STEP * 4
TAU = np.pi * 2


def db(x):
    return 20 * np.log10(np.maximum(1e-9, x))


def rms(x):
    return np.sqrt(np.mean(x * x))


def normalize(x, n=-5):
    return x * (10 ** (n / 20) / (np.max(abs(x)) + 1e-9))


def rms_db(x):
    return db(rms(x))


def step_index(t):
    return round(round(t * TICKS_PER_STEP) * STEP_FRAMES / TICKS_PER_STEP)


def hz(p):
    return 440 * 2 ** ((p - 69) / 12)


def gain(d):
    return 10.0 ** (d / 20.0)


def stereo(y):
    return np.column_stack((y, y)) if y.ndim == 1 else y


def pan(y, p):
    return stereo(y) * np.sqrt(np.array([1 - p, 1 + p], dtype="f"))


def zeros(t):
    return np.zeros((int(t), 2), dtype="f")


def times(d):
    return np.arange(round(RATE * d)) / RATE


def fade(t, length):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(t / length, 0.0, 1.0))


def env(t, a, su, r):
    return fade(t, a) * (1 - fade(t - su, r))


def decay(t, d, a=0.0007):
    return np.exp(-t / d) * (1 - np.exp(-t / a))


def sin(t, f, o=0):
    return np.sin(np.pi * 2 * f * t + o)


def wave(f, o=0):
    return np.sin(np.cumsum(f) * 2 * np.pi / RATE + o)


def fil(x, fc, typ, n=3, causal=False):
    z = sg.butter(n, fc, btype=typ, fs=RATE, output="sos")
    return (sg.sosfilt if causal else sg.sosfiltfilt)(z, x, axis=0).astype("f")


def low(x, f, n=3):
    return fil(x, f, "low", n)


def high(x, f, n=3):
    return fil(x, f, "high", n)


def band(x, a, b, n=3):
    return fil(x, [a, b], "band", n)


def noise(t, a, b, rng, order=3):
    return normalize(band(rng.standard_normal(len(t)), a, b, order), 0)


def sat(x, drive=1.0):
    return np.tanh(x * drive) / np.tanh(drive)


def put(y, x, i, d=1):
    a = max(-i, 0)
    b = min(len(y) - i, len(x))
    if b > a:
        y[i + a : i + b] += x[a:b] * d


def fit(x, level, pk):
    return normalize(x, min(pk, level + float(db(abs(x).max()) - rms_db(x))))


def generator(*a):
    return np.random.default_rng([74414] + list(a))


def hiss(t, lo, hi, r):
    x = band(r.standard_normal(len(t)), lo, hi, 2)
    return x / np.sqrt(np.mean(x * x))


def falloff(x):
    return np.exp(-np.maximum(x, 0))


def moving_band(x, hzcurve, rq=0.17):
    # Interpolate a bank of bandpass filters at each frame.
    starts = np.geomspace(
        max(hzcurve.min() * 0.75, 26), min(16500, hzcurve.max() * 1.23), 13
    )
    y = np.zeros_like(x)
    for i, f in enumerate(starts):
        w = np.clip(1 - abs(np.log(hzcurve / f) / np.log(starts[1] / starts[0])), 0, 1)
        if w.max() < 0.0001:
            continue
        y += band(x, f * (1 - rq), min(21700, f * (1 + rq)), 2) * w
    return y


def saw(t):
    return 2 * (t - np.floor(t + 0.5))


def rect(t, rate=0.5):
    return np.where(t % 1 < rate, 1.0, -1.0)


def drift(t, r):
    return (
        np.cumsum(
            (
                0.00109 * np.sin(TAU * r.uniform(0.09, 0.38) * t + 6 * r.random())
                + 0.00097 * np.sin(TAU * r.uniform(0.65, 1.65) * t + r.random() * 6)
                + 0.00074 * np.sin(TAU * r.uniform(3.9, 5.7) * t + r.random() * 6)
            )
        )
        / RATE
    )


def room(x, secs, pre, lo=260, hi=6400):
    # single stereo return
    y = zeros(len(x))
    t = times(secs)
    rng = np.random.default_rng(7916)
    for j in range(2):
        h = noise(t, lo, hi, rng, 2) * decay(np.maximum(0, t - pre), secs / 6.91, 0.022)
        h = h / np.sqrt(np.sum(h**2)) * np.sqrt((hi - lo) / (RATE / 2))
        for m, ms in enumerate([0.005, 0.012, 0.026, 0.046, 0.062, 0.089]):
            h[
                min(len(h) - 1, round(RATE * (pre + ms + rng.uniform(-0.003, 0.003))))
            ] += (0.087 - 0.01 * m) * (-1) ** m
        y[:, j] = sg.oaconvolve((0.78 * x[:, j] + 0.22 * x[:, 1 - j]), h.astype("f"))[
            : len(x)
        ]
    return y


def room_impulse(seconds, pre, low_hz, high_hz):
    x = zeros(round(seconds * RATE))
    x[0] = 1
    return room(x, seconds, pre, low_hz, high_hz)
