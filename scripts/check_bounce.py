#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile"]
# ///
"""Read-only bounce inspection. Times refer to the first file, in seconds."""
import argparse
from contextlib import ExitStack
import math
from pathlib import Path

try:
    import numpy as np
    import soundfile as sf
    from scipy import signal
except ImportError as exc:
    raise SystemExit(f"{exc}. Use a Python environment with numpy, scipy and soundfile.")


def db(a):
    return f"{20 * math.log10(a):.2f}" if a > 0 else "-inf"


def rms(x):
    return math.sqrt(np.mean(np.square(x)))


def read(f, start, length):
    f.seek(start)
    data = f.read(length, always_2d=True, dtype="float64")
    if len(data) != length or not np.isfinite(data).all():
        raise ValueError(f"Invalid samples or short read in {f.name} near frame {start}")
    return data


def blocks(src, lo, hi):
    """Read real context around each block to avoid spurious intersample peaks."""
    block_size = 131072
    for pos in range(lo, hi, block_size):
        size = min(hi - pos, block_size)
        left, right = min(40, pos), min(40, len(src) - pos - size)
        buf = read(src, pos - left, left + size + right)
        peak = 0.0
        for column in buf.T:
            over = signal.resample_poly(column, 4, 1, window=("kaiser", 10))
            peak = max(peak, float(np.max(np.abs(over[left*4:(left+size)*4]))))
        yield pos, buf[left:left + size], peak


def read_sum(files, start, length):
    total = read(files[0], start, length)
    for f in files[1:]:
        total += read(f, start, length)
    return total


def duplicate_path(paths):
    seen = set()
    for path in paths:
        stat = Path(path).stat()
        identity = (stat.st_dev, stat.st_ino)
        if identity in seen:
            return path
        seen.add(identity)
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bounce")
    comparison = p.add_mutually_exclusive_group()
    comparison.add_argument("--compare", metavar="REFERENCE", help="Aligned file with the same sample rate and channels")
    comparison.add_argument("--stems", nargs="+", metavar="STEM",
                            help="Sum full-length aligned stem files at unity gain and compare with the bounce")
    p.add_argument("--offset", type=int, default=0, help="Reference frame minus bounce frame, positive for extra reference lead-in")
    p.add_argument("--start", type=float, default=0, help="Start in seconds")
    p.add_argument("--end", type=float, help="Exclusive end in seconds")
    p.add_argument("--at", type=float, action="append", default=[], help="Show 50 ms RMS windows around a time. Repeatable.")
    p.add_argument("--band", type=float, nargs=2, metavar=("LOW_HZ", "HIGH_HZ"), help="Also measure the specified band")
    args = p.parse_args()
    if args.offset and not args.compare:
        p.error("--offset needs --compare")
    if args.stems:
        duplicate = duplicate_path([args.bounce, *args.stems])
        if duplicate is not None:
            p.error(f"Duplicate input in stem comparison: {duplicate}")
    paths = [args.compare] if args.compare is not None else args.stems or []
    with ExitStack() as stack:
        src = stack.enter_context(sf.SoundFile(args.bounce, mode="r"))
        sr, nc = src.samplerate, src.channels
        refs = []
        for path in paths:
            f = stack.enter_context(sf.SoundFile(path, mode="r"))
            if (f.samplerate, f.channels) != (sr, nc):
                p.error(f"Sample rates and channel counts must match: {path}")
            if args.stems and len(f) != len(src):
                p.error(f"Stem length differs from bounce: {path}. Export the same range with no trimming.")
            refs.append(f)
        groups = [([src], 0, src.name)]
        for f in [src] + refs:
            print(f"{f.name}   {len(f)} frames   {len(f)/sr:.6f} s   {sr} Hz   {nc} ch   {f.subtype}")
        if refs:
            label = f"sum of {len(refs)} stems at unity gain" if args.stems else refs[0].name
            groups.append((refs, args.offset, label))
            print(f"Reference: {label}")
        start = round(args.start * sr)
        stop = len(src) if args.end is None else round(args.end * sr)
        if not 0 <= start < stop <= len(src):
            p.error("Choose a nonempty interval inside the bounce.")
        lo = max(start, -args.offset)
        hi = min(stop, len(refs[0]) - args.offset) if refs else stop
        if hi <= lo:
            p.error("The two files do not overlap in this interval.")
        if (lo, hi) != (start, stop):
            print("Partial overlap. Check any unmatched intro or tail separately.")
        print(f"Measured frames [{lo}, {hi})   {lo/sr:.6f} to {hi/sr:.6f} s")
        # Accumulate energies per band for the files, difference and cross product.
        sums = {"Full": np.zeros(4)}
        if args.band:
            low, high = args.band
            if not 0 < low < high < sr / 2:
                p.error("Band must lie between 0 Hz and Nyquist.")
            sos = signal.butter(6, args.band, btype="bandpass", fs=sr, output="sos")
            label = f"{low:g}–{high:g} Hz"
            sums[label] = np.zeros(4)
            states = []
            for group, shift, _ in groups:
                warm = min(sr, lo + shift)
                zi = np.zeros((len(sos), 2, nc))
                if warm:
                    _, zi = signal.sosfilt(sos, read_sum(group, lo + shift - warm, warm), axis=0, zi=zi)
                states.append(zi)
        rails = 0
        max_error = 0.0
        first_difference = None
        peak = tp = -1.0
        bits = {"PCM_U8": 8, "PCM_S8": 8, "PCM_16": 16, "PCM_24": 24, "PCM_32": 32}.get(src.subtype)
        full_positive = 1.0 - 2.0 ** (1 - bits) if bits else 1.0
        for pos, x, block_peak in blocks(src, lo, hi):
            size = len(x)
            tp = max(tp, block_peak)
            idx, ch = np.unravel_index(np.argmax(np.abs(x)), x.shape)
            if abs(x[idx, ch]) > peak:
                peak, peak_frame = abs(x[idx, ch]), pos + idx
            rails += int(np.count_nonzero((x >= full_positive) | (x <= -1)))
            parts = [x]
            if refs:
                parts.append(read_sum(refs, pos + args.offset, size))
                error = np.abs(x - parts[1])
                if first_difference is None and error.any():
                    first_difference = pos + int(np.argmax(error != 0)) // nc
                block_max = error.max()
                if block_max > max_error:
                    idx, error_channel = np.unravel_index(np.argmax(error), error.shape)
                    max_error, error_frame = block_max, pos + idx
            for key, totals in sums.items():
                if key != "Full":
                    for j, data in enumerate(parts):
                        parts[j], states[j] = signal.sosfilt(sos, data, axis=0, zi=states[j])
                totals[0] += np.sum(parts[0] ** 2)
                if refs:
                    a, b = parts
                    totals[1:] += [np.sum(b*b), np.sum((a-b)**2), np.sum(a*b)]
        print(f"Bounce peak {db(peak)} dBFS at {peak_frame/sr:.6f} s   4x peak estimate {db(tp)} dBFS")
        print(f"Samples at or beyond full scale (all channels)   {rails}")
        if refs:
            if first_difference is None:
                print("Sample-exact match in the measured interval")
            else:
                print(f"First unequal frame {first_difference} ({first_difference/sr:.6f} s)"
                      f"   largest sample difference {db(max_error)} dBFS at {error_frame/sr:.6f} s"
                      f" (channel {error_channel+1})")
        count = (hi - lo) * nc
        for key, (a, b, diff, cross) in sums.items():
            msg = f"{key} RMS {db(math.sqrt(a/count))} dBFS"
            if refs:
                msg += f"   ref {db(math.sqrt(b/count))}   difference RMS {db(math.sqrt(diff/count))} dBFS"
                if a and b:
                    msg += f"   level delta {10*math.log10(a/b):+.4f} dB   similarity {cross/math.sqrt(a*b):.8f}"
                else:
                    msg += "   silent input, similarity undefined"
            print(msg)
        width = round(.05 * sr)
        for sec in args.at:
            frame = round(sec * sr)
            if not lo <= frame < hi:
                p.error(f"--at {sec:g} lies outside the measured interval.")
            for group, shift, name in groups:
                cells = []
                for k in range(-4, 8):
                    i = frame + k * width
                    cells.append(db(rms(read_sum(group, i + shift, width))) if lo <= i and i + width <= hi else "—")
                print(f"{sec:g} s   {name}   50 ms RMS dBFS   {' '.join(cells[:4])} | {' '.join(cells[4:])}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, OverflowError) as exc:
        raise SystemExit(str(exc))
