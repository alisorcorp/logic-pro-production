"""Slow electronic voices, glass and plucked strings for Logic Sampler.

Each recipe belongs to a sample, which several velocity zones can share.
Only an explicitly supplied zither folder enables local sample input.
"""

from fractions import Fraction
from functools import lru_cache
from io import BytesIO

import numpy as np
import soundfile as sf
from scipy import signal as sg
from _instruments import (
    RATE,
    decay,
    hz,
    normalize,
    pan,
    rms,
    sine,
    stereo,
    swell,
    times,
)


def gain(db):
    return 10 ** (db / 20)


def wave(freq, phase=0):
    return np.sin(np.cumsum(freq) * (2 * np.pi / RATE) + phase)


def envelope(t, start, attack, release, tail):
    return swell(t - start, attack) * (1 - swell(t - release, tail))


def lowpass(x, cutoff, order=3):
    return sg.sosfiltfilt(
        sg.butter(order, cutoff, fs=RATE, btype="low", output="sos"), x, axis=0
    )


def highpass(x, cutoff, order=3):
    return sg.sosfiltfilt(
        sg.butter(order, cutoff, fs=RATE, btype="high", output="sos"), x, axis=0
    )


def noise(t, low, high, rng):
    sos = sg.butter(3, [low, high], fs=RATE, btype="band", output="sos")
    return normalize(sg.sosfilt(sos, rng.standard_normal(len(t))))


def generator(seed, stream):
    # A single restored draw makes a take independent of bank and zone order.
    engine = np.random.PCG64(seed)
    state = engine.state
    state["state"]["state"] = int(stream, 16)
    engine.state = state
    return np.random.Generator(engine)


def air(p, seed, stream):
    """Five drifting voices under an independently breathing, higher layer."""
    shimmer = p >= 60
    rng = generator(seed, stream)
    d = 8.75 if shimmer else 7.45
    t = times(d)
    f = hz(p)
    a, b = 0, 0
    for j in range(5):
        ph = rng.random() * 6.28
        freq = (
            f
            * 2 ** (rng.uniform(-6.8, 6.8) / 1200)
            * (1 + 0.00154 * sine(t, rng.uniform(0.085, 0.24), ph))
        )
        w = np.cumsum(freq) * 2 * np.pi / RATE
        tone = (
            np.sin(w + ph)
            + 0.39 * np.sin(2 * w + 0.3 * j)
            + 0.18 * np.sin(3 * w + 1.6 * j)
        )
        ripple = (
            np.sin(4 * w + ph) * 0.21
            + np.sin(7 * w + 1.1 * j) * 0.073
            + np.sin(8 * w + 1.7 * j) * 0.054
        )
        amp = 0.82 + 0.18 * sine(t, rng.uniform(0.138, 0.39), ph)
        a += pan(tone * amp, [-0.75, 0.84, 0.13, -0.43, 0.52][j])
        b += pan(ripple * amp, [0.33, -0.91, 0.75, -0.56, 0.32][j])
    move = swell(t - 1.5, 3.74) * 0.6 + (0.3 + 0.24 * sine(t, 0.23, 1.7))
    y = normalize(a) + normalize(b) * (move * (0.128 if shimmer else 0.082))[:, None]
    # The upper halo breathes in and out independently.
    for k in [-1, 1]:
        glass = wave(
            2 * f * (1 + 0.0027 * sine(t, 0.16, k * 0.9)), k * 2.1
        ) + 0.36 * wave(3 * f * (1 + 0.003 * sine(t, 0.41, k * 2)), 1.81)
        y += pan(glass * 0.136 + noise(t, 820, 3310, rng) * 0.015, 0.77 * k)
    z = normalize(highpass(lowpass(y, 6750), 109))
    a = envelope(
        t,
        0,
        1.84 if shimmer else 1.56,
        4.56 if shimmer else 4.48,
        4.08 if shimmer else 2.91,
    )
    a *= 0.944 + 0.047 * sine(t, 0.36, rng.random() * 6)
    return z * a[:, None] * gain(-39 if not shimmer else -42)


def lantern(p, bright):
    t = times(1.47)
    f = hz(p)
    w = 2 * np.pi * f * t
    # A round attack with phase modulation that recedes as the note rings.
    mod = (0.47 + 0.68 * bright) * np.exp(-t / 0.275) * np.sin(2 * w + 0.73)
    z = (
        np.sin(w + 0.22 + mod)
        + 0.211 * np.sin(2 * w + 0.5 * mod)
        + 0.118 * np.sin(3 * w + 1.7 + mod)
    )
    d = decay(t, 0.31 + 0.048 * bright, 0.075) * envelope(t, 0, 0.039, 0.96, 0.48)
    x = stereo(z) * 0.83
    for j in (1, -1):
        y = (
            np.sin(w * (1 + 0.0042 * j) + 0.1 * j + 0.6 * mod)
            + np.sin(2 * w + 0.17 * j) * 0.24
        )
        x += pan(y * 0.31, j * 0.67)
    return normalize(x) * d[:, None] * gain(-28.5 if p < 45 else -29.9)


def glass(p, fast, seed, stream):
    """Two near-unison modes beat under a slow swell on the glass rim."""
    rng = generator(seed, stream)
    f = hz(p)
    t = times(5.2)
    z = 0
    for j, (ratio, amp, rel) in enumerate(
        [
            (1.0, 1.0, 1.18),
            (2.004, 0.36, 0.87),
            (2.696, 0.068, 0.41),
            (4.018, 0.164, 0.48),
            (5.41, 0.047, 0.36),
            (6.073, 0.012, 0.22),
            (1.005, 0.46, 1.46),
        ]
    ):
        fr = (
            f * ratio
            + (np.exp(-t / 0.43) * 1.01)
            + 0.44 * sine(t, 1.13, rng.random() * 6)
        )
        a = decay(t, rel, (0.056 if fast else 0.016) * (1.2 if j in (0, 6) else 0.72))
        z += pan(a * wave(fr, rng.uniform(-3, 3)) * amp, rng.uniform(-0.71, 0.71))
    z += pan(noise(t, 1700, 5740, rng) * decay(t, 0.32, 0.12) * 0.019, -0.37)
    z = lowpass(z, 2550, 2) * envelope(t, 0, 0.83 if fast else 1.17, 3.6, 1.58)[:, None]
    return z * gain(-34.6) / (rms(z[int(0.6 * RATE) : int(1.33 * RATE)]) + 1e-9)


def shore(i, rng):
    t = times(12.2)
    z = 0
    for j in (0, 1):
        x = (
            noise(t, 307, 1274, rng) * 0.64
            + noise(t, 2900, 7500, rng) * 0.18
            + noise(t, 155, 520, rng) * 0.63
        )
        x += (
            noise(t, 357, 381, rng) * 0.24
            + noise(t, 861, 903, rng) * 0.16
            + noise(t, 582, 596, rng) * 0.19
        )
        x *= 0.84 + 0.16 * sine(t, 0.207, j * 0.8 + i)
        z += pan(x, 0.94 * (-1) ** j)
    # Far ripples made from short glass resonances, blended into the air.
    for a in rng.uniform(0.43, 8.56, 4):
        x = t[int(RATE * a) : int(RATE * a) + 14880] - a
        f = rng.choice([587.33, 880, 1174.66, 1318.51, 1760, 2349.3])
        y = wave(f * (0.98 + 0.108 * np.exp(-x / 0.010))) * decay(x, 0.038, 0.0035)
        z[int(RATE * a) : int(RATE * a) + len(x)] += pan(
            y * rng.uniform(0.07, 0.21), rng.uniform(-0.76, 0.76)
        )
    y = envelope(t, 0, 2.74 if i else 1.22, 6.41, 5.78) * (
        0.74 + 0.21 * sine(t, 0.14, 0.2 * i)
    )
    return normalize(z) * y[:, None] * gain(-51.2)


def billow(rng):
    t = times(5.3)
    a = envelope(t, 0, 3.07, 3.0, 2.27)
    z = 0
    for j in (0, 1):
        w = (
            noise(t, 340, 1550, rng) * 0.64
            + noise(t, 2150, 7450, rng) * 0.26
            + noise(t, 5450, 10900, rng) * swell(t, 3.6) * 0.11
        )
        w += wave(294 + 0.5 * np.sin(t * 3.4 + j)) * swell(t, 1.46) * 0.54
        z += pan(w, (-1) ** j * 0.75)
    return normalize(z) * (a**2)[:, None] * gain(-44.2)


def wind(_p, variant, rise, seed, stream):
    rng = generator(seed, stream)
    return billow(rng) if rise else shore(variant, rng)


def undertow(p, duration, duck=False):
    """Centered bass. One variant makes space for four kick accents."""
    d = duration
    t = times(d + 0.58)
    f = hz(p)
    ph = 2 * np.pi * f * t + 0.042
    z = (
        np.sin(ph)
        + np.sin(2 * ph + 0.17) * (0.68 if p < 30 else 0.42)
        + 0.082 * np.sin(3 * ph + 0.28)
    )
    z += 0.038 * np.sin(5 * ph + 0.8)
    trem = 0.878 - 0.09 * sine(t, 0.625, 0.72) - 0.048 * sine(t, 1.25, 0.65)
    a = envelope(t, 0, 0.385, d - 0.28, 0.805) * trem
    z = normalize(np.tanh(z * 0.95)) * a * gain(-31.85 if p < 32 else -33.3)
    if duck:
        # Preserve the pre-shaped one-shot at this velocity. Use another for a free sustain.
        dbs = -1.25
        for beat in (0, 5.5, 8, 12):
            hit = beat * 0.8
            dbs -= 3.7 * envelope(t + 0.0275, hit - 0.035, 0.042, hit + 0.057, 0.223)
        # The second pass was made from a 24-bit bounce, before the gain envelope.
        with BytesIO() as intermediate:
            sf.write(
                intermediate, z.astype("float32"), RATE, format="WAV", subtype="PCM_24"
            )
            intermediate.seek(0)
            printed, _ = sf.read(intermediate, dtype="float32")
        z = printed * gain(dbs)
    return z


def current(p, seed, beats, db, motion):
    """The two-beat filter pulse is printed at 75 BPM on the root key."""
    t = times(beats * 0.8 + 0.63)
    r = t / t[-1]
    f = hz(p)
    rng = np.random.default_rng(seed)
    phase = rng.uniform(0, 2 * np.pi)
    # Start motion softly and let the low mids gather beneath the acoustic phrase.
    w = swell(r, 0.28) * (1.0 - swell(r - 0.66, 0.34))
    # Each take starts a whole bar later in the original 75 BPM modulation.
    cycle = (4 * (seed - 8318) * 0.8 + t) * 1.25
    m = 0.5 - 0.5 * np.cos(np.pi * cycle + 0.35)
    lfo = (
        0.47
        + 0.24 * np.sin(1.58 * np.pi * r - 0.97)
        + 0.24 * m
        + 0.098 * np.sin(2 * np.pi * cycle - 0.14)
    )
    z = 0
    for k in range(4):
        cents = [-5.4, -1.6, 1.36, 4.3][k]
        base = f * 2 ** (cents / 1200)
        ph = 2 * np.pi * base * t + phase + rng.uniform(-2.8, 2.8)
        ph += 0.114 * sine(t, 0.164, 0.83 * k)
        a = 0.37 + 0.76 * motion * lfo + 0.26 * w
        dry = (
            0.41 * np.sin(ph)
            + 0.66 * np.sin(2 * ph + 0.101 * k)
            + 0.16 * np.sin(3 * ph + 0.45)
        )
        raw = np.sin(4 * ph)
        for i in (5, 6, 7, 8, 9, 10, 11, 12, 14):
            raw += (
                np.sin(i * ph + np.pi * 0.06 * k)
                * (4.0 / i) ** 1.11
                * (0.54 if i % 2 else 0.81)
            )
        y = dry + 0.24 * raw * a + 0.105 * raw * a * np.sin(2 * ph + phase)
        pan0 = [-0.89, -0.19, 0.17, 0.91][k]
        z += pan(y, pan0)
    z = highpass(z, min(135, f * 1.2))
    z = normalize(z)
    colour = 0
    for k in [-1, 1]:
        dust = noise(t, 255, 1730, rng) * 0.57 + noise(t, 635, 2600, rng) * 0.23
        colour += pan(dust * 0.068 * (0.55 + w) * (0.55 + 0.74 * lfo), k * 0.77)
    z += colour
    z = z + 0.23 * np.tanh(z * 1.46)
    z = normalize(z) * gain(db)
    amp = envelope(t, 0, min(t[-1] * 0.265, 2.07), 0.64 * t[-1], t[-1] * 0.36) * (
        0.818 + 0.165 * lfo + 0.11 * m * motion
    )
    if motion > 0.70:
        mod = np.exp(-(((cycle % 2.0) / 0.362) ** 2)) + np.exp(
            -((((cycle % 2.0) - 2.0) / 0.119) ** 2)
        )
        amp *= 1.0 - 0.24 * mod
    z *= amp[:, None]
    return z


@lru_cache(maxsize=3)
def _recording(folder, tag):
    path = folder / f"Zither {tag}.wav"
    if path.resolve().parent != folder or not path.is_file():
        raise ValueError(f"Missing or out-of-folder zither source: {path}")
    x, rate = sf.read(path, dtype="float32")
    if (
        x.ndim != 1
        or rate < 16000
        or len(x) < rate
        or not np.isfinite(x).all()
        or not x.any()
    ):
        raise ValueError(
            f"Expected a mono zither note at least one second long: {path}"
        )
    return x, rate


def _course(note, tag, cents, t, delay, folder):
    """Single pluck. By default model the two outside strings at the bridge."""
    if folder is None:
        m = np.maximum(t - delay, 0)
        f = hz(note) * 2 ** (cents / 1200)
        x = np.zeros_like(m)
        # The plectrum and the bridge touch each string at different nodes.
        position = 0.185 if delay else 0.255
        for h in range(1, 24):
            amplitude = (
                np.sin(np.pi * position * h) * np.sin(np.pi * 0.423 * h) / h**0.89
            )
            phase = 2 * np.pi * f * h * np.sqrt(1 + 0.000038 * h * h) * m
            life = 1.19 / (1 + 0.11 * h + 0.006 * h * h)
            x += (
                amplitude
                * np.cos(phase + 0.43 * h + 0.14 * np.exp(-m / 0.011))
                * decay(m, life, 0.00125)
            )
    else:
        # Measured roots for the local Alchemy zither recordings.
        roots = {"F1": 40.94, "F2": 52.94, "C3": 59.99}
        source, rate = _recording(folder, tag)
        ratio = RATE / rate * 2 ** ((roots[tag] - note - 0.01 * cents) / 12)
        scale = Fraction(ratio).limit_denominator(337)
        audio = sg.resample_poly(
            source[: round(len(t) / ratio) + 70], scale.numerator, scale.denominator
        )
        x = np.zeros(len(t))
        i = round(delay * RATE)
        length = min(len(audio), len(x) - i)
        x[i : i + length] = audio[:length]
    x = highpass(x, min(112, hz(note) * 0.74))
    return x / (rms(x[: RATE // 5]) + 1e-8)


def qanun(p, seed, seconds, db, folder=None):
    """Three strings with staggered attacks, bridge noise and sympathetic resonance."""
    rng = np.random.default_rng(seed)
    t = times(seconds + 0.38)
    velocity = np.clip((db + 41.0) / 14, 0.0, 1.0)
    tags = ("F1", "F2") if p < 48 else ("F2", "C3") if p < 56 else ("C3", "F2")
    a = _course(p, tags[0], -0.9, t, 0, folder)
    b = _course(p, tags[1], 2.8, t, 0.006 + rng.uniform(0, 0.003), folder)
    f = hz(p)
    angle = rng.uniform(0.13, 0.22)
    m = t - 0.013
    ww = 2 * np.pi * f * 2 ** (-3.9 / 1200) * m
    x = np.zeros_like(t)
    for h in range(1, 16):
        v = np.sin(angle * h * np.pi) * np.sin(0.38 * np.pi * h + 0.18) / h**0.82
        phase = ww * h * np.sqrt(1 + 0.000048 * h * h)
        x += (
            np.sin(phase + 0.36)
            * v
            * decay(np.maximum(m, 0), 1.44 / (1 + 0.12 * h + 0.006 * h * h), 0.0019)
        )
    c = x / (rms(x[: RATE // 5]) + 1e-9)
    pick = noise(t, 1320, 8060, rng) * decay(t, 0.028, 0.0012)
    touch = sg.sosfilt(
        sg.butter(2, [252, 742], fs=RATE, btype="band", output="sos"),
        rng.standard_normal(len(t)),
    )
    thump = normalize(touch) * decay(t, 0.032, 0.0022)
    strings = pan(a, -0.095) + pan(b, 0.25) * 0.60 + pan(c, -0.38) * 0.64
    skin = pan(
        noise(t, 460, 1210, rng) * decay(t, 0.058, 0.0035) * 0.195 - 0.038 * thump,
        -0.22,
    )
    ring = 0
    partials = [
        (1, 1, 1, 0.68),
        (2, -2, 0.75, 0.56),
        (3, 0, 0.86, 0.42),
        (4, 2, 0.62, 0.31),
        (5, -2, 0.38, 0.23),
        (6, 2, 0.46, 0.305),
        (7, -1, 0.22, 0.21),
        (8, 2, 0.11, 0.12),
        (9, -3, 0.11, 0.106),
        (10, -2, 0.12, 0.104),
    ]
    for h, cents, weight, tail in partials:
        freq = f * h * 2 ** (cents / 1200.0) * (1 + 0.000031 * h * h)
        du = t - 0.008 * rng.random()
        phase = 2 * np.pi * freq * du + 0.16 * np.sin(du * 14.43 + h)
        ring += pan(
            np.cos(phase + 2.54) * weight * decay(np.maximum(du, 0), tail, 0.0042),
            rng.uniform(-0.49, 0.49),
        )
    resonance = 0
    for step, cents, level, delay, spread in [
        (12, 5, 0.39, 0.024, -0.5),
        (12, -4, 0.34, 0.036, 0.66),
        (19, 0, 0.116, 0.015, 0.13),
    ]:
        u = np.maximum(t - delay, 0)
        phase = 2 * np.pi * f * 2 ** ((step + cents / 100.0) / 12) * u
        z = (
            np.sin(phase)
            + 0.53 * np.cos(2 * phase)
            + 0.43 * np.sin(3 * phase + 0.7)
            + 0.13 * np.sin(4 * phase + 0.14)
        )
        resonance += pan(z * decay(u, 0.68, 0.043) * level, spread)
    y = (
        0.41 * strings
        + 0.31 * ring
        + skin * 0.94
        + 0.14 * pan(pick, 0.1)
        + 0.106 * pan(thump, -0.08)
        + 1.42 * resonance
    )
    y = 0.64 * lowpass(y, 2600 + 1250 * velocity) + 0.36 * lowpass(y, 5680)
    z = pan(highpass(y, 85, 2), -0.08 + min(0.25, (p - 53) * 0.012))
    z *= (
        (0.28 + 0.72 * np.exp(-t / 1.07))
        * swell(t, 0.0024)
        * swell(t[::-1], min(seconds * 0.57, 0.96))
    )[:, None]
    z *= gain(db - 20 * np.log10(rms(z[: int(0.384 * RATE)])))
    return z


ZITHER = "Qanun - Dark Silk"
VOICES = {
    "Vesper Air": air,
    "Lantern Pulse": lantern,
    "Bowed Glass": glass,
    "Wind over Stone": wind,
    "Undertow": undertow,
    "Dusk Current": current,
    ZITHER: qanun,
}


def render(name, note, settings, zither_dir=None):
    options = {"folder": zither_dir} if name == ZITHER else {}
    return stereo(VOICES[name](note, **settings, **options)).astype("float32")
