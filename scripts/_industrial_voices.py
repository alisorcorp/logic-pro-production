"""Lead, sustains, drones and kick-synced pulses for the industrial Sampler bank."""

from functools import lru_cache
from io import BytesIO

import numpy as np
import soundfile as sf
from _industrial_dsp import (
    BEAT,
    RATE,
    STEP_FRAMES,
    TAU,
    band,
    drift,
    env,
    fade,
    falloff,
    gain,
    generator,
    high,
    hiss,
    hz,
    low,
    moving_band,
    normalize,
    pan,
    put,
    rect,
    rms,
    room,
    saw,
    step_index,
    stereo,
    times,
    zeros,
)


def orchestra(t, f, r, m=7, bright=0):
    y = 0
    for i in range(m):
        det = (i - (m - 1) / 2) * (0.0134 / m) + r.uniform(-0.001, 0.001)
        u = f * ((1 + det) * t + drift(t, r)) + r.random() * 7
        side = ((-1) ** i * r.uniform(0.27, 0.98)) if i else 0
        z = saw(u) + 0.24 * rect(
            u + 0.32, 0.47 + 0.143 * np.sin(2 * np.pi * t * r.uniform(0.13, 0.57) + i)
        )
        z += 0.19 * saw(u * 2 + 0.27) + np.sin(TAU * u + 0.8) * 0.11
        if bright:
            z += 0.193 * saw(u * 4 + 0.33) + 0.32 * np.sin(4 * TAU * u + 0.3)
        y += pan(z * (0.902 + 0.098 * np.sin(TAU * t * 0.83 + i)), side)
    return y / np.sqrt(m)


def speaker(x, k=1.0):
    y = high(x, 73, 2)
    y += 0.25 * band(y, 817, 2400, 2)
    y -= 0.23 * band(y, 435, 680, 2)
    return np.tanh(y * k) / k


def strings(p, i):
    # Velocities choose the sustain of the bowed saw section.
    beats = [1, 2, 3, 4, 6, 8][i]
    dur = beats * BEAT
    t = times(dur + 0.94)
    rng = generator(461, p)
    x = orchestra(t, hz(p), rng, 9, False)
    for j in range(2):
        x[:, j] += 0.066 * hiss(t, 1130, 6730, rng)
    body = band(x, 140, 2540, 2)
    x = (
        low(speaker(x, 1.09), 9750) * (0.28 + 0.53 * fade(t, 0.38))[:, None]
        + body * 0.44
    )
    x += band(x, 1790, 5250) * 0.28
    fall = 1 - 0.17 * fade(t - dur * 0.75, dur * 0.37)
    a = env(t, 0.14 if beats < 3 else 0.205, dur - 0.051, 0.952)
    a *= fall * (0.91 + 0.114 * np.sin(TAU * t / dur * 0.63))
    return normalize(x * a[:, None], -13.65)


def siren(p, i):
    # Keep the center pitch steady while the outer voices drift.
    dur = [1, 2, 3, 4, 6, 8][i] * BEAT
    t = times(dur + 0.69)
    f = hz(p)
    r = generator(552, p)
    x = orchestra(t, f, r, 8, True)
    for j, side in enumerate([-1, 1]):
        u = f * (t * (1 + 0.00194 * side) + drift(t, r) * 0.38)
        x[:, j] += 0.86 * saw(u + 0.38) + 0.37 * saw(2 * u + 0.14)
        x[:, j] += 0.52 * np.sin(u * TAU + 0.19) + 0.154 * np.sin(3 * u * TAU + 0.26)
    # bright band through a second soft stage, plus modulated Haas reflections
    y = speaker(x, 1.18)
    y = band(y, 215, 8450)
    y += 0.64 * band(y, 1900, 4200) + 0.22 * band(y, 355, 680)
    y += 0.18 * band(np.tanh(y * 2.9), 2300, 10200)
    for j, side in enumerate([-1, 1]):
        y[:, j] += 0.28 * np.interp(
            t - 0.015 - side * 0.0031 - 0.0006 * np.sin(TAU * t * 0.4),
            t,
            y[:, 1 - j],
            left=0,
        )
    a = (
        env(t, 0.048, dur - 0.053, 0.724)
        * (0.87 + 0.13 * fade(t, 0.41))
        * (1 - 0.22 * fade(t - dur * 0.54, dur * 0.59))
    )
    return normalize(y * a[:, None], -11.5)


def brass(p, i):
    dur = [0.82, 1.85, 3.90, 7.88, 15.85][i] * BEAT
    t = times(dur + 0.64)
    r = generator(319, p)
    f = hz(p)
    x = orchestra(t, f, r, 5) + 0.71 * orchestra(t, f * 2, r, 6, True)
    x = high(x, 76, 3)
    y = np.tanh(x * 1.51)
    lo = low(y, 650)
    hi = band(y, 445, 4840)
    bite = band(y, 2100, 8350)
    a = env(t, [0.004, 0.026, 0.046, 0.116, 0.276][i], dur - 0.06, 0.659)
    mod = (
        0.52
        + 0.56 * falloff(t / [0.12, 0.24, 0.48, 1.5, 2.3][i])
        + 0.11 * np.cos(TAU * 0.44 * t)
    )
    if i >= 3:
        mod *= 0.46 + 0.54 * fade(t, dur * 0.53)
    out = lo * 0.86 + hi * mod[:, None] + bite * (mod**2)[:, None] * 0.646
    out = out + 0.33 * band(np.tanh(out * 2), 440, 3520, 2)
    return normalize(out * a[:, None], -10.67 if i >= 2 else -9.9)


def cloud(p, i):
    # Long, slow formant change across two octaves. A mechanical sound at a distance.
    dur = [8, 16, 32][i] * BEAT
    t = times(dur + 0.73)
    r = generator(19, p, i)
    f = hz(p)
    u = t / dur
    y = 0
    for j in (-1, 1):
        x = 0
        for k, octv in enumerate([1, 1, 2, 2, 3, 4, 4, 6]):
            a = f * octv * (
                t * (1 + r.uniform(-0.009, 0.009)) + drift(t, r) * 2.5
            ) + r.uniform(0, 8)
            z = saw(a) + 0.42 * rect(a - 0.23, 0.46 + 0.128 * np.sin(3.3 * t + k))
            x += z * (0.6 + 0.4 * np.cos((1 + u) * np.pi * (2.5 + k * 0.29) + k))
        x = high(np.tanh(x * 0.76), 53)
        x += 0.076 * hiss(t, 252, 5500, r)
        ph = TAU * u + j * 0.127
        m = 0.5 - 0.45 * np.cos(ph * 1.12 + 0.17)
        op = (
            moving_band(x, 270 + 530 * m, 0.156)
            + moving_band(x, 1489 - 602 * m, 0.142) * 0.84
        )
        op += moving_band(x, 1580 + 1093 * m, 0.127) * 0.51
        lead = low(x, 596) * 0.27 + op * 1.48 + 0.46 * band(x, 900, 3700)
        thick = low(x, 630) * 0.49 + 0.17 * band(x, 1280, 3900)
        part = np.tanh(1.19 * (lead * m + thick * (1.13 - m))) + 0.041 * hiss(
            t, 190, 3370, r
        )
        y += pan(part, 0.995 * j)
    env1 = (0.45 + 0.55 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.72) * env(
        t, 0.28, dur * 0.83, dur * 0.17 + 0.71
    )
    return normalize(high(y, 79) * env1[:, None], [-13, -11, -9][i])


def podium(p, i):
    # slow machinery underneath the opening
    dur = [2, 4, 8, 1][i] * BEAT * 4
    t = times(dur + 0.57)
    u = t / dur
    f = hz(p)
    r = generator(1, p, i)
    a = env(t, 0.081, dur * 0.79, dur * 0.21 + 0.551)
    v = 0
    for j in (-1, 1):
        m = f * (t * (1 + 0.003 * j) + 0.71 * drift(t, r))
        x = (
            0.81 * saw(m + 0.49)
            + 0.74 * rect(2 * m + 0.12, 0.41)
            + 0.77 * np.sin(3 * m * TAU + 0.26)
            + 0.66 * saw(m * 4.011 + 0.34)
        )
        y = np.tanh(x * 1.8)
        y += 0.41 * band(y, 117, 322, 2)
        y = low(y, 627, 3) + band(y, 475, 1650) * (
            0.38 + 0.21 * np.cos(13 * u + j * 0.872)
        )
        y *= 0.68 + 0.21 * np.sin(t * 1.90 + j * 0.82) + 0.085 * np.sin(TAU * t / BEAT)
        v += pan(y, j * 0.92)
    v = high(v, 56)
    v += stereo(0.23 * np.sin(TAU * f * t) + 0.32 * np.sin(2 * TAU * f * t + 0.72))
    return normalize(v * a[:, None], [-13, -10, -9.3, -12.9][i])


# (held quarters, starting offset from the kick)
DURATIONS = [(0.5, 0), (0.5, 0.5), (1, 0), (1.5, 0), (1.5, 0.5), (2, 0), (3, 0), (4, 0)]


@lru_cache(maxsize=1)
def oscillators(p):
    t = times(4 * BEAT + 0.47)
    f = hz(p)
    r = generator(5563, p)
    # Choir of drifting ramp oscillators plus a stable centre. Give the outer pairs a wider detune.
    y = zeros(len(t))
    z = zeros(len(t))
    octs = zeros(len(t))
    vib = (
        np.cumsum(0.0041 * np.sin(TAU * 5.51 * t - 0.56) * fade(t - 0.18, 0.63)) / RATE
    )
    for j, c in enumerate(
        [0, 2.5, -2.5, -5.3, 5.3, 8.1, -8.1, -12.6, 12.6, -19.1, 19.1]
    ):
        side = [0, 0.30, -0.30, 0.56, -0.56, 0.7, -0.7, 0.91, -0.91, -0.97, 0.97][j]
        power = [1.8, 1.0, 1.0, 0.9, 0.9, 0.87, 0.87, 0.76, 0.76, 0.64, 0.64][j]
        d = drift(t, r) * (0.47 if j else 0.19)
        u = f * (t * 2 ** (c / 1200) + d + vib) + r.random()
        # Phase motion between the ramps changes the upper partials without moving the pitch centre.
        ph = 0.098 * np.sin(TAU * t * (0.36 + 0.16 * j) + r.random() * TAU)
        m = saw(u) + 0.31 * saw(u - 0.47 + ph) + 0.18 * np.sin(2 * TAU * u + 0.56)
        y += pan(m, side) * power * 0.31
        octs += (
            pan(saw(u * 2 + 0.33 + ph) + 0.19 * saw(u * 4 + 0.11), -side) * power * 0.32
        )
        if j < 7:
            z += (
                pan(saw(u * 0.5 + 0.31) + 0.22 * saw(u + 0.73), side * 0.74)
                * power
                * 0.33
            )
    # Anchor the first three harmonics behind the detuned voices.
    u = f * (t + vib + drift(t, r) * 0.18)
    spine = (
        0.57 * np.sin(TAU * u + 0.07)
        + 0.26 * np.sin(2 * TAU * u + 0.63)
        + 0.18 * np.sin(3 * TAU * u + 0.36)
    )
    q = stereo(
        saw(u + 0.17) + 0.23 * saw(u * 2 + 0.06) + 0.13 * np.sin(TAU * u + 0.122)
    )
    x = 0.98 * y + 0.68 * octs + 0.42 * z + 0.72 * stereo(spine) + 0.21 * q
    x = 0.83 * x + 0.17 * stereo(x.mean(axis=1))
    x += 0.34 * band(x, 300, 605, 2)
    x = high(x, 208, 2)
    x += 0.33 * band(x, 1100, 2880, 2)
    x = np.tanh(1.33 * x)
    x += 0.55 * band(x, 1100, 3080, 2) + 0.18 * band(x, 3350, 6770, 2)
    # Subtle vintage chorus and saturation.
    g = x.copy()
    for j in range(2):
        x[:, j] += 0.28 * np.interp(
            t - 0.012 - 0.0058 * j - 0.00123 * np.cos(2 * np.pi * 0.44 * t + j * 0.7),
            t,
            g[:, 1 - j],
            left=0,
        )
    x = high(x, 225, 2)
    x = np.tanh(0.86 * x) + 0.11 * band(np.tanh(x * 3.28), 1470, 6110)
    x = low(x, 9520, 3)
    return x


def halation(p, i):
    d, phase = DURATIONS[i]
    dur = BEAT * d
    release = 0.238 if d >= 1 else 0.149
    x = oscillators(p)[: round((dur + release) * RATE)].copy()
    t = np.arange(len(x)) / RATE
    a = env(t, 0.023 if d <= 1 else 0.037, dur - 0.036, release)
    # Quarter-note breathing and a light offbeat push. Pulse tails across equivalent note cuts.
    beatph = (t / BEAT + phase + 0.027) % 1
    recess = (1 - fade(beatph - 0.071, 0.377)) * fade(beatph, 0.027)
    accent16 = 1 - fade((beatph + 0.002) % 0.25, 0.171)
    a *= (1 - 0.60 * recess) * (0.99 - 0.19 * accent16)
    a *= 0.88 + 0.12 * fade(t, 0.32)
    lowbody = low(x, 1790, 2)
    brill = x - lowbody
    openness = (
        0.50
        + 0.38 * fade(t, 0.067)
        + 0.36 * np.exp(-(((beatph - 0.32) / 0.15) ** 2))
        + 0.21 * np.sin(TAU * beatph * 4 - 0.78)
    )
    x = lowbody + brill * openness[:, None]
    level = rms(x[round(RATE * 0.07) : round(RATE * min(0.9, dur))])
    x *= gain(-13.6) / level
    x *= a[:, None]
    # A breath of stereo slap and receding diffuse reflections, entirely inside this one playable part.
    y = zeros(len(x) + round(1.47 * RATE))
    put(y, x, 0)
    wet = band(y, 520, 5720, 2)
    early = room(wet, 1.72, 0.029, 422, 6090) * 0.228
    for offset, level, side in [(3, 0.192, -0.67), (6, 0.109, 0.72), (9, 0.057, -0.5)]:
        put(early, pan(wet[:, ::-1], side), step_index(offset), level)
    y += early
    y[-3500:] *= np.linspace(1, 0, 3500)[:, None]
    if abs(y).max() > 0.94:
        y = normalize(y, -0.58)
    return y


@lru_cache(maxsize=1)
def sustained(func, p, i):
    # A steady and a pulsing layer share the same drifting oscillators.
    return stereo(func(p, i))


def pad(func, p, i, depth, quantized=False):
    y = sustained(func, p, i // 2)
    if i % 2 == 0:
        return y
    if quantized:
        # Some of the original pulses were made from a 24-bit steady take.
        with BytesIO() as pcm:
            sf.write(pcm, y, RATE, format="WAV", subtype="PCM_24")
            pcm.seek(0)
            y = sf.read(pcm, dtype="float32", always_2d=True)[0]
    u = (np.arange(len(y)) / STEP_FRAMES + 0.071) % 4
    a = (1 - depth * fade(u, 0.069) * (1 - fade(u - 0.419, 1.383))) ** 1.21
    return y * a[:, None]


def smoke(p, i, quantized=False):
    return pad(strings, p, i, 0.64, quantized)


def funeral(p, i, quantized=False):
    return pad(brass, p, i, 0.73, quantized)


def array(p, i, quantized=False):
    return pad(siren, p, i, 0.47, quantized)
