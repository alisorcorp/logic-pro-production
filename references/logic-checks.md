# Sound and playback checks

## Matching a recording

**Bass and kick.** Loop a representative phrase with a slide, a held note and a kick collision. Mark the start time, fundamental, pitch path, sustain, note ends, retriggers and gain dips. Separate the kick transient from the pitched body. Compare the bass alone, the kick alone and the pair together. Check mono compatibility, attack polarity and timing. A low-band statistic on the full mix includes the kick. It cannot prove the isolated 808 is identical.

**Samples and synthesis.** For sample-based work, favor clean instrumental passages. Check tails for voices, tags and stray transients, especially after separation. If the source already contains a pitch glide, duck or attack, listen before adding a second one. When the brief calls for synth-only work, recreate the envelopes and motion in the instrument. Distinguish source-derived notes, synthesized layers and printed audio in the handoff.

**Massive X or another synth.** Verify the actual Audio Unit is available. Set the pitch-bend range in the patch to match the MIDI data and reset the bend before unrelated notes. Test the first note from a cold start and listen for phase behavior, voice stealing and retrigger differences. Save the patch when portability matters. A preset name in the channel strip can change on reload. Audition the sound.

## Diagnosing a session

| Symptom | What to check | What to change |
| --- | --- | --- |
| A lead drops notes | Solo the real patch. Inspect MIDI pitch, transposition, key switches, note lengths, overlaps, voice count, root keys and velocity coverage. | Correct mapping, allocation or note timing. Test both the extreme notes and the fast phrase. |
| The right MIDI plays the wrong take | Compare region Dynamics, Velocity Offset, Gate Time and track processing between a good region and a bad one. Follow the actual note velocity through the Sampler layers. | For a neutral import, use 100% Dynamics and zero velocity offset. Preserve musical overrides the user chose. Check repeated regions late in the song. |
| A phrase sounds like it restarts | Solo the outgoing notes. Compare playback across the join with the sample ending, MIDI note-off, region boundary, choke groups and automation. | If the recording contains decay, expose it with the zone end, release or one-shot behavior. If the sound itself cuts off, rebuild the missing tail from clean matching material and crossfade before the cut. |
| A crash disappears | Check whether the sample, note, group choke, audio region or bounce ends first. Check reverse swells and final printed returns separately. | Keep the transient. Use a natural longer cymbal decay or a smoothly fading diffuse continuation. Preserve deliberate chokes. Store the tail with the trigger when it should move with each note. |
| A low pad buzzes | Solo oscillators, noise, drive, unison and returns. Inspect sustained notes as well as attacks. | Remove the offending source first. If needed, filter that layer and match the original low notes by ear and level. Check several pitches for key tracking. |
| The stereo mix clips | Check unexpectedly loud velocity layers, doubled parts, stacked alternates, routing and gain before limiting. | Correct the cause and bounce again. Keep optional substitutes silent in the main mix and document how to audition them. |

**One project-generation pitfall.** In a tested Logic Pro 13.0.1 session, an external writer advanced a MIDI placement field with the bar number. Logic interpreted this as a change in region Dynamics. Some regions displayed 400% although the stored note velocities were correct. The first region played fine. When working with such a writer, compare a good native region and a later one, then verify the fix in Logic on a copy. Don't assume file offsets are stable across writers or versions. Avoid direct package edits while the project is open.

## Measuring bounces

Run [check_bounce.py](../scripts/check_bounce.py) from the skill directory with Python 3, NumPy, SciPy and SoundFile. It reads audio and prints measurements. It never drives Logic or writes files.

```sh
python3 scripts/check_bounce.py "Mix.wav" --at 14.222 --at 28.444
python3 scripts/check_bounce.py "Reopened.wav" --compare "First bounce.wav"
python3 scripts/check_bounce.py "Bass.wav" --compare "Reference bass.wav" --band 20 120 --start 12 --end 32
```

The numbers above illustrate command syntax. Choose windows and frequency bands from the music. For constant tempo, a bar lasts `60 / BPM × numerator × 4 / denominator` seconds when BPM counts quarters. For a variable tempo, use the project's tempo map.

- Compare files of the same sample rate and channel count. Find corresponding attacks near both ends before measuring. Use `--offset N` when the reference has N extra frames at the front, or a negative value when the bounce starts earlier in its own timeline with extra lead-in. The reference index equals the bounce index plus N. A constant offset cannot fix drift. Check unmatched intros and tails separately.
- Times are seconds in the first file. Each `--at` shows four 50 ms RMS windows before the join and eight after. An unexpected step is a listening cue. Check the isolated stem if a new attack masks the problem. A sudden stop can be intentional.
- Full-scale counts cover individual channel samples. They flag possible clipping. The 4× oversampled peak is an estimate. For final loudness and true peak, use an appropriate meter. A quiet export can still contain distortion from an earlier stage.
- The optional band uses a sixth-order Butterworth bandpass applied identically to each file. Similarity is a normalized dot product. Difference RMS measures direct subtraction with no alignment or gain adjustment. Exact matches yield minus infinity. Dither, unison, free-running oscillators and reverbs can leave a residual. Inspect it before deciding to change anything.
