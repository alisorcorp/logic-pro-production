"""A new eight-bar exercise in F-sharp minor, independent of any session MIDI.

Both the MIDI and the dry listening copy use the same sequence of one-shot triggers.
Beat zero is bar 1. The preview has fixed track trims and one common peak adjustment.
"""

from collections import defaultdict
from functools import lru_cache

import mido
import numpy as np
import soundfile as sf

from _industrial_dsp import BPM, RATE, gain

TRIMS = {
    "Jackhammer": -1,
    "Air Brake": -2,
    "Foil Hats": 3,
    "Iron Lung": -2.5,
    "Traction": -1,
    "Pressure Gate": -3,
    "Halation": -4,
    "Fracture": -9,
    "Whiteout": -11,
}


def exercise():
    notes = defaultdict(list)
    for bar, root in enumerate((30, 30, 26, 28, 30, 26, 28, 30)):
        for beat in range(4):
            at = 4 * bar + beat
            if at == 15:
                continue
            notes["Jackhammer"].append((at, 36, 120 if not beat else 95))
            notes["Iron Lung"].append((at, root, 104 if beat % 2 == 0 else 122))
            notes["Traction"].append((at, root, 106 if beat % 2 == 0 else 92))
            if beat % 2:
                notes["Air Brake"].append((at, 38 if beat == 1 else 40, 119))
            notes["Foil Hats"].append((at + 0.5, 46 if beat == 3 else 42, 110))
            if bar > 0 and at not in (14, 31):
                # Answer the kick on the three empty subdivisions.
                for sub, velocity in enumerate((56, 87, 72), start=1):
                    if sub == 3 and beat == 3:
                        continue
                    octave = 12 if sub == 2 and beat == 3 else 0
                    notes["Pressure Gate"].append(
                        (at + sub / 4, root + 12 + octave, velocity)
                    )
    notes["Air Brake"].extend(
        [
            (14.5, 37, 90),
            (14.75, 39, 52),
            (14.875, 37, 52),
            (15, 38, 119),
            (15.5, 39, 90),
        ]
    )
    notes["Fracture"] = [(7.75, 60, 73), (11.5, 61, 73), (15.75, 67, 73)]
    notes["Whiteout"] = [(16, 62, 73)]
    notes["Halation"] = [
        (16.5, 69, 84),
        (18, 73, 70),
        (19.5, 71, 42),
        (20, 66, 112),
        (23, 73, 56),
        (24, 71, 98),
        (26, 68, 56),
        (27.5, 69, 42),
        (28, 66, 124),
    ]
    return notes


def write(folder, banks):
    midi = mido.MidiFile(type=1, ticks_per_beat=960)
    tempo = midi.add_track("Tempo")
    tempo.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM)))
    tempo.append(mido.MetaMessage("time_signature", numerator=4, denominator=4))
    tempo.append(mido.MetaMessage("key_signature", key="F#m"))
    events = exercise()
    sounds = []

    @lru_cache(maxsize=64)
    def sample(path):
        return sf.read(folder / path, dtype="float32", always_2d=True)[0]

    for ch, (name, trim) in enumerate(TRIMS.items()):
        track = midi.add_track(name)
        last = 0
        for beat, key, velocity in sorted(events[name]):
            hits = [
                r["File"]
                for r in banks[name]
                if int(r["Root note"]) == key
                and int(r["Low velocity"]) <= velocity <= int(r["High velocity"])
            ]
            if len(hits) != 1:
                raise ValueError(
                    f"Expected one {name} take for key {key}, velocity {velocity}"
                )
            tick = round(beat * midi.ticks_per_beat)
            track.append(
                mido.Message(
                    "note_on", channel=ch, note=key, velocity=velocity, time=tick - last
                )
            )
            # These patches play to the end of each WAV. The short MIDI events only trigger them.
            track.append(
                mido.Message("note_off", channel=ch, note=key, velocity=0, time=60)
            )
            last = tick + 60
            sounds.append((round(beat * 60 * RATE / BPM), sample(hits[0]), gain(trim)))

    length = max(start + len(x) for start, x, _ in sounds)
    mix = np.zeros((length, 2))
    for start, x, amp in sounds:
        mix[start : start + len(x)] += amp * x
    mix *= gain(-2) / np.max(np.abs(mix))
    end_tick = round(length * BPM * midi.ticks_per_beat / (60 * RATE))
    tempo.append(mido.MetaMessage("end_of_track", time=end_tick))
    midi.save(folder / "Groove.mid")
    sf.write(folder / "Groove.wav", mix, RATE, subtype="PCM_24")
