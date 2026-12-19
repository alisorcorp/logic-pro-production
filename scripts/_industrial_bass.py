"""Bass and short rhythmic layers for the industrial Sampler bank."""

import math

import numpy as np
from _industrial_dsp import (
    BEAT,
    RATE,
    STEP,
    TAU,
    band,
    decay,
    env,
    falloff,
    fit,
    generator,
    high,
    hiss,
    hz,
    low,
    moving_band,
    noise,
    normalize,
    pan,
    rect,
    sat,
    saw,
    sin,
    times,
    zeros,
)


def core(p, i):
    # A quarter note breathes around the kick. On backbeats it comes through earlier.
    t = times(BEAT + 0.013)
    f = hz(p)
    u = TAU * f * (t - 0.088)
    b = TAU * t / STEP
    puls = 0.914 + 0.086 * np.cos(b - 1.038)
    x = (
        np.sin(u)
        + 0.59 * np.sin(2 * u - 0.47)
        + 0.213 * np.sin(3 * u - 0.51)
        + 0.059 * np.sin(4 * u + 0.6)
    )
    x = low(np.tanh(1.6 * x), min(164, f * 3.8), 3)
    if i == 0:
        e = env(t, 0.034, BEAT - 0.051, 0.057)
    if i == 1:
        e = env(t, 0.016, BEAT - 0.03, 0.038)
    if i == 2:
        e = env(t - 0.022, 0.098, BEAT - 0.024, 0.03)
    if i == 3:
        e = env(t - 0.047, 0.067, BEAT - 0.023, 0.025)
    if i == 4:
        e = env(t - 0.019, 0.057, BEAT - 0.019, 0.024)
    x = puls * x * e
    return normalize(x, [-10.3, -7.4, -5.45, -4.8, -5.1][i])


def ratchet(p, i):
    # Triple pulse of work-hardened low harmonics, phase coupled to the sub
    t = times(BEAT + 0.012)
    base = hz(p)
    u = base * (t - 0.088)
    x = TAU * u
    e = env(t - 0.033, 0.089, BEAT - 0.026, 0.034)
    if i < 2:
        e = env(t, 0.022, BEAT - 0.026, 0.029)
    if i == 5:
        e = env(t - 0.051, 0.058, BEAT - 0.023, 0.028)
    damp = np.maximum(0, (t / STEP - 0.003) % 1)
    x1 = (
        0.75 * np.sin(2 * x - 0.47)
        + 0.89 * np.sin(3 * x - 0.15)
        + 0.60 * np.sin(4 * x - 0.25)
        + 0.13 * np.sin(5 * x + 0.3)
    )
    x1 += 0.37 * saw(2 * u - 0.02) + 0.117 * rect(3 * u + 0.55, 0.71)
    grit = np.sin(x * 2 + np.sin(x * 3) * (0.17 + 0.14 * np.sin(t * 8)))
    y = np.tanh(x1 * 1.78 + 0.38 * grit + 0.45 * np.sin(x))
    y += 0.35 * moving_band(y, 228 + np.exp(-damp * 3) * 331, 0.225)
    y = band(y, 101, 1600, 2) + band(y, 95, 257, 2) * 0.4
    z = 0.66 + 0.34 * np.exp(-damp * 2)
    z *= 1 - 0.26 * np.exp(-(((damp - 0.95) / 0.066) ** 2))
    z *= 0.86 + 0.14 * np.cos(TAU * (t / BEAT + 0.04 + i * 0.157))
    y *= z * e
    return normalize(y, [-14, -10.6, -9.4, -8.3, -8.9, -7.6][i])


def neck(t, base, vel, side, r):
    # Rough octave stack. Slightly different clocks in each channel.
    y = 0
    u = base * t
    for j, n in enumerate([1, 1, 2, 2, 3, 4, 4]):
        p = u * n * (1 + (r.uniform(-0.007, 0.007) + 0.004 * side))
        p += r.random() * 3 + 0.009 * np.sin(u * TAU * 2.02)
        y += saw(p) * (1 if n < 3 else 0.52)
    return y * 0.75


def rail(p, i):
    t = times(STEP + 0.018)
    v = t / STEP
    freq = hz(p)
    r = generator(9, i, p)
    src = noise(t, 1500, 13500, r)
    body = 0
    for j in (-1, 1):
        u = t * freq
        m = u * 2 + 0.033 * np.sin(TAU * u * 1.011) + 0.05 * np.sin(TAU * u * 3.012)
        z = neck(t, freq, i, j, r)
        z += 1.2 * saw(m + 0.009 * j) + 0.65 * rect(u * 3.02 + 0.23, 0.36)
        z += 0.29 * np.sin(2 * TAU * u) * (2 + np.sin(12 * TAU * u + 0.88))
        z += 0.26 * hiss(t, 1320, 9700, r) + 0.31 * src
        z = high(z, 129)
        # wave folding before the resonant edge
        drive = 1.16 + 0.031 * i
        z = 0.72 * np.tanh(z * drive) + 0.41 * np.sin(z * drive * 1.1)
        cf = [700, 1170, 1690, 930, 2900, 1230, 3600][i] + (np.exp(-v * 3.2)) * [
            1620,
            2790,
            2970,
            3880,
            2010,
            3410,
            2280,
        ][i]
        if i == 5:
            cf = 830 + v**1.3 * 3540
        cf = 2140 + 0.43 * (cf - 2270) + 0.3 * (i - 3) * 151
        res = moving_band(z, cf * (1 + j * 0.085), 0.32)
        x = np.tanh((z + 1.46 * res) * 1.55)
        z = (
            0.54 * band(x, 347, 4600)
            + 0.66 * band(x, 1800, 7370, 2)
            + 0.44 * band(x, 2890, 12400, 2)
        )
        z -= band(z, 600, 1210, 2) * 0.13
        z += 0.17 * res
        body += pan(z, j * 0.82)
    e = env(t, 0.0019, STEP - 0.013, 0.027)
    e *= 0.28 + 0.72 * np.exp(-v * 2.97)
    g = [-21, -17, -15, -14, -12, -12, -11][i]
    return normalize(body * e[:, None], g)


def rasp(p, i):
    # Three sixteenths of rasp from a grinding saw and phase distortion. Each chosen by velocity.
    t = times(3 * STEP + 0.017)
    v = t / (3 * STEP)
    f = hz(p)
    r = generator(19, i, p)
    body = 0
    u = t * f
    common = (
        rect(u * 2 + 0.06 * np.sin(u * TAU), 0.53 + 0.041 * np.sin(v * 6)) * 1.2
        + saw(4 * u + 0.07)
        + 0.86 * saw(u + 0.5)
    )
    for j in (-1, 1):
        z = neck(t, f, i, j, r) + 0.72 * common
        z += 0.64 * np.sin(
            TAU * (u * 5.02 + j * 0.031) + 1.27 * np.sin(TAU * (2 * u + 0.20))
        )
        z += 0.113 * hiss(t, 860, 16700, r)
        z = high(z, 105, 2)
        z = np.tanh(z * 1.63) + 0.12 * np.sin(z * 2.51)
        cf = [
            550 + 1800 * np.exp(-v * 5),
            1230 + 1180 * np.cos(2.1 * v),
            900 + 2900 * v,
            1220 + 2840 * np.sin(np.pi * 0.93 * v) ** 2,
            1300 + 2630 * np.exp(-v * 4.32),
            700 + 3400 * (0.5 + 0.5 * np.cos(TAU * v * 2)),
        ][i]
        cf = (1770 + (cf - 1570) * 0.34) * (1 + j * 0.091)
        part = moving_band(z, cf, 0.22)
        top = moving_band(z, cf * 0.42 + 2740, 0.22)
        raw = 1.84 * part + 1.49 * top + z
        out = np.tanh(raw * 2)
        out = (
            0.45 * band(out, 138, 2600, 2)
            + 0.75 * band(out, 1460, 6850, 2)
            + 0.41 * band(out, 2800, 9100, 2)
            + 0.13 * band(out, 5760, 14100)
        )
        out += 0.33 * part + 0.35 * top
        out -= 0.36 * band(out, 570, 1300, 2)
        body += pan(out, 0.91 * j)
    # Hollow out the start of the second pulse.
    e = env(t, 0.0033, 3 * STEP - 0.018, 0.027)
    e *= 0.785 + 0.215 * np.cos(v * TAU * 3 - 1.73)
    if i in (1, 4):
        e *= 0.96 - 0.42 * np.exp(-(((v - 0.38) / 0.18) ** 2))
    if i == 3:
        e *= 0.94 - 0.48 * np.exp(-(((v - 0.25) / 0.18) ** 2))
    return normalize(body * e[:, None], [-16, -12.6, -10, -9.5, -9.5, -9.7][i])


def stack(p, i):
    t = times(BEAT + 0.014)
    f = hz(p)
    v = t / BEAT
    rng = generator(50, p, i)
    x = 0
    for j in (-1, 1):
        # Opening and closing the combed noise band gives a cyclical chug, no bent pitches
        y = (
            neck(t, f, i, j, rng)
            + 0.92 * rect(t * f, 0.26)
            + 0.20 * hiss(t, 2700, 13870, rng)
        )
        y = high(y, 173, 2)
        y = sat(y + np.sin(8 * TAU * f * t + 0.38 * y) * 0.32, 1.85)
        dly = 0.00074 + 0.0005 * np.cos(2 * np.pi * (0.81 * v + i * 0.104) + j * 0.26)
        yout = y - 0.48 * np.interp(t - dly, t, y, left=0)
        yout = np.tanh(yout + 0.39 * band(yout, 124, 410))
        yout = band(yout, 156, 4500 + i * 690, 3)
        yout += band(yout, 2100, 6700) * 0.86 - 0.44 * band(yout, 165, 440)
        x += pan(yout, j * 0.95)
    e = env(t - 0.049, 0.078, BEAT - 0.014, 0.022) * (
        0.84 + 0.16 * np.cos(8 * np.pi * v - 1.6)
    )
    return normalize(x * e[:, None], [-14.2, -12, -10.1, -8.8][i])


def pressure(p, i):
    # Cropped unison, resonant band tracking velocity. Sharp onset, no portamento.
    nsteps = [1, 1, 1, 1, 2, 2, 3, 3][i]
    dur = nsteps * STEP
    t = times(dur + 0.037)
    u = t / dur
    r = generator(836, p, i)
    f = hz(p)
    y = 0
    for j in (-1, 1):
        x = np.zeros(len(t))
        for n in range(6):
            deg = f * t * (1 + r.uniform(-0.012, 0.012) + 0.006 * j)
            q = deg + (0.13 if n < 2 else r.uniform(0.01, 0.87))
            a = saw(q * (1 if n < 4 else 2)) + 0.25 * rect(q * 2, 0.29 + 0.038 * j)
            a = 0.7 * a + 0.29 * np.sin(q * TAU * 2 + 0.96 * np.sin(3 * TAU * q))
            x += a * (1 if n == 0 else 0.71)
        x += 0.48 * np.sin(2 * TAU * t * f + 0.3) + 0.88 * saw(t * f + 0.1)
        x += 0.118 * hiss(t, 1073, 9600, r)
        x = np.tanh(high(x, 118) * 1.34)
        # Resonant midrange moves once per key, with a stereo fringe
        cf = [643, 1073, 1863, 2312, 912, 1830, 1023, 2200][i]
        cut = cf * (1 + j * 0.066) * (0.75 + 0.35 * falloff(u * 2.76))
        q = moving_band(x, cut, 0.214)
        edge = moving_band(x, cut * 1.8, 0.26)
        x2 = high(x, 170, 2)
        x2 = np.tanh(x2 * 1.63 + q * 3.4 + edge * 2.0)
        x2 += q * 1.16 + edge * 0.37
        x2 += high(x2, 2410, 2) * 0.37
        x2 = band(x2, 152, 6260)
        x2 += 0.27 * band(x2, 487, 1360, 2)
        y += pan(x2, 0.967 * j)
    envp = env(t, 0.0021, dur - 0.02, 0.052) * (
        0.5 + 0.50 * falloff((t - 0.011) / 0.047)
    )
    a = 0.84 + 0.16 * np.cos(TAU * t / STEP - 1.18)
    return normalize(
        y * (envp * a)[:, None], [-14, -10, -9.2, -8.3, -11.1, -9, -11.6, -8.2][i]
    )


def force(p, i):
    # octave & third partial driven through a bass cabinet, rounded pick on the offbeat.
    dur = [1, 2, 3, 4][i] * STEP
    t = times(dur + 0.024)
    r = generator(667, p, i)
    u = t / STEP
    y = 0
    f = hz(p)
    for j in (-1, 1):
        a = f * t * (1 + 0.006 * j)
        y0 = (
            0.72 * saw(a * 2 + 0.05)
            + 0.49 * rect(a * 3 - 0.16, 0.48)
            + 0.56 * saw(a * 4.03 + 0.3)
        )
        y0 += 0.81 * np.sin(2 * TAU * a - 0.4) + 0.95 * np.sin(TAU * 3 * a + 0.2)
        y0 += 0.077 * hiss(t, 2400, 8500, r)
        # More body than fizz
        y0 = np.tanh(y0 * 2.91)
        y0 += 0.59 * band(y0, 88, 175) + 0.28 * band(y0, 1220, 4630)
        y0 -= 0.46 * band(y0, 300, 920)
        y += pan(band(y0, 76, 6200), j * 0.67)
    a = (
        env(t, 0.0021, dur - 0.013, 0.032)
        * (0.80 + 0.20 * np.cos(u * TAU - 1))
        * (0.68 + 0.32 * np.exp(-3 * t / dur))
    )
    return normalize(y * a[:, None], [-13.6, -10.7, -10.6, -12][i])


def carbide(p, v):
    # Unison saws through an intentionally lopsided clipper. The fifth is part of the patch.
    rng = np.random.default_rng(9841 + p * 31 + v * 7)
    sustain = [0.054, 0.137, 0.312, 0.711][v]
    tail = [0.043, 0.060, 0.103, 0.147][v]
    t = times(sustain + tail + 0.021)
    out = zeros(len(t))
    for side in [-1, 1]:
        y = 0
        d0 = 0.0024 if side == -1 else 0.0071
        for ix, (semi, vol) in enumerate(
            [(0, 1.0), (7, 0.682), (12, 0.59), (19, 0.19)]
        ):
            u = np.maximum(0, t - d0 - ix * 0.0014)
            ff = hz(p + 12 + semi)
            pitch = ff * 2 ** (
                (
                    0.215 * np.exp(-u / 0.037)
                    + 0.057 * side
                    + 0.039 * math.sin(p + 0.47 * ix)
                    + 0.019 * sin(u, 5.1 + ix * 0.2, -0.4)
                )
                / 12
            )
            phase = np.cumsum(pitch) * np.pi * 2 / RATE + rng.uniform(-0.39, 0.39)
            tone = 0
            for i in range(1, min(int(7800 / ff), 38)):
                tone += (
                    np.sin(
                        i * phase
                        + 0.000018 * ff * i * i * u
                        + (0.33 if i % 2 else -0.8)
                    )
                    * np.cos(0.235 * i)
                    * i ** (-1.085 if v > 1 else -1.04)
                )
            y += (
                tone
                * vol
                * decay(u, 0.09 if v == 0 else 0.205 if v == 1 else 1.8, 0.0011)
            )
        y += noise(t, 1900, 9780, rng) * decay(t, 0.016, 0.00043) * 0.86
        # Asymmetric saturation into a dark cabinet with a short comb reflection.
        y = high(y, 144, 2)
        a = np.tanh(2.42 * (y + 0.068)) - np.tanh(0.16456)
        a = np.tanh(2.13 * high(a, 594, 1) + 0.51 * a)
        cabinet = np.zeros(len(t))
        for i, (f1, f2, amt) in enumerate(
            [
                (98, 204, 0.74),
                (217, 330, 0.62),
                (406, 760, 0.63),
                (785, 1460, 0.30),
                (1530, 2710, 0.74),
                (2680, 3950, 0.46),
                (4210, 5830, 0.18),
            ]
        ):
            cabinet += amt * band(a, f1, f2, 2)
        z = 0.5 * low(a, 4750) + 0.77 * cabinet
        z[68:] += 0.17 * z[:-68]
        envelope = env(t, 0.0013, sustain, tail) * (0.79 + 0.28 * np.exp(-t / 0.054))
        out += pan(high(z, 102) * envelope, 0.79 * side)
    return high(out, 103) * env(t, 0.0011, t[-1] - 0.011, 0.010)[:, None]


def cabinet(p, i):
    return fit(carbide(p, i), [-23.4, -22.6, -22.14, -21.4][i], -9.6)
