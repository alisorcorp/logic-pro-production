"""Kick, snare, toms and metal for the industrial Sampler bank."""

import numpy as np
from _industrial_dsp import (
    band,
    decay,
    env,
    falloff,
    fit,
    generator,
    high,
    hiss,
    low,
    noise,
    normalize,
    pan,
    sat,
    sin,
    stereo,
    times,
    wave,
    zeros,
)


def kick(p, i):
    t = times(0.435)
    # pitch arc, transient and body of a short, hard-clipped machine kick
    f = (
        45.9
        + 42.4 * falloff((t - 0.019) / 0.031)
        + 58 * falloff(t / 0.013)
        + 251 * falloff(t / 0.0023)
        + 1960 * falloff(t / 0.00064)
    )
    z = wave(f, 0.23)
    skin = (
        0.137
        * wave(139 + 119 * falloff(t / 0.029) + 770 * falloff(t / 0.0036), 0.2)
        * decay(t, 0.025, 0.00026)
    )
    edge = 0.28 * wave(2030 + 3130 * falloff(t / 0.0021)) * decay(t, 0.006, 0.00007)
    e = env(t, 0.00015, 0.122, 0.17) * falloff((t - 0.019) / 0.077)
    impact = np.tanh((z + skin) * e * (2.55 + 0.22 * i))
    x = impact + 0.35 * band(impact, 58, 118, 2) + edge
    x = high(x, 24) * env(t, 0.00019, 0.17, 0.132)
    x = low(x, 10100, 3)
    return normalize(x, [-9, -4.8, -2.45][i])


def fire(p, i):
    # Kick click and sand
    t = times(0.166)
    r = generator(0, p, i)
    x = hiss(t, 1820, 10500, r) * decay(t, 0.0061, 0.00019)
    x += 0.64 * hiss(t, 170, 2400, r) * decay(t, 0.018, 0.0002)
    x += 2.3 * wave(1800 + 2200 * falloff(t / 0.0015)) * decay(t, 0.004, 0.0001)
    x += 0.38 * hiss(t, 3510, 14500, r) * decay(t, 0.017, 0.00032)
    x = np.tanh(0.76 * x) * env(t, 0.00010, 0.097, 0.049)
    return normalize(x, [-13, -9, -7][i])


def air_brake(p, i):
    roll = p in (37, 39)
    t = times(0.234 if roll else 0.405)
    r = generator(23, p, i)
    tr = [0.78, 0.91, 1.0][i]
    b = {37: 163.5, 39: 174.7, 38: 146.9, 40: 148.3}[p] + (i - 2) * 0.43
    f = (
        b
        + 118 * falloff(t / 0.00775)
        + 273 * falloff(t / 0.0022)
        + 533 * falloff(t / 0.00068)
        + 8 * falloff(t / 0.021)
    )
    tone = 1.26 * wave(f, 0.14) * decay(t, (0.031 if roll else 0.049) * tr, 0.00016)
    tone += (
        0.47
        * wave(b * 1.72 + 122 * falloff(t / 0.0106) + 280 * falloff(t / 0.0029), 1.1)
        * decay(t, 0.016, 0.0001)
    )
    tone += 0.21 * wave(771 + 339 * falloff(t / 0.005), 0.27) * decay(t, 0.006, 0.00023)
    tone += (
        0.43 * wave(1651 + 1730 * falloff(t / 0.002), 0.38) * decay(t, 0.0017, 0.000045)
    )
    body = np.tanh(2.01 * tone) * 1.03
    body = low(body, 1730, 2) * env(
        t, 0.0001, 0.062 if roll else 0.117, 0.046 if roll else 0.094
    )
    body += band(stereo(tone)[:, 0], 110, 203, 2) * 0.36
    c = hiss(t, 2950, 6100, r)
    z = stereo(body)
    tip = hiss(t, 1600, 10230, r) * decay(t, 0.0067, 0.00013) * 1.07
    wirelev = [0.385, 0.384, 0.396][i] * (1.73 if roll else 1.0)
    for j in range(2):
        clap = (
            0.39 * c
            + 0.43 * hiss(t, 3020, 6670, r)
            + 0.26 * hiss(t, 1680, 4300, r)
            + 0.194 * hiss(t, 6030, 14400, r)
        )
        burst = decay(t, 0.024, 0.0001)
        for lag, fac in [(0.0062, 0.46), (0.0121, 0.56), (0.0193, 0.44)]:
            burst += fac * decay(np.maximum(0, t - lag - j * 0.00032), 0.012, 0.0004)
        wires = clap * burst
        wire = clap + 0.17 * hiss(t, 6800, 12700, r)
        wires += (
            wire
            * env(t, 0.022, 0.048 if roll else 0.092, 0.046 if roll else 0.069)
            * (0.39 if roll else 0.46)
        )
        skin = hiss(t, 704, 2570, r) * decay(t, 0.028, 0.00013) * 0.14
        z[:, j] += wirelev * np.tanh((wires + skin + tip) * 1.41)
    z = high(z, 93, 3)
    z += band(z, 3880, 5550, 2) * 0.079
    z = (
        low(1.45 * np.tanh(z * 0.76), 12800, 3)
        * env(t, 0.00011, t[-1] - 0.094, 0.081)[:, None]
    )
    if roll:
        z = pan(z, -0.17 if p == 37 else 0.2)
    return normalize(z, ([-14.0, -9.45, -5.9] if roll else [-13.0, -6.65, -2.73])[i])


def gate(v, rng):
    t = times(0.54)
    w = np.exp
    phase = rng.uniform(0, 2 * np.pi)
    freq = (168 + v * 5) + 51 * np.exp(-t / 0.057) + 202 * w(-t / 0.0059)
    tone = wave(freq, 0.15) * decay(t, 0.060, 0.0007) * 0.84 + 0.35 * wave(
        329 + 210 * w(-t / 0.0055)
    ) * decay(t, 0.047)
    slap = 0.9 * noise(t, 680, 9440, rng) * decay(t, 0.083, 0.00042)
    crack = noise(t, 980, 14800, rng) * decay(t, 0.026, 0.00023)
    head = low(sat(slap + crack + tone, 2), 11500)
    cascade = 0.0
    for lag in [0.008, 0.014, 0.022, 0.034]:
        TICKS_PER_STEP = t - lag
        idx = TICKS_PER_STEP >= 0
        cascade += (
            noise(t, 1220, 7970, rng)
            * idx
            * decay(np.maximum(0, TICKS_PER_STEP), 0.024, 0.00045)
        )
    y = stereo(high(head + 0.55 * cascade, 114))
    for i in range(2):
        z = (
            noise(t, 290, 5510, rng)
            + 0.50 * noise(t, 710, 2200, rng)
            + 0.4 * noise(t, 1940, 11870, rng)
        )
        # Exponential build with a closing noise gate, followed by a short dark leak.
        z = z / np.std(z)
        dur = 0.17 + v * 0.036
        e = (0.252 + 0.28 * np.exp(-t / 0.14)) * (
            1 + 0.13 * np.sin(2 * np.pi * 5 * t + phase)
        )
        e *= env(t, 0.040, dur, 0.048) + 0.086 * env(t, 0.038, 0.316, 0.18)
        y[:, i] += 0.47 * z * e
    return high(sat(y, 1.26), 126, 2) * env(t, 0.00036, 0.465, 0.065)[:, None]


def livehat(v, rng):
    t = times(0.35 if v else 0.16)
    p = 0
    for f in [4312, 2670, 3280, 4993, 6370, 7510]:
        p += np.sin(
            2 * np.pi * f * t
            + rng.random() * 6
            + 0.86 * np.sin(2 * np.pi * 0.202 * f * t)
        )
    p = noise(t, 5520, 17200, rng) * 2.3 + high(p, 6150) * 0.27
    y = (
        high(p, 4720)
        * decay(t, 0.069 if v else 0.018, 0.00057)
        * env(t, 0.0006, t[-1] - 0.06, 0.054)
    )
    return pan(y, -0.19 if v else 0.17)


def chain(v, rng):
    t = times(0.67)
    zz = zeros(len(t))
    for j in range(4):
        delay = [0, 0.037, 0.094, 0.15][j] if v else [0, 0.0085, 0.013, 0.034][j]
        u = np.maximum(t - delay, 0)
        z = noise(t, 610, 13200, rng) * decay(u, 0.011) * 2.8
        for ix, fr in enumerate(
            [780, 1153, 2451, 3159, 3923, 5790, 5877, 7436, 8906, 11411]
        ):
            a = 0.08 if ix > 2 else 0.19
            z += (
                sin(u, fr * (1.0 + j * 0.004))
                * decay(u, 0.023 + rng.uniform(0.011, 0.124), 0.00038)
                * a
            )
        zz += pan(z, 0.78 * (1 - 2 * (j % 2))) * (0.8**j)
    return band(zz, 634, 13600) * env(t, 0.00018, 0.42, 0.209)[:, None]


def crash(v, rng):
    t = times(2.87 if v else 1.67)
    y = zeros(len(t))
    for side in [-1, 1]:
        x = np.zeros(len(t))
        for i in range(56):
            k = rng.uniform(490, 11900)
            f = k * (1 + 0.046 * np.exp(-t / 0.04))
            x += (
                wave(f, 2 * np.pi * rng.random())
                * decay(t, rng.uniform(0.06, 0.77) * (0.78 if not v else 1), 0.0007)
                * (0.081 if k > 3473 else 0.063)
            )
        y += pan(
            x * 0.53
            + noise(t, 2901, 15400, rng) * decay(t, 0.56 if v else 0.28, 0.0018) * 2.64
            + noise(t, 813, 5328, rng) * decay(t, 0.47, 0.018) * 1.4,
            0.78 * side,
        )
    return high(sat(y, 1.6), 950) * env(t, 0.0011, t[-1] * 0.67, t[-1] * 0.31)[:, None]


def rotor(v, rng):
    t = times(1.03)
    y = 0
    for j in range(2):
        base = 88 * 2 ** ((v * 5 + j * 0.13) / 12)
        freq = base * (1 + (1.7 * np.exp(-t / 0.033)) + 0.18 * np.exp(-t / 0.302))
        z = (
            wave(freq) * decay(t, 0.195, 0.0008)
            + 0.43 * wave(1.64 * freq) * decay(t, 0.11)
            + 0.6 * noise(t, 970, 8850, rng) * decay(t, 0.03)
        )
        y += pan(sat(z, 1.7), (-1) ** v * 0.49 + (-1) ** j * 0.32)
    return high(y, 52, 2) * env(t, 0.0003, 0.76, 0.23)[:, None]


def shock(v, rng):
    t = times(3.7)
    y = 0
    for side in (-1, 1):
        z = 0
        for j, f in enumerate(
            [41.205, 82.41, 164.81, 246.94, 329.63, 498, 743, 911, 1014, 2032]
        ):
            ph = wave(
                f * (1 + 0.21 * np.exp(-t / 0.049) + 0.009 * side * np.sin(7 * t)),
                rng.random() * 6,
            )
            z += (
                ph
                * decay(t, 1.32 - j * 0.102, 0.006 + 0.00082 * j)
                * (0.96 - j * 0.080)
            )
        z += 2.52 * noise(t, 336, 10574, rng) * decay(t, 0.45, 0.001)
        z += noise(t, 217, 4105, rng) * decay(t, 1.16, 0.013)
        y += pan(z, 0.92 * side)
    return high(sat(y, 0.81), 75) * env(t, 0.001, 2.55, 1.11)[:, None]


# The first drum kit used one noise stream. Save the starting position of each take
# in recipes.json so any kit piece can be rendered on its own, in any order.
def kit(func, layer, stream, level, peak):
    rng = np.random.Generator(np.random.PCG64(63089))
    state = rng.bit_generator.state
    state["state"]["state"] = stream
    rng.bit_generator.state = state
    return fit(func(layer, rng), level, peak)


def gated_room(p, i, stream):
    return kit(gate, i, stream, [-32, -26.5, -25][i], [-15, -11, -9][i])


def foil_hats(p, i, stream):
    return kit(livehat, i, stream, -39.4, -18)


def curb_chain(p, i, stream):
    return kit(chain, i, stream, -39, -17.8)


def titanium(p, i, stream):
    return kit(crash, i, stream, -33, -15)


def hex_toms(p, i, stream):
    return kit(rotor, i, stream, -26, -12)


def ruin(p, i, stream):
    return kit(shock, i, stream, -27.5, -12)
