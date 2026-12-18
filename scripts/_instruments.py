"""Original one-shots for the bundled Sampler instruments. No source audio is read.

The builder restores the noise generator for each take so any bank can be built alone.
Time, envelope and delay values are in seconds except for the fade lengths passed to taper in frames.
"""

import numpy as np
from scipy import signal as sg

RATE = 48_000


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def swell(t, duration):
    return -0.5 * np.cos(np.pi * np.clip(t / duration, 0, 1)) + 0.5


def rms(x):
    return np.sqrt(np.mean(x * x))


def stereo(x):
    return np.column_stack((x, x)) if x.ndim == 1 else x


def lowpass(x, cutoff, order=6):
    coefficients = sg.butter(order, cutoff, fs=RATE, btype="low", output="sos")
    return sg.sosfiltfilt(coefficients, x, axis=0)


def fade(n):
    return 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, int(n)))


def taper(x, a=64, b=1200):
    y = x.copy()
    if a:
        y[:a] *= fade(a).reshape((a,) + (1,) * (x.ndim - 1))
    if b:
        y[-b:] *= fade(b)[::-1].reshape((b,) + (1,) * (x.ndim - 1))
    return y


def times(d):
    return np.arange(round(RATE * d)) / RATE


def normalize(x):
    return x / (rms(x) + 1e-12)


def noise(rng, t, low, high, order=3):
    x = rng.standard_normal(len(t))
    return normalize(
        sg.sosfilt(
            sg.butter(order, [low, high], fs=RATE, btype="band", output="sos"), x
        )
    )


def sine(t, f, ph=0):
    return np.sin(np.pi * 2 * t * f + ph)


def wave(f, p=0):
    return np.sin(np.cumsum(f) * 2 * np.pi / RATE + p)


def decay(t, r, a=0.001):
    return np.exp(-t / r) * (1 - np.exp(-t / a))


def pan(x, p):
    return stereo(x) * np.sqrt([1 - p, 1 + p])


def impulse(rng, d=0.85, pre=0.024, lo=165, hi=8100):
    t = times(d)
    z = t - pre
    x = np.column_stack([noise(rng, t, lo, hi) for _ in (1, 2)])
    x *= np.where(z >= 0, decay(np.maximum(z, 0), d / 6.5, 0.013), 0)[:, None]
    x /= np.sqrt((x**2).sum(0) + 1e-5)
    for i in range(12):
        x[int((pre + rng.uniform(0, 0.082)) * RATE), i % 2] += (
            1 - i / 15
        ) * rng.uniform(-0.32, 0.32)
    return x


def room(rng, x, a=0.25, d=1.55, pre=0.025, lo=155, hi=8500):
    x = stereo(x)
    rv = sg.oaconvolve(x, impulse(rng, d, pre, lo, hi), axes=0)
    return np.pad(x, ((0, len(rv) - len(x)), (0, 0))) + a * rv


def shell(rng, note, deep, level):
    """Hollow stick or deeper snare shell, with close stereo reflections."""
    t = times(0.62)
    rnd = rng.uniform
    # Two modes of the air column plus a collection of short, lossy wooden-body modes.
    if deep:
        modes = [
            (191, 0.39, 0.066),
            (338, 0.63, 0.036),
            (380, 0.33, 0.044),
            (476, 0.55, 0.029),
            (616, 0.52, 0.029),
            (875, 0.30, 0.026),
            (958, 0.34, 0.026),
            (1205, 0.23, 0.026),
            (1485, 0.19, 0.019),
            (1903, 0.17, 0.013),
        ]
    else:
        modes = [
            (274, 0.34, 0.035),
            (396, 0.31, 0.029),
            (534, 0.25, 0.021),
            (659, 0.40, 0.018),
            (787, 0.78, 0.021),
            (946, 0.44, 0.020),
            (1081, 0.37, 0.024),
            (1265, 0.44, 0.018),
            (1611, 0.39, 0.017),
            (1933, 0.29, 0.015),
            (2481, 0.22, 0.012),
            (3188, 0.14, 0.009),
        ]
    z = np.zeros_like(t)
    for f, a, r in modes:
        u = np.maximum(0, t - rnd(0.0008, 0.0035))
        fr = (
            f
            * (1 + (0.18 if f < 540 else 0.087) * np.exp(-u / 0.005))
            * rnd(0.994, 1.006)
        )
        z += (
            a
            * wave(fr, rnd(-2.7, 2.7))
            * decay(u, r * rnd(0.94, 1.05), 0.0026 if f < 550 else 0.00146)
        )
    z += (
        noise(rng, t, 485, 3060) * decay(t, 0.012, 0.00055) * 0.54
        + noise(rng, t, 1300, 6320) * decay(t, 0.007, 0.00047) * 0.35
    )
    z += noise(rng, t, 2750, 12300) * decay(t, 0.012, 0.0018) * 0.22
    # A second, very close stick sound and the short sound of the shell under tension
    for off in [0.0023, 0.009, 0.014, 0.021] if deep else [0.001, 0.0065, 0.015]:
        u = np.maximum(0, t - (off + rnd(-0.0006, 0.0007)))
        z += (
            noise(rng, t, 445, 2350, 2)
            * decay(u, 0.027 if deep else 0.014, 0.0025)
            * (0.32 if deep else 0.26)
        )
        z += (
            noise(rng, t, 1730, 9250, 2)
            * decay(u, 0.026 if deep else 0.019, 0.0025)
            * (0.26 if deep else 0.16)
        )
    z += noise(rng, t, 250, 820) * decay(t, 0.05, 0.003) * 0.18
    if deep:
        z += noise(rng, t, 734, 7600, 2) * decay(t, 0.051, 0.009) * 0.34
    z = np.tanh(z * 0.68) * (0.72 + 0.28 * swell(t, 0.008))
    x = stereo(z)
    for d, g, c in [
        (0.012, 0.25, 0),
        (0.013, 0.21, 1),
        (0.020, 0.29, 1),
        (0.0205, 0.25, 0),
        (0.039, 0.07, 0),
        (0.043, 0.073, 1),
        (0.072, 0.086, 1),
        (0.084, 0.072, 0),
    ]:
        i = int(RATE * d)
        x[i:, c] += z[:-i] * g
    x = lowpass(x, 10400, 2)
    x = room(rng, x, 0.165 if deep else 0.125, 1.17, 0.021, 294, 3870)
    return taper(x, 20, 8000) / rms(x[: round(RATE * 0.15)]) * 10 ** (level / 20)


def wire(rng, p, kind, level, position):
    """Two slightly detuned courses. The long pluck has a softer attack."""
    d = 1.34 if kind == 2 else 0.72
    f = hz(p)
    t = times(d)
    y = 0
    for i in range(2):
        z = 0
        pos = rng.uniform(0.132, 0.197)
        for j in range(1, min(56, int(13900 / f))):
            fr = f * j * (1 + 0.0000063 * j * j + (0.0014 if i else -0.0011))
            if kind == 0:
                mag = {
                    1: 0.31,
                    2: 1.03,
                    3: 0.26,
                    4: 0.61,
                    5: 0.22,
                    6: 0.8,
                    7: 0.72,
                    8: 0.52,
                    9: 0.18,
                    10: 0.09,
                    11: 0.23,
                    12: 0.17,
                }.get(j, 0.77 * (j / 10) ** -1.7)
            elif kind == 1:
                mag = {
                    1: 0.36,
                    2: 1.0,
                    3: 0.41,
                    4: 0.74,
                    5: 0.13,
                    6: 0.44,
                    7: 0.39,
                    8: 0.19,
                }.get(j, 0.45 * (j / 6) ** -1.7)
            else:
                mag = 0.74 * abs(np.sin(pos * np.pi * j)) / (j**0.65)
            mag *= 0.8 + rng.random() * 0.38
            ph0 = rng.uniform(-1.2, 1.2) + pos * j
            q = fr * (
                1
                + (0.016 + rng.uniform(-0.005, 0.008)) * np.exp(-t / 0.012)
                - 0.0023 * swell(t, 0.06)
            )
            r = (0.198 if kind == 0 else 0.176 if kind == 1 else 0.357) / (
                1 + 0.047 * j
            )
            z += mag * wave(q, ph0) * decay(t, r, 0.00089)
        z += 0.62 * noise(rng, t, 1005, 7911) * decay(t, 0.023) + 0.3 * noise(
            rng, t, 2250, 13800
        ) * decay(t, 0.012)
        z += 0.21 * noise(rng, t, 510, 1235) * decay(t, 0.022)
        y += pan(z, (-1) ** i * 0.41)
    # A soft bridge and wooden cavity under the two wire courses
    for fq, r, w in [
        (166, 0.119, 0.48),
        (237, 0.126, 0.34),
        (295, 0.091, 0.22),
        (405, 0.06, 0.28),
        (332, 0.16, 0.165),
    ]:
        y += pan(sine(t, fq, 2) * decay(t, r, 0.004), 0.14) * w
    y = taper(y, 51, 3900)
    y = y / (rms(y[:4800]) + 1e-8)
    y *= 10 ** (level / 20)
    y = room(
        rng, pan(y, position), 0.231 if kind == 2 else 0.19, 1.6, 0.022, 280, 6900
    ).astype("float32")
    if kind == 1:
        # A little extra pick definition on the middle course.
        y *= 1.56
        y += (y - lowpass(y, 2300)).astype("float32") * 0.32
    return y


def rise(rng, note):
    """A single crescendo with its own decay. The envelope crests at 1.98 seconds."""
    t = times(4.04)
    tt = t + 66.49  # Envelope knots use the original automation time base.
    # Hand-driven tremolo sweeps across the bridge and blooms into the room.
    w = np.interp(
        tt,
        [
            66.49,
            66.80,
            67.06,
            67.54,
            67.85,
            68.13,
            68.34,
            68.47,
            68.7,
            68.84,
            69.03,
            69.36,
            69.9,
        ],
        [0, 0.029, 0.079, 0.145, 0.314, 0.65, 0.94, 1, 0.794, 0.415, 0.22, 0.057, 0],
    )
    trem = wave(
        np.interp(t, [0, 0.5, 1.24, 1.9, 2.3, 3], [9, 10.4, 12.2, 13.7, 14.1, 13.5]),
        0.7,
    )
    trem2 = wave(10.45 + 1.61 * t, 1)
    trill = 0.57 + 0.33 * trem + 0.1 * trem2
    body = 0
    for j, (f, g) in enumerate(
        [
            (98, 0.52),
            (145, 0.17),
            (166, 0.74),
            (199, 0.85),
            (237, 0.61),
            (174, 0.62),
            (215, 0.32),
            (294, 0.26),
            (394, 0.21),
            (441, 0.23),
        ]
    ):
        h = f * (
            1
            + 0.011 * sine(t, rng.uniform(2.32, 5.51), j)
            + 0.014 * sine(t, 0.61, j * 1.6)
        )
        y = wave(h, rng.uniform(0, 6.28))
        y *= np.interp(
            tt,
            [66.49, 66.68, 66.95, 67.49, 68.15, 68.48, 68.79, 69.13],
            [0.01, 0.55, 0.85, 0.73, 1, 0.91, 0.32, 0]
            if j not in (0, 3, 2)
            else [0.16, 1, 0.94, 0.87, 0.82, 0.73, 0.31, 0],
        )
        body += pan(g * y, 0.24 * np.sin(j * 3.1))
    body *= swell(t, 0.14)[:, None]
    body *= np.interp(
        tt,
        [66.49, 66.8, 67.01, 67.29, 67.78, 68, 68.32, 68.5, 68.82, 69.17],
        [0.038, 0.053, 0.044, 0.031, 0.039, 0.062, 0.09, 0.10, 0.058, 0.02],
    )[:, None]
    h = 0
    for j, (f, g) in enumerate(
        [
            (291, 0.26),
            (439, 0.38),
            (587, 0.22),
            (612, 0.85),
            (752, 0.29),
            (895, 0.72),
            (1027, 0.68),
            (1131, 0.42),
            (1275, 0.56),
            (1308, 0.32),
            (1469, 0.17),
            (1763, 0.46),
            (2057, 0.71),
            (2351, 0.48),
            (3060, 0.19),
            (3787, 0.14),
            (4988, 0.09),
        ]
    ):
        fr = f * (1 + 0.0025 * np.sin(t * 14 + j) + 0.0043 * np.sin(t * 5.6 + j))
        fr *= 1 - 0.011 * (1 - swell(t - 0.64, 1.32))
        y = wave(fr, rng.uniform(0, 6.28))
        z = wave(fr * (1.005 + rng.uniform(-0.002, 0.002)), j)
        u = (0.79 * y + 0.48 * z) * (0.77 + 0.24 * sine(t, rng.uniform(1, 2.46), j))
        if j > 1:
            u *= 0.63 + 0.64 * trill
        h += pan(u * g, (-1) ** j * 0.37)
    h += pan(noise(rng, t, 140, 445) * 0.65 + noise(rng, t, 463, 1050) * 0.28, 0.07)
    h += pan(
        noise(rng, t, 1450, 6100) * (0.17 + 0.61 * trill)
        + noise(rng, t, 6130, 11050) * 0.16,
        -0.17,
    )
    # A rising bow scrape through tuned resonators, soft enough to sit under the picks
    for j in range(5):
        f = (331 + 113 * j) * 2 ** ((0.76 + 0.03 * j) * swell(t - 0.48, 1.63))
        h += (
            pan(wave(f * (1 + 0.008 * sine(t, 4.36, j))) * trill, 0.31 * np.cos(j))
            * 0.41
        )
    h = normalize(h) * (0.060 * w)[:, None]
    x = body * 0.77 + h
    x = room(rng, x, 0.238, 2.11, 0.033, 139, 6430)
    return x


def diction(rng, note, key):
    """A breath and a short formant cluster to layer over a vowel."""
    t = times(0.84)
    z = 0
    for j in range(6):
        f0 = hz(note) * (
            1
            + 0.006 * sine(t, 5.17, j)
            + rng.uniform(-0.013, 0.013)
            - 0.042 * np.exp(-t / 0.028)
        )
        a = 0
        ff = {
            "s": (430, 1800),
            "v": (465, 835),
            "h": (633, 1400),
            "l": (438, 2100),
            "d": (760, 1270),
        }[key]
        for k in range(1, 14):
            fr = hz(note) * k
            a += wave(k * f0, j) * (
                0.48 * np.exp(-0.5 * ((fr - ff[0]) / 147) ** 2)
                + 0.29 * np.exp(-0.5 * ((fr - ff[1]) / 235) ** 2)
                + 0.08 * np.exp(-0.5 * ((fr - 2980) / 340) ** 2)
                + 0.07 / k
            )
        z += pan(a, (j - 2.5) * 0.32)
    breath = noise(rng, t, 4210, 10500) * (0.53 if key == "s" else 0.14) + noise(
        rng, t, 700, 3890
    ) * (0.46 if key in "dh" else 0.18)
    zz = normalize(z) * decay(np.maximum(0, t - 0.067), 0.145, 0.054)[:, None] + pan(
        breath * decay(t, 0.059, 0.012), 0.22
    )
    x = room(rng, zz, 0.51, 2.1, 0.041)

    return x * 0.072


def bow(rng, note, strength):
    """Five short bow transients with independent pitch and noise."""
    f = hz(note)
    t = times(0.355)
    y = 0
    for i in range(5):
        f1 = (
            f
            * 2 ** (rng.uniform(-0.129, 0.129) / 12)
            * (1 + rng.uniform(-0.031, 0.048) * np.exp(-t / 0.014))
        )
        level = rng.uniform(0.8, 1.05)
        x = 0
        for h in range(1, min(int(7400 / f), 24)):
            fr = h * f
            a = (
                1
                + 0.42 * np.exp(-0.5 * ((fr - 436) / 100) ** 2)
                + 1.2 * np.exp(-0.5 * ((fr - 2380) / 540) ** 2)
            ) / h**1.07
            x += a * wave(f1 * h, rng.random() * 6.28)
        x = (
            normalize(x)
            + noise(rng, t, 410, 3260) * np.exp(-t / 0.015) * 0.56
            + noise(rng, t, 3100, 8550) * np.exp(-t / 0.025) * 0.13
        )
        y += pan(
            x * level * decay(np.maximum(0, t - rng.uniform(0, 0.005)), 0.049, 0.004),
            (i - 2) * 0.31,
        )
    z = normalize(y) * strength * 0.00346 * (1 if note < 62 else 0.86)

    return room(rng, taper(z, 80, 2200), 0.25, 1.1, 0.016)


# Drums and metal


def unit(x):
    return x / (np.max(abs(x)) + 1e-12)


def trim(x, db):
    """Preserve the original bank's float32 gain stages."""
    return x.astype("float32") * 10 ** (db / 20)


def kick(rng, note, short):
    t = times(0.55)
    z = wave(
        33
        + 11 * np.exp(-t / 0.15)
        + 93 * np.exp(-t / 0.022)
        + 171 * np.exp(-t / 0.0026),
        0.13,
    ) * decay(t, 0.143, 0.0035)
    z += (
        0.72
        * wave(71 + 63 * np.exp(-t / 0.022) + 157 * np.exp(-t / 0.004), 1.4)
        * decay(t, 0.076)
    )
    z += 0.21 * wave(197 + 94 * np.exp(-t / 0.017)) * decay(t, 0.041)
    z += (
        noise(rng, t, 1950, 12600) * decay(t, 0.009, 0.0005) * 0.22
        + noise(rng, t, 170, 480) * decay(t, 0.026) * 0.11
    )
    k = taper(unit(np.tanh(z * 1.47)), 12, 3700)
    return trim(taper(k[:10100], 8, 1800) * 0.51 if short else k * 0.57, -0.35)


def frame(rng, note, frequency, amount, position):
    t = times(0.64)
    z = 0
    for j, r in enumerate([1.0, 1.31, 1.62, 1.89, 2.31]):
        z += (
            wave(frequency * r * (1 + 0.065 * np.exp(-t / 0.014)), rng.random() * 6)
            * decay(t, 0.058 - j * 0.007)
            / (1 + j * 0.43)
        )
    z += (
        noise(rng, t, 371, 4900) * decay(t, 0.017) * 0.57
        + noise(rng, t, 5400, 11111) * decay(t, 0.008) * 0.28
    )
    return trim(pan(unit(room(rng, z, 0.24, 0.86)), position) * amount, -1.1)


def shaker(rng, note, strength=None, stroke=None, rattan=None):
    if rattan is not None:
        t = times(0.154)
        z = (noise(rng, t, 7150, 16050) + 0.6 * noise(rng, t, 4000, 9250)) * decay(
            t, 0.025, 0.0031
        )
        return unit(pan(z, 0.16)) * rattan
    t = times(0.177)
    z = (
        noise(rng, t, 7900, 17500, 4)
        + noise(rng, t, 10800, 14850) * 1.14
        + 0.16 * noise(rng, t, 4500, 9450)
    )
    z *= decay(t, 0.021 + strength * 0.002, 0.0027 + 0.0016 * stroke)
    return trim(
        pan(
            unit(z) * [0, 0.074, 0.113, 0.165, 0.23][strength],
            [-0.24, 0.03, 0.19][stroke],
        ),
        0.1,
    )


def jingles(rng, note, long):
    t = times(0.65)
    z = noise(rng, t, 7050, 15550) * 0.64 + noise(rng, t, 3400, 10600) * 0.31
    for f in [5050, 5356, 6271, 6900, 7946, 8658, 9881, 10640, 12300, 12550, 15033]:
        z += sine(t, f, rng.random() * 6) * 0.17
    z *= decay(t, 0.04 + 0.032 * long, 0.0015)
    return unit(room(rng, pan(z, 0.33 - long * 0.29), 0.31, 0.7)) * (
        0.125 + long * 0.135
    )


def bronze(rng, note, amount, position):
    t = times(5.8)
    z = (
        noise(rng, t, 214, 511, 2) * decay(t, 0.49) * 0.5
        + noise(rng, t, 525, 2000) * decay(t, 0.55) * 0.66
        + noise(rng, t, 2140, 13500) * decay(t, 0.67) * 0.7
    )
    for i in range(74):
        f = rng.uniform(510, 9950)
        z += (
            sine(t, f, rng.random() * 6)
            * rng.uniform(0.01, 0.093)
            * decay(t, rng.uniform(0.35, 1.25))
        )
    z = z - lowpass(z, 270)
    x = unit(room(rng, pan(z, position), 0.75, 2.7, 0.02, 400, 10500))
    return trim(x * 0.43 * amount, 0.61)


def cymbal(rng, note, amount, rise):
    t = times(rise + 1.6)
    d = t - rise
    z = (
        noise(rng, t, 150, 460) * 1.25
        + noise(rng, t, 510, 1850) * 1.23
        + noise(rng, t, 1800, 6500) * 1.09
        + 0.44 * noise(rng, t, 6900, 14500)
    )
    z *= np.interp(
        d,
        [-1.5, -0.77, -0.31, -0.06, 0, 0.015, 0.13, 0.33],
        [0, 0.13, 0.54, 0.83, 0.87, 1, 0.15, 0],
    )
    z += noise(rng, t, 290, 4700) * np.exp(-abs(d + 0.018) / 0.214) * 0.65
    x = unit(room(rng, z, 0.56, 1.45, 0.022))
    return x * amount * 0.42


def thunder(rng, note, amount, strong):
    t = times(4.8)
    z = (
        wave(33 + 56 * np.exp(-t / 0.065) + 0.74 * sine(t, 4.1))
        * decay(t, 0.68, 0.012)
        * 0.58
        + wave(74 + 28 * np.exp(-t / 0.14)) * decay(t, 0.91, 0.024) * 0.49
    )
    z += (
        wave(56 + 47 * np.exp(-t / 0.036)) * decay(t, 0.42, 0.022) * 0.46
        + noise(rng, t, 26, 98, 3) * decay(t, 0.68, 0.068) * 0.3
    )
    z += (
        noise(rng, t, 83, 410) * decay(t, 0.43, 0.032) * 0.31
        + noise(rng, t, 350, 1550) * decay(t, 0.22, 0.017) * 0.16
    )
    x = unit(room(rng, z, 0.61, 3.1, 0.036, 36, 2500))
    return x * (0.84 if strong else 0.41) * amount


def membrane(rng, f):
    t = times(2.4)
    z = wave(f * (1 + 0.22 * np.exp(-t / 0.02))) * decay(t, 0.33, 0.002)
    for r, amp, rel in [
        (1.48, 0.84, 0.21),
        (1.99, 0.37, 0.18),
        (2.33, 0.69, 0.135),
        (3.19, 0.39, 0.09),
        (4.16, 0.36, 0.073),
    ]:
        z += (
            wave(r * f * (1 + 0.055 * np.exp(-t / 0.033)), rng.uniform(-1, 1))
            * decay(t, rel, 0.008)
            * amp
        )
    z += (
        noise(rng, t, 110, 700) * decay(t, 0.089, 0.002) * 0.73
        + noise(rng, t, 260, 3200) * decay(t, 0.027) * 0.36
    )
    return unit(room(rng, np.tanh(z * 0.75), 0.56, 2.55, 0.023, 80, 4100))


def gran_cassa(rng, note, amount):
    return membrane(rng, hz(note) * 0.78) * amount


def timpani(rng, note, strength):
    return trim(
        pan(membrane(rng, hz(note)), 0.15 if note == 45 else -0.16) * strength * 0.049,
        -1,
    )


# Low strings, sub and air


def sub(rng, note, hold, strength):
    t = times(hold + 0.36)
    z = hz(note)
    y = (
        (
            sine(t, z)
            + 0.77 * sine(t, z * 2, 0.22)
            + 0.092 * sine(t, z * 3, 0.35)
            + 0.016 * sine(t, z * 5)
        )
        * 0.0165
        * strength
    )
    y *= (
        (0.33 + 0.67 * swell(t, 0.19))
        * swell(t, 0.036)
        * (1 - swell(t - hold + 0.046, 0.34))
    )
    return trim(y, -1)


def bass_bows(rng, note, hold, strength):
    t = times(hold + 0.49)
    a = hz(note)
    y = 0
    for i in range(4):
        f = a * (1 + rng.uniform(-0.005, 0.005) + 0.002 * sine(t, 4.75 + i * 0.22))
        z = 0
        for j, w in enumerate([1, 0.55, 0.27, 0.145, 0.094, 0.08, 0.031, 0.015]):
            z += w * wave(f * (j + 1), rng.uniform(0, 6))
        y += pan(z, [-0.41, 0.12, 0.38, -0.06][i])
    y = normalize(y) * 0.013 * strength
    y *= (
        (0.84 + 0.13 * sine(t, 1 / (hold), -1))
        * swell(t, 0.134)
        * (1 - swell(t - hold + 0.075, 0.49))
    )[:, None]
    return trim(room(rng, y, 0.2, 1.65), 0.6)


def air(rng, note, strength, early):
    t = times(6.25)
    f = hz(note)
    a = 0
    for j in range(7):
        freq = (
            f
            * 2 ** (rng.uniform(-0.142, 0.142) / 12)
            * (1 + 0.003 * sine(t, rng.uniform(0.12, 0.5), j))
        )
        z = (
            wave(freq, j)
            + 0.37 * wave(freq * 2, j * 0.3)
            + 0.21 * wave(freq * 3)
            + 0.1 * wave(freq * 4)
            + 0.042 * wave(freq * 6)
        )
        a += pan(z * (0.84 + 0.16 * sine(t, 0.55 + j * 0.014, j)), 0.87 * np.sin(5 * j))
    y = (
        normalize(a)
        * (0.009 * strength)
        * (
            (0.84 + 0.16 * sine(t, 0.29, 3))
            * swell(t, 0.43)
            * (1 - swell(t - 4.3, 1.89))
        )[:, None]
    )
    y = y.astype("float32")
    if early:
        y *= (1 - 0.92 * swell(t - 4.88, 0.441))[:, None]
    return y


def glass(
    rng,
    note,
    hold,
    amount=None,
    scoop=None,
    pitch_offsets=None,
    level=None,
    attack=None,
):
    """A slowly voiced harmonic or a more mobile, breathy partial."""
    if pitch_offsets is not None:
        t = times(hold + 0.864)
        a = 0
        for j, delta in enumerate(pitch_offsets):
            f = hz(note) * 2 ** (delta / 12)
            z = (
                sine(t, f, j * 0.47)
                + sine(t, 2 * f, 0.97) * 0.41
                + sine(t, 3 * f, j + 1) * 0.26
                + sine(t, 4 * f, 0.5) * 0.16
                + sine(t, 5 * f, j) * 0.07
            )
            a += pan(z, (j - 2) * 0.39)
        z = (
            normalize(a)
            * (0.049 if note > 73 else 0.075)
            * 0.38
            * 0.155
            * 10 ** (level / 20)
        )
        z *= (swell(t, attack) * (1 - swell(t - hold + 0.106, 0.78)))[:, None]
        return room(rng, z, 0.39, 2.41, 0.03, 210, 7610)
    f = hz(note)
    t = times(hold + 0.83)
    z = 0
    for j in range(5):
        ff = (
            f
            * 2 ** (rng.uniform(-0.14, 0.14) / 12)
            * (
                1
                + 0.005 * sine(t, rng.uniform(4.65, 5.5), j)
                + 0.0015 * noise(rng, t, 3, 11)
            )
        )
        if scoop:
            ff *= 1 - 0.06 * np.exp(-t / 0.18)
        a = (
            wave(ff)
            + wave(ff * 2, 1) * 0.41
            + wave(ff * 3, 4) * 0.26
            + wave(ff * 4) * 0.16
            + wave(ff * 5, 3) * 0.07
        )
        z += pan(a, (j - 2) * 0.39)
    x = normalize(z) * (0.049 if note > 73 else 0.075) * amount
    x *= (swell(t, 0.127) * (1 - swell(t - hold + 0.106, 0.794)))[:, None]
    return trim(room(rng, x, 0.46, 2.47, 0.028), -1.9)


# Plucked strings


def strings(rng, note, pick):
    t = times(3.45 if pick else 2.24)
    f = hz(note)
    a = 0
    for j in range(2):
        z = 0
        for k in range(1, min(47, int(15400 / f))):
            fr = (
                f
                * k
                * (1 + 0.000013 * k * k)
                * 2 ** ((-0.045 if j == 0 else 0.055) / 12)
            )
            vel = (0.32 + 0.78 * np.abs(np.sin(3.1415 * 0.19 * k))) * k ** (
                -0.98 if pick else -0.73
            )
            if 350 < fr < 1050:
                vel *= 1.27
            if fr > 1700 and not pick:
                vel *= 1.4
            z += (
                vel
                * wave(fr * (1 + 0.0065 * np.exp(-t / 0.035)), rng.uniform(-1, 1))
                * np.exp(
                    -t * (1 + (0.10 if pick else 0.17) * k) / (0.76 if pick else 0.61)
                )
            )
        z += (
            noise(rng, t, 3150, 11550) * decay(t, 0.012) * 0.4
            + noise(rng, t, 220, 3110) * decay(t, 0.028) * 0.18
        )
        a += pan(z, 0.43 if j else -0.45)
    a *= (
        swell(t, 0.00157 if pick else 0.0034)
        * (1 - swell(t - len(t) / RATE + 0.28, 0.25))
    )[:, None]
    return room(rng, unit(a), 0.27 if pick else 0.23, 1.86, 0.012, 220, 8500)


def lute(rng, note, amount):
    return trim(strings(rng, note, False) * 0.38 * amount, -1.25)


def harp(rng, note, amount, kind, soft=False):
    y = strings(rng, note, True) * 0.32
    if kind == "pearl":
        return y * 0.33 * amount
    y = trim(y * amount, -1.55)
    if soft:
        y *= 0.53
        y[:1200] *= fade(1200)[:, None]
        y = lowpass(y, 7300, 3).astype("float32")
    return y


VOICES = {
    "Hollow Wood": shell,
    "Wooden Snare": shell,
    "Choir Diction": diction,
    "Bow Contact": bow,
    "Wire Tremolo": wire,
    "Tremolo Rise": rise,
    "Gran Cassa": gran_cassa,
    "Deep Step": kick,
    "Frame Drums": frame,
    "Seed Shaker": shaker,
    "Silver Jingles": jingles,
    "Suspended Bronze": bronze,
    "Cymbal Swells": cymbal,
    "Distant Thunder": thunder,
    "Timpani": timpani,
    "Wire Lute": lute,
    "Court Harp": harp,
    "Under Current": sub,
    "Bass Bows": bass_bows,
    "Silken Air": air,
    "Glass Harmonics": glass,
}


def render(instrument, note, stream, scale=1.0, **settings):
    """Start at the exact noise draw for this take, independent of render order."""
    seed = 606123 if "pitch_offsets" in settings else 470519
    bitgen = np.random.PCG64(seed)
    state = bitgen.state
    state["state"]["state"] = int(stream, 16)
    bitgen.state = state
    rng = np.random.Generator(bitgen)
    audio = VOICES[instrument](rng, note, **settings)
    return stereo(audio).astype("float32") * scale * 0.40
