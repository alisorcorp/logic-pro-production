"""The VD instrument map. Each recipe names a take, never a musical phrase."""

import _industrial_bass as bass
import _industrial_drums as drums
import _industrial_fx as effects
import _industrial_voices as voices
from _industrial_dsp import stereo

VOICES = {
    "Jackhammer": drums.kick,
    "Spark Gap": drums.fire,
    "Air Brake": drums.air_brake,
    "Gated Room": drums.gated_room,
    "Hex Toms": drums.hex_toms,
    "Foil Hats": drums.foil_hats,
    "Curb Chain": drums.curb_chain,
    "Titanium Crash": drums.titanium,
    "Ruin": drums.ruin,
    "Iron Lung": bass.core,
    "Traction": bass.ratchet,
    "Dead Rail": bass.rail,
    "Shredder": bass.rasp,
    "Rotor Stack": bass.stack,
    "Pressure Gate": bass.pressure,
    "Carbide": bass.cabinet,
    "Downforce": bass.force,
    "Funeral Brass": voices.funeral,
    "Siren Array": voices.array,
    "Smoke Strings": voices.smoke,
    "Ghost Engine": voices.cloud,
    "Floodplain": voices.podium,
    "Halation": voices.halation,
    "Burning Air": effects.exhaust,
    "Heat Bloom": effects.lift,
    "Static Surge": effects.hammer,
    "Flyby": effects.flyby,
    "Fracture": effects.fracture,
    "Whiteout": effects.whiteout,
}


def render(name, root, layer, **settings):
    return stereo(VOICES[name](root, layer, **settings))
