# Industrial synthwave

Start with eight bars. Listen to the bass alone, the bass with the drums, then the full band at the same listening level. If the groove vanishes when the top line is muted, fix the low riff first.

## Give the listener something to predict

For a new piece, use references to compare the pulse, bass weight, snare decay and the moment another voice enters. A MIDI example can reveal spacing, repetition and where the player rests. Write a fresh rhythm and tune. Keep the source files out of the project.

In Vesper Drive the useful tempo settled at **132 BPM in 4/4**. Treat that as a property of these one-shots. Choose the tempo for the song before printing synced material. A lead requested near 1:12 landed on bar 41 at 1:12.727 with bar 1 at zero. An excerpt’s timestamp may use another origin.

1. Write a two-bar question and answer over a low pedal. Hold the attack pattern still. Change one ending or move an inner voice by a semitone while the bass holds. Repeat long enough to hear the answer coming.
2. Keep the kick and backbeat straight. Try the kick on beat one and three sixteenth-note bass strokes on the remaining subdivisions of that beat. Repeat the cell. Leave a gap for the fill. Compare the **audible** hits with the grid before moving MIDI.
3. Bring in a second voice on a later statement. Hold one chord tone while the lower line moves, then answer in its gap. Try an octave lower if the solo sounds like a thin game lead. A firm center, a quieter lower octave, slowly drifting sides and less attack noise can keep the line audible through distortion.
4. Change one family per section. Add the high answer, leave a break for the drums, thin to the pedal and an inner voice, then bring back the approved hook. A few held choir chords can mark a change. Check the requested register, mutes and exclusions again before printing.

## Build weight without losing the kick

- **Iron Lung** carries a centered fundamental. On MIDI 24–36 try velocity 104 with the kick and 122 where the snare takes over. The body opens sooner on the second take. Compare mono, with and without the kick.
- **Traction** adds a quarter-note pulse above it. **Dead Rail** lets you place individual sixteenths. **Shredder** supplies three in one shot. Pick one for a first pass. Stacking all three on every hit can obscure the spaces.
- Put **Pressure Gate** an octave above the low part. Start with the same rhythm, then omit some attacks. Give the wide layer movement with its filter. Keep the sub centered and dry. Check which layers already duck before keying another compressor.
- To compare with a heavier reference, match perceived loudness first. Compare the same kick, backbeat and gap in the full mix, then below roughly 100 Hz. A sub that arrives late, a short kick and phase cancellation call for different fixes. Spot-check a small speaker and headphones.

## Make the change of section audible

**Snare.** For a deeper hit, shorten the bright wires and listen for the head settling around 147–148 Hz. Put the room on a separate fader. Try Air Brake 38 and 40 for the body, 37 and 39 for shorter, slightly wider pickups. Start on the “and” of three, tuck two quiet 32nds into the approach to four, then land the full stroke. On the next fill, leave one stroke out or let a tom answer. Check the last half-bar into the first kick with cycle off.

**Metal.** Put a relay click in a rest and answer on the opposite side. Try a short motor cut at the end of a phrase or a reverse scrape leading into a stop. Leave the first statement of a new melody clear. If the glitch changes the perceived downbeat, shorten it or move it into a wider gap.

**Noise.** Put the wash on the drop itself. Let the top octave die first, leave softer midrange air behind and dip it around later kicks. Listen through the whole release. A rise before the beat and a wash after it do different jobs. Compare the full mix with each muted. [Halation, Fracture and Whiteout](#play-the-instruments) contain their own ambience. Keep those effects out of shared prints when a single mute should remove the whole sound.

## Play the instruments

Choose one of these builds from the skill directory. Each needs a new folder. For [setup, storage and offline checks](patches.md#build-the-collection), see the patch guide.

```sh
# Nine instruments and an eight-bar example, about 202 MiB
uv run scripts/build_instruments.py "$HOME/Music/Industrial Demo" --demo

# Only the instruments you name
uv run scripts/build_instruments.py "$HOME/Music/Industrial Quartet" \
  --only "Iron Lung" --only "Air Brake" --only Halation --only Whiteout

# All 29 instruments
uv run scripts/build_instruments.py "$HOME/Music/Industrial" --collection industrial
```

The demo’s `Groove.wav` is a listening copy mixed from the generated samples. `Groove.mid` contains the same triggers in F♯ minor. Import it at 132 BPM, load each matching `.exs` on its own stereo Sampler track and let the last echo ring. The WAV uses fixed [track trims](../scripts/_industrial_example.py) and a common gain adjustment. Set the Logic balance by ear. Listen to the short snare strokes before bar 5, then the noise on beat one and the lead half a beat later. `Audition.mid` tests every zone separately.

The [full zone table](../assets/industrial/voices.csv) lists inclusive velocity boundaries. The table below gives representative trigger values. MIDI 60 is middle C.

| Instrument | MIDI notes | First thing to try |
| --- | --- | --- |
| Jackhammer | 36 | Velocity 95 then 120 for a short kick with a fast pitch drop. |
| Spark Gap | 36 | Add just enough of the top click for a small speaker. |
| Air Brake | 37–40 | Full strokes on 38/40, pickups on 37/39. Try 52, 90, 119. |
| Gated Room | 38 | Velocities 62, 100, 119. Bring the longest gate in at a section change. |
| Hex Toms | 41, 43, 45 | Descend from 45 to 41 into a gap. |
| Foil Hats | 42, 46 | Short and open hits. Leave space around the snare. |
| Curb Chain | 56, 58 | Tight metal cluster and longer alternating rattles. |
| Titanium Crash | 49, 51 | Short and long tails. Let 51 ring past the downbeat. |
| Ruin | 40 | A low impact with a long pitched decay. Check the harmony. |
| Iron Lung | 24–36 | A quarter of bass per trigger. Select its attack around the kick. |
| Traction | 24–36 | Low pulse. Try 65, 92, 121 against the same sub note. |
| Dead Rail | 24–36 | Single strokes. Compare 62, 86 and 111 on one pitch. |
| Shredder | 24–36 | Three sixteenths. Try one trigger just after the kick. |
| Rotor Stack | 24–36 | A full beat of comb-filtered movement. |
| Pressure Gate | 36–55 | Velocities 40/56/72/87 give one sixteenth, 97/107 give two, 116/125 give three. |
| Downforce | 24–36 | Velocities 49, 76, 97, 119 give one to four sixteenths. |
| Carbide | 23–40 | Velocities 55, 84, 104, 120 move from muted to ringing. The fifth is in the sound. |
| Funeral Brass | 28–59 | Sustained low chords. See the steady and pulsing pairs below. |
| Siren Array | 51–79 | Detuned melodic line with a steady pitch center. |
| Smoke Strings | 47–79 | Slower entry. Hold one common tone through the chord change. |
| Ghost Engine | 28, 35, 40 | Velocities 66, 93, 117 give two, four, eight bars. |
| Floodplain | 24, 26, 28, 29, 33, 35 | Velocities 41, 66, 93, 117 give one, two, four, eight bars. |
| Burning Air | 60 | Velocities 55, 76, 94, 117 give one, two, four, eight bars plus a tail. |
| Heat Bloom | 60 | Same choices. Start that many bars before the downbeat. |
| Static Surge | 58, 60 | Velocities 52, 74, 97, 122 give one, two, four, eight sixteenths. |
| Flyby | 60–63 | Four turbine passes. Align the closest approach, about 1.40, 0.58, 2.33 or 0.25 s after onset. |
| Halation | 57–81 | Select note length and beat phase below. Give its stereo echo room. |
| Fracture | 60–68 | Clicks on 60–61, motor cuts on 62–65, reverse scrapes on 66–67, tick scatter on 68. |
| Whiteout | 60–62 | Noise lasting 14, 17 or 12 beats. Try the darker 62 under a busy hook. |

For Fracture and Whiteout try velocities **44, 73, 98, 119** in order of increasing strength. The Whiteout tails last about 6.36, 7.73 and 5.45 seconds on keys 60, 61 and 62 respectively.

### Velocity can change the rhythm

The VD one-shots run at their recorded length. Shortening a piano-roll rectangle can leave the same four-beat sound and its echo playing through the next bar. Preserve the exact velocities of [locked edits](revisions.md#carry-a-velocity-switched-hook). Use the fader for level. A tempo change in Logic leaves these internal pulses at **132 BPM**. Use a steady take with live ducking or rebuild and remap for another tempo.

| Halation hold in quarter notes | On the beat | Half a beat late |
| --- | ---: | ---: |
| ½ | 28 | 42 |
| 1 | 56 | — |
| 1½ | 70 | 84 |
| 2 | 98 | — |
| 3 | 112 | — |
| 4 | 124 | — |

Trigger the same pitch halfway between quarter-note kicks at velocity 70 and then at 84. Listen to where the sound dips. Both last a beat and a half. Only 84 lines the dip up with the next kick from this starting point.

| Patch | Nominal beats | Steady velocities | Pulsing velocities |
| --- | --- | --- | --- |
| Siren Array and Smoke Strings | 1, 2, 3, 4, 6, 8 | 36, 59, 78, 94, 108, 123 | 40, 63, 82, 98, 112, 127 |
| Funeral Brass | 1, 2, 4, 8, 16 | 36, 65, 84, 104, 123 | 40, 69, 88, 108, 127 |

## Massive X and parallel effects

Cinder and Inferno start with **Agonic Drone** in Massive X. The [control sheet](../assets/audio-units/massive-x.tsv) includes both normalized values and the labels shown by the AU. Cinder has a short release, three unison voices and the second oscillator about an octave up. Inferno uses four voices, a fifth, a lower cutoff and a longer release. Both use a ±4 semitone bend range.

On a Mac with Massive X installed, load Agonic Drone and save a local `.aupreset` from Logic’s plug-in **Setting** menu. Supply that file and a new folder. The script reads the base you give it. Verify the base sound yourself, since a filename such as Init can be misleading.

```sh
xcrun swift scripts/build_massive.swift "$HOME/Music/Agonic Drone.aupreset" "$HOME/Music/VD Massive"
```

The [builder](../scripts/build_massive.swift) runs offline, checks 26 named controls, plays a note and reloads each result. Tested with Massive X AU 1.7.1. If the version or control names differ, use the display values manually. Reopen both patches in Logic and [check their sound](logic-checks.md#massive-x-and-other-audio-units). The base preset and plug-in stay on your Mac.

- **Parallel drive.** Load [VD Scream Parallel](../assets/audio-units/VD%20Scream%20Parallel.aupreset) in the **Cure Audio Scream** effect on a separate aux. The preset is fully wet. Start with the return down. Send the moving midrange through a 114 Hz high-pass, then Scream, then a 170 Hz–7.06 kHz band. Bring it up behind the dry attack. Keep the sub out and duck the return on kicks.
- **Stereo delay.** Try a filtered tap three sixteenths late, about 341 ms at 132 BPM. Answer on the opposite side at six. Use progressively quieter taps at 9, 12, 15 and 19 sixteenths only where there is space.
- **Rooms.** Try [Steel Room and Choir Vault](patches.md#convolution-impulses) on separate sends. Print just the wet audio and document the source tracks and gain. When a voice comes out, [trace its reflections](session-delivery.md#clear-a-section-without-erasing-the-room) too.
