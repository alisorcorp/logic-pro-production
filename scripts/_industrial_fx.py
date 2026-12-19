"""Mechanical glitches, flybys, builds and washes for the industrial Sampler bank."""

import math
from functools import lru_cache

import numpy as np
from _industrial_dsp import (
    BEAT,
    RATE,
    STEP,
    TAU,
    band,
    env,
    fade,
    falloff,
    fit,
    gain,
    generator,
    high,
    hiss,
    hz,
    low,
    moving_band,
    noise,
    normalize,
    pan,
    put,
    rms,
    rms_db,
    room,
    sat,
    saw,
    sin,
    step_index,
    stereo,
    times,
    wave,
    zeros,
)
from scipy import ndimage as spnd


def exhaust(p, i):
    dur = [4, 8, 16, 32][i] * BEAT
    t = times(dur + 0.71)
    u = np.clip(t / dur, 0, 1)
    r = generator(880, p, i)
    y = 0
    for j in (-1, 1):
        grey = hiss(t, 90, 4200, r) * 0.72 + hiss(t, 4270, 13500, r) * 0.26
        airy = grey + 0.48 * hiss(t, 710, 2120, r)
        reson = moving_band(airy, 293 + 1920 * np.sin(u * 3.7 + 0.1 * j) ** 2, 0.117)
        y += pan(airy * 0.27 + reson * 1.53, 0.99 * j)
    a = env(t, 0.47 * dur, 0.68 * dur, 0.32 * dur + 0.66)
    return normalize(y * a[:, None], -16 if i > 1 else -18)


def lift(p, i):
    dur = [4, 8, 16, 32][i] * BEAT
    t = times(dur)
    u = t / dur
    rng = generator(213, p, i)
    body = 0
    for j in (-1, 1):
        mist = hiss(t, 347, 13100, rng) + 0.33 * hiss(t, 2000, 4300, rng)
        sweep = moving_band(mist, 374 + 7400 * u**2.21, 0.18)
        tone = 0.0
        for k in range(6):
            tone += (
                wave(
                    hz(40)
                    * 2 ** (1.29 * k + 2.9 * u**2.22 + 0.011 * j)
                    * (1 + 0.002 * np.cos(15 * t)),
                    rng.uniform(0, 6.3),
                )
                * (1 - np.clip((u - 0.76) * 4, 0, 0.91))
                / (2 + k)
            )
        x = (mist * 0.46 + sweep * 1.07) * u + 0.36 * tone
        x += 0.17 * hiss(t, 320, 2400, rng)
        body += pan(x, 0.965 * j)
    a = (
        (0.084 + 0.65 * u + 0.68 * u**5)
        * (0.89 + 0.11 * np.cos(t * TAU / STEP + 0.4))
        * env(t, dur * 0.18, dur - 0.048, 0.046)
    )
    return normalize(body * a[:, None], [-17, -14, -12, -10][i])


def hammer(p, i):
    # Marching combs on a filtered metallic layer, no pitch change
    dur = [1, 2, 4, 8][i] * STEP
    t = times(dur + 0.044)
    u = t / STEP
    r = generator(557, p, i)
    y = 0
    for j in (-1, 1):
        a = hiss(t, 2320, 13000, r) + 0.54 * hiss(t, 7520, 15500, r)
        for k, v in enumerate([1630, 2674, 3291, 5387, 7113]):
            a += 0.182 * np.sin(
                TAU * t * v * (1 + 0.02 * j) + 2.4 * np.sin(TAU * t * 1170)
            )
        comb = a - 0.53 * np.interp(
            t - (0.0014 + j * 0.0002 + 0.00022 * np.cos(u * 0.67 + j)), t, a, left=0
        )
        y += pan(comb, 0.94 * j)
    e = (
        (0.38 + 0.62 * falloff((t % STEP) / 0.023))
        * (0.37 + 0.63 * falloff(t / dur))
        * env(t, 0.0004, dur - 0.008, 0.046)
    )
    return normalize(y * e[:, None], [-17, -16, -16, -15][i])


def flux(kind, dir, seed=8347):
    rng = np.random.default_rng(seed + kind * 138 + dir)
    # The turbine is a harmonic stack that drops a fifth through the stereo field.
    dur = [3.43, 1.58, 6.82, 4.06][kind]
    peak = [1.402, 0.578, 2.33, 0.25][kind]
    t = times(dur)
    x = t - peak
    p = (1 + x / np.sqrt(x * x + [0.046, 0.009, 0.682, 0.028][kind])) * 0.5
    a = 1 / np.sqrt(1 + (x / [0.34, 0.175, 1.34, 0.53][kind]) ** 2)
    q = (0.82 * dir * (p * 2 - 1))[:, None]
    qst = np.sqrt(np.hstack((1 - q, 1 + q)))
    hz1 = [41.203, 41.203, 61.735, 41.203][kind]
    motion = 1.5 - 0.5 * p
    omega = hz1 * motion * (1 + 0.004 * sin(t, 4.78) + 0.003 * sin(t, 8.1, 0.7))
    z = 0
    for j in (1, 2, 3, 4, 5, 6, 8, 12, 17, 24, 31):
        v = wave(omega * j * (1 + rng.uniform(-0.005, 0.005)), rng.uniform(0.0, 5.86))
        z += v * (1.12 if j in (2, 3, 6, 12) else 0.465) / np.sqrt(j)
    z = band(sat(z, 2.21), 69 if kind != 2 else 176, 2930)
    grit = band(np.tanh(2.3 * high(z, 220, 2)), 488, 1920, 2)
    a2 = a ** (0.75 if kind == 2 else 1.3)
    signal = stereo(0.59 * z + 0.31 * grit) * qst * a2[:, None]
    for side in (1, -1):
        blade = np.zeros(len(t))
        for j in [0, 1, 2, 3, 4]:
            amplitude = 0.48 + 0.11 * math.cos(0.8 * j)
            if kind == 2:
                pitch = (1.0 - fade(t - 1.66 + side * 0.036, 1.54)) * 0.5 + 1.0
            else:
                pitch = motion
            pitch = (
                hz1
                * 2 ** (j + 1)
                * pitch
                * (1 + side * 0.00276 + 0.01 * sin(t, 0.29 + 0.14 * j))
            )
            blade += amplitude * wave(pitch, rng.uniform(0, 6.28)) / (j + 1.0) ** 0.49
        scratch = noise(t, 275, 6800, rng) * (0.38 + 0.62 * a)
        body = noise(t, 125, 690, rng)
        grain = sin(t, 24.0, 0.54) * 0.089 + sin(t, 4.8) * 0.106 + 0.82
        edge = blade * (0.12 if kind != 2 else 0.68) + 0.59 * scratch + body * 0.51
        signal += pan(edge * grain * a2, 0.9 * side) * (0.4 + 0.68 * qst)
    signal += high(room(signal, 2.25, 0.044, 144, 5160), 154) * 0.49
    return (
        high(signal, 90, 2)
        * env(t, 0.159 if kind != 2 else 0.76, t[-1] * 0.52, t[-1] * 0.478)[:, None]
    )


def whiten(x):
    return x / max(0.0000001, rms(x))


def tap(x, t0, goal=1, side=0):
    y = zeros(len(x))
    put(y, pan(x, side), round(t0 * RATE), goal)
    return y


def tilt(x, h):
    return band(x, 275, h, 2)


def to_level(z, dur, dbv, pk=-1.61):
    y = z * gain(dbv - rms_db(z[: round(RATE * dur)]))
    if np.max(abs(y)) > gain(pk):
        y = normalize(y, pk)
    return y


def space(x, secs=0.54, amount=0.24, rep=0):
    y = zeros(len(x) + round(RATE * secs))
    put(y, x, 0)
    z = room(y, secs, 0.009, 358, 5800)
    if rep:
        tap1 = tap(tilt(y, 3980)[:, ::-1], STEP * 1.5, rep, -0.47)
        y += tap1 + tap(tap1[:, ::-1], STEP * 1.5, 0.40, 0.4)
    y += z * amount
    y[-2200:] *= np.linspace(1.0, 0.0, 2200)[:, None]
    return y


def metal(t, r, scale=1.0):
    # Bell housing modes under a driven solenoid and very short bursts of scraped steel.
    def decay1(f):
        return np.exp(-t / f)

    u = t + 0.0033 * (1 - decay1(0.0017)) + 0.0014 * (1 - decay1(0.018))
    shell = np.zeros(len(t))
    for f, level, q in [
        (167, 0.63, 0.024),
        (235, 0.85, 0.029),
        (452, 0.88, 0.018),
        (781, 0.64, 0.038),
        (1106, 0.38, 0.045),
        (1955, 0.35, 0.014),
        (2786, 0.21, 0.031),
        (3914, 0.15, 0.018),
    ]:
        shell += np.sin(TAU * scale * u * f + r.uniform(-1, 1)) * level * decay1(q)
    grit = 0.72 * hiss(t, 1090, 5500, r) * decay1(0.011) + 0.34 * hiss(
        t, 226, 1100, r
    ) * decay1(0.027)
    return np.tanh((shell * 0.72 + grit) * 1.64) * env(t, 0.00026, t[-1] - 0.024, 0.022)


def switch(p):
    r = generator(992, p)
    t = times(0.231)
    lr = -1 if p == 60 else 1
    x = metal(t, r, 1.08 if p == 60 else 0.85)
    z = pan(x, lr * 0.55)
    z += tap(metal(t, r, 0.71), 0.014, 0.49, -0.69 * lr)
    z += tap(metal(t, r, 1.28), 0.033, 0.31, 0.05)
    a = tilt(z, 7200)
    # Tightly gate the contact click. Lose the high pitched body of the switching metal.
    t0 = np.arange(len(a)) / RATE
    a = (
        high(a, 565, 2)
        * (
            0.58 * env(t0, 0.00013, 0.007, 0.010)
            + 0.60 * env(t0 - 0.014, 0.001, 0.008, 0.008)
            + 0.28 * env(t0 - 0.031, 0.0001, 0.012, 0.018)
        )[:, None]
    )
    a += 0.28 * pan(coil(p)[: len(a)] * env(t0, 0.0007, 0.029, 0.013), -lr * 0.54)
    a = np.tanh(a * 1.75)
    return space(a, 0.67, 0.31, 0.18)


def coil(p):
    # Fold a detuned, wave-shaped motor chord into a comb of short, clipped grains.
    r = generator(711, p)
    t = times(0.52)
    u = hz(28) * (t + 0.0107 * (1 - np.exp(-t / 0.033)))
    z = 0
    for i in range(4):
        v = u * (1 + r.uniform(-0.012, 0.012))
        z += (
            saw(v * 2 + 0.21 * i)
            + 0.69 * saw(v * 3 + 0.097 * i)
            + 0.47 * saw(v * 6 + 0.071 * i)
        )
    a = np.tanh(0.85 * z + 0.28 * hiss(t, 400, 2400, r))
    a += 0.7 * band(a, 480, 2680)
    a += 0.25 * hiss(t, 203, 7360, r)
    a = np.tanh(a * 1.25)
    return a


def skips(p):
    r = generator(107, p)
    a = coil(p)
    patterns = {
        62: [
            (0, 0.38, 0.92, 1, 0, -0.42),
            (0.5, 0.25, 0.86, 0.76, 37, 0.48),
            (0.875, 0.17, 0.67, 0.83, 7, -0.32),
            (1.125, 0.16, 0.78, 1.06, 17, 0.47),
            (1.5, 0.4, 1, 0.58, 62, -0.14),
        ],
        63: [
            (0, 0.77, 0.94, 0.69, 110, 0.18),
            (1, 0.37, 0.77, 0.8, 110, -0.50),
            (1.50, 0.34, 0.87, 1.0, 110, 0.55),
            (2, 0.15, 0.76, 1.0, 110, -0.45),
            (2.25, 0.14, 0.73, 0.98, 110, 0.3),
            (2.5, 0.23, 0.95, 0.89, 112, 0.18),
        ],
        64: [
            (0, 0.19, 0.52, 0.65, 310, 0.47),
            (0.25, 0.20, 0.66, 0.65, 310, 0.32),
            (0.5, 0.22, 0.78, 0.65, 310, -0.1),
            (0.75, 0.23, 1.0, 0.65, 310, -0.42),
            (1, 0.74, 1, 0.5, 0, 0),
        ],
        65: [
            (0, 0.32, 0.89, 0.64, 16, -0.4),
            (0.5, 0.23, 0.76, 0.69, 106, -0.28),
            (0.78, 0.18, 0.79, 0.69, 106, 0.52),
            (1.25, 0.48, 0.91, 0.55, 19, 0.32),
        ],
    }
    y = zeros(step_index(3.32))
    for ix, (dt, dur, amp, speed, off, side) in enumerate(patterns[p]):
        t = times(dur * STEP)
        i = np.arange(len(t))
        sample_pos = (
            (off * 0.001 + (speed * t * (1 - 0.14 * t / t[-1]))) * RATE
        ).astype(int)
        x = a[sample_pos]
        if p in (62, 63):
            skip = [5, 4, 6, 4, 3, 3][ix]
            z = np.round(x[i // skip * skip] * 14.0) / 14
            x = x * 0.36 + z * 0.64
        x += 0.39 * metal(t, r, 1 + ix * 0.06)
        x = band(np.tanh(x * 0.95), 187, 5420, 2) * env(
            t, 0.00084, t[-1] - 0.004, 0.0035
        )
        put(y, pan(x, side), step_index(dt), amp)
    return space(y, 0.39, 0.265, 0.145 if p != 63 else 0.04)


def tear(p):
    # Reverse traction on a steel strip, then a small closing clack.
    r = generator(1881, p)
    m = 3 if p == 66 else 2
    t = times(STEP * m)
    q = t / t[-1]
    z = zeros(len(t))
    for j in [-1, 1]:
        a = hiss(t, 470, 3200, r)
        for pitch in [399, 542, 1006, 2327]:
            z0 = wave(
                pitch * (0.48 + 0.56 * q**2 + 0.17 * q * np.sin(q * 4 + j))
                + 0.092 * pitch * a
            )
            a += 0.39 * z0
        x = a * 0.62 + np.tanh(coil(p + j)[: len(t)] * 1.23) * 0.75
        cells = np.minimum(np.floor(q * m * 4).astype(int), m * 4 - 1)
        pat = np.array(
            [1.0, 0.58, 0.42, 1.0, 1.0, 0.3, 0.73, 1.0, 0.21, 1.0, 0.28, 0.88]
        )[-m * 4 :]
        gate = spnd.gaussian_filter1d(pat[cells], 39)
        x = np.tanh(x) * gate * q**1.56
        z += pan(x, j * 0.81)
    z = band(z, 335, 5200, 2) * env(t, 0.004, t[-1] - 0.026, 0.007)[:, None]
    t0 = times(0.105)
    put(z, pan(metal(t0, r, 0.73), 0.22), len(z) - round(RATE * 0.025), 0.58)
    return space(z, 0.62, 0.28)


def brittle(p):
    r = generator(221, p)
    t = times(0.24)
    z = zeros(len(t))
    for j, a in enumerate([0, 0.012, 0.021, 0.033, 0.061, 0.073, 0.116, 0.162]):
        u = times(r.uniform(0.003, 0.012))
        x = hiss(u, 860, r.uniform(5023, 8100), r) + 0.55 * np.sin(
            TAU * (454 + 525 * j) * u
        )
        x *= env(u, 0.00039, u[-1] - 0.002, 0.0017)
        put(
            z,
            pan(x, (-1) ** j * 0.70),
            round(a * RATE),
            0.49 if j in [0, 3, 7] else 0.29,
        )
    put(z, pan(metal(t, r, 0.56), -0.32), 0, 0.55)
    return space(band(np.tanh(z * 1.35), 300, 7150), 0.83, 0.34, 0.18)


@lru_cache(maxsize=1)
def fracture_body(p):
    if p < 62:
        return switch(p)
    if p < 66:
        return skips(p)
    if p < 68:
        return tear(p)
    return brittle(p)


def fracture(p, i):
    z = fracture_body(p)
    z = np.tanh(z * 1.97)
    return normalize(z, -1.3) * gain([-13.0, -7.0, -2.8, 0][i])


@lru_cache(maxsize=1)
def plume(p):
    # Central white noise with two independently moving outer bands. Lose the top octave first.
    r = generator(12083, p)
    L = [14, 17, 12][p - 60] * BEAT
    t = times(L)
    u = t / BEAT
    a = hiss(t, 2450, 14900, r)
    z = zeros(len(t))
    for j, side in enumerate([-1, 1]):
        raw = r.normal(0, 1, len(t))
        h = whiten(band(raw, 6020, 15900, 2))
        m = whiten(band(raw, 2300, 7150, 2))
        f = whiten(band(raw, 850, 3550, 2))
        w = whiten(band(raw, 510, 1730, 2))
        x = (0.82 * h + 0.17 * a) * np.exp(-t / 1.34) + (0.60 * m + 0.29 * a) * np.exp(
            -t / 2.57
        )
        x += 0.41 * f * np.exp(-t / 3.04) + 0.13 * w * np.exp(-t / 3.24)
        x *= 1 + 0.20 * side * np.sin(
            TAU * (0.51 * t + 0.11 * np.sin(0.88 * t)) + 0.21 * p
        )
        z[:, j] = x
    dust = 0.46 * np.exp(-t / 0.124) + 0.83 + 0.17 * np.sin(np.pi * fade(t, 1.10))
    y = low(z, 16500, 3)
    if p == 62:
        y = low(y, 11850, 2)
    if p == 61:
        y += 0.14 * band(y, 3160, 8820, 2)
    duck = 1.0 - (0.10 + 0.212 * fade(t, 0.77)) * fade((u + 0.017) % 1, 0.016) * (
        1 - fade((u + 0.017) % 1 - 0.06, 0.33)
    )
    y *= (env(t, 0.011, L * 0.62, L * 0.371) * dust * duck)[:, None]
    y += room(y, 1.75, 0.034, 2080, 11300) * 0.32
    y[-3600:] *= np.linspace(1, 0, 3600)[:, None]
    return y


def whiteout(p, i):
    return to_level(plume(p), 0.258, [-25.1, -21.53, -18.05, -16.25][i])


def flyby(p, i):
    fx = flux(i, -1 if i % 2 else 1)
    return fit(fx, [-29.5, -31.2, -34.6, -31.3][i], [-14, -12.0, -18, -13.3][i])
