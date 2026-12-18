#!/usr/bin/env python3
"""Read-only bounce inspection. Times refer to the first file, in seconds."""
import argparse
from contextlib import ExitStack
import math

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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bounce")
    p.add_argument("--compare", metavar="REFERENCE", help="Aligned file with the same sample rate and channels")
    p.add_argument("--offset", type=int, default=0, help="Reference frame minus bounce frame, positive for extra reference lead-in")
    p.add_argument("--start", type=float, default=0, help="Start in seconds")
    p.add_argument("--end", type=float, help="Exclusive end in seconds")
    p.add_argument("--at", type=float, action="append", default=[], help="Show 50 ms RMS windows around a time. Repeatable.")
    p.add_argument("--band", type=float, nargs=2, metavar=("LOW_HZ", "HIGH_HZ"), help="Also measure the specified band")
    args = p.parse_args()
    if args.offset and not args.compare:
        p.error("--offset needs --compare")
    with ExitStack() as stack:
        src = stack.enter_context(sf.SoundFile(args.bounce, mode="r"))
        ref = stack.enter_context(sf.SoundFile(args.compare, mode="r")) if args.compare else None
        sr, nc = src.samplerate, src.channels
        files = [(src, 0)]
        if ref is not None:
            if (ref.samplerate, ref.channels) != (sr, nc):
                p.error("Sample rates and channel counts must match. Align copies before comparing.")
            files.append((ref, args.offset))
        for f, _ in files:
            print(f"{f.name}   {len(f)} frames   {len(f)/sr:.6f} s   {sr} Hz   {nc} ch   {f.subtype}")
        start = round(args.start * sr)
        stop = len(src) if args.end is None else round(args.end * sr)
        if not 0 <= start < stop <= len(src):
            p.error("Choose a nonempty interval inside the bounce.")
        lo = max(start, -args.offset)
        hi = min(stop, len(ref) - args.offset) if ref is not None else stop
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
            for f, shift in files:
                warm = min(sr, lo + shift)
                zi = np.zeros((len(sos), 2, nc))
                if warm:
                    _, zi = signal.sosfilt(sos, read(f, lo + shift - warm, warm), axis=0, zi=zi)
                states.append(zi)
        rails = 0
        peak = tp = -1.0
        bits = {"PCM_U8": 8, "PCM_S8": 8, "PCM_16": 16, "PCM_24": 24, "PCM_32": 32}.get(src.subtype)
        full_positive = 1.0 - 2.0 ** (1 - bits) if bits else 1.0
        block_size = 131072
        for pos in range(lo, hi, block_size):
            size = min(hi - pos, block_size)
            # Use real context on each side to avoid artificial intersample peaks at block boundaries.
            left, right = min(40, pos), min(40, len(src) - pos - size)
            buf = read(src, pos - left, left + size + right)
            x = buf[left:left + size]
            idx, ch = np.unravel_index(np.argmax(np.abs(x)), x.shape)
            if abs(x[idx, ch]) > peak:
                peak, peak_frame = abs(x[idx, ch]), pos + idx
            rails += int(np.count_nonzero((x >= full_positive) | (x <= -1)))
            for column in buf.T:
                over = signal.resample_poly(column, 4, 1, window=("kaiser", 10))
                tp = max(tp, float(np.max(np.abs(over[left*4:(left+size)*4]))))
            parts = [x]
            if ref is not None:
                parts.append(read(ref, pos + args.offset, size))
            for key, totals in sums.items():
                if key != "Full":
                    for j, data in enumerate(parts):
                        parts[j], states[j] = signal.sosfilt(sos, data, axis=0, zi=states[j])
                totals[0] += np.sum(parts[0] ** 2)
                if ref is not None:
                    a, b = parts
                    totals[1:] += [np.sum(b*b), np.sum((a-b)**2), np.sum(a*b)]
        print(f"Bounce peak {db(peak)} dBFS at {peak_frame/sr:.6f} s   4x peak estimate {db(tp)} dBFS")
        print(f"Samples at or beyond full scale (all channels)   {rails}")
        count = (hi - lo) * nc
        for key, (a, b, diff, cross) in sums.items():
            msg = f"{key} RMS {db(math.sqrt(a/count))} dBFS"
            if ref is not None:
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
            for f, shift in files:
                cells = []
                for k in range(-4, 8):
                    i = frame + k * width
                    cells.append(db(rms(read(f, i + shift, width))) if lo <= i and i + width <= hi else "—")
                print(f"{sec:g} s   {f.name}   50 ms RMS dBFS   {' '.join(cells[:4])} | {' '.join(cells[4:])}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, OverflowError) as exc:
        raise SystemExit(str(exc))
