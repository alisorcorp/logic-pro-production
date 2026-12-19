# Sound and playback checks

## Matching a recording

For isolating parts, synthetic replacements and sound design, use [Rebuilding a reference](recreation.md). The checks below cover transfer into Logic and verification of what plays.

### MIDI import

Compare note starts, pitches, velocities, durations and bends by track and absolute tick. Account for different ticks per quarter. A reader that stops at the first wheel event can report missing notes on a perfectly playable lead. If counts disagree, inspect the mixed event stream, including controller resets near region ends. Simultaneous chord tones may appear in another order. Preserve the order of note-offs, retriggers and bends that affect the same attack.

For a selected phrase or a repeated return, use the [MIDI comparison](revisions.md#check-a-phrase-in-exported-midi). Preserve a same-tick note-off followed by a new attack when the player intended two strokes.

### Logic Sampler

- For a multisample bank, keep a table of the root, playable key span, velocity bounds, file and duration for every zone. Give samples distinct filenames across banks. Check that embedded references and the exported bank both resolve to the intended audio after a move or reopen.
- Test the actual MIDI pitch and velocity against the intended zones, including quiet hits and both sides of a switch. In a velocity-switched bank, use the fader or automation for level edits when changing velocity would select another articulation. Preserve intentional layers, round robins and key switches.
- Check one-shot versus gated playback, polyphony, retriggers and choke groups. An audible release can extend well beyond the note rectangle. Solo fast repeats and listen for the previous tail underneath.

For the bundled collections, [render the mapped velocities offline](patches.md#check-the-actual-triggers) to catch the right note playing a different sample. Then check the session itself for MIDI processing.

For a single-layer map, run [check_zones.py](../scripts/check_zones.py) with Python 3 and `mido`. Supply a named MIDI export and a CSV with inclusive MIDI numbers. The required headers are `Name`, `First note`, `Last note`, `Low velocity` and `High velocity`. Extra columns are allowed.

```csv
Name,Root note,First note,Last note,Low velocity,High velocity,File
Metal,46,46,48,1,79,Samples/Soft.wav
Metal,46,46,48,80,127,Samples/Hard.wav
```

```sh
python3 scripts/check_zones.py "All Parts.mid" "Sampler Zones.csv" --media-root "Bank"
python3 scripts/check_zones.py "Drums.mid" "Sampler Zones.csv" --track "Metal"
```

`Name` must match a unique MIDI track name exactly. With `--media-root`, the checker also verifies that each `File` resolves to a file under that directory. It lists unmapped MIDI tracks separately. Use repeatable `--track` for a subset. Exit 1 means played velocities hit gaps or multiple zones. Exit 2 means invalid input, unmatched selected names or missing media. Unused zones are allowed.

This checks the exported note-ons against the table. It cannot see region processing, channel filters, Sampler group conditions or the loaded patch. Verify native playback too.

When velocity selects a take, vowel, pitch envelope or articulation, use the fader or a verified expression control for a level change. A velocity trim can switch samples mid-phrase. Check the *effective* note and velocity after region processing. Test at both edges of every split, including repeated notes. Compare the exported Sampler instrument with the version embedded in the project. Check sample filenames, root keys, zone ends and resolved paths after moving or collecting files.

### Massive X and other Audio Units

For the [Cinder and Inferno edits](industrial.md#massive-x-and-parallel-effects), the base file was labeled Init while the instrument identified Agonic Drone. Verify the starting sound and parameter names. Enable unison and let the AU process audio before reading the voice-count control. A generic parameter tree can lag the AU. Save, load in a new instance, read back the values and compare the same MIDI test.

Check the instrument loads and makes sound from a cold start. Match bend range in the patch and MIDI, then test the first note, quick retriggers, held notes, overlaps and phrase boundaries. Save a named setting when portability matters. Audition the same short phrase before and after a fresh load.

**When several patches show one name**, distinguish the track header, Logic's preset menu and the name inside the synth. In a tested Massive X setup, loading A, then B, then B again made the Audio Unit report the previous name on the first load of B. Logic's Save As corrected the menu until reopening. This can happen with distinct sounds intact.

- Compare the synth's internal patch, oscillators, filters, envelopes, modulation, unison and bend range. Bounce the same MIDI through each instance, save, reopen and repeat. A matching label alone cannot prove correct recall.
- If the sound changed, reload the intended setting on a copy and recheck. If only the host label differs, keep the verified patch and use clear track and preset filenames. Document the discrepancy. Avoid rewriting plug-in internals or changing global defaults to fix a cosmetic label.

### Kontakt and sample libraries

Check the actual instrument and its samples load. A library listing or saved Audio Unit state alone cannot confirm that the library is available. Audition the intended register and dynamics, then reload the saved setting in a fresh instance. Test the decay with the instrument's internal effects and session sends together. A long internal hall can mask the final echo.

For orchestral work, [the patch guide](patches.md) gives tested Tokyo, Pocket Strings, Conflux and Olympus settings. When a new layer seems out of tune, compare dry single notes against a steady pitch in the intended register. Mute the animator, pitch modulation, internal delay and external returns in turn. Check the sample and wavetable separately. A second pitch can be built into a patch. Choose a different sound if the extra motion persists. Check controller assignments by holding one note and sweeping one controller at a time. Read the value back and listen. A plug-in control, a Logic fader and a MIDI CC can all affect the apparent volume.

Listen for performance variation across repeated passes, especially on evolving pads. Keep a fixed print of an approved take when recall matters. List the required plug-in and library for the editable project. A separate audio project can preserve playback without bundling third-party libraries.

## Diagnosing a session

| Symptom | What to check | What to change |
| --- | --- | --- |
| A lead drops notes | Solo the real patch. Inspect MIDI pitch, transposition, key switches, note lengths, overlaps, voice count, root keys and velocity coverage. | Correct mapping, allocation or note timing. Test both the extreme notes and the fast phrase. |
| The right MIDI plays the wrong take | Compare region Dynamics, Velocity Offset, Gate Time and track processing between a good region and a bad one. Follow the actual note velocity through the Sampler layers. | For a neutral import, use 100% Dynamics and zero velocity offset. Preserve musical overrides the user chose. Check repeated regions late in the song. |
| A phrase sounds like it restarts | Solo the outgoing notes. Compare playback across the join with the sample ending, MIDI note-off, region boundary, choke groups and automation. | If the recording contains decay, expose it with the zone end, release or one-shot behavior. If the sound itself cuts off, rebuild the missing tail from clean matching material and crossfade before the cut. |
| A crash disappears | Check whether the sample, note, group choke, audio region or bounce ends first. Check reverse swells and final printed returns separately. | Keep the transient. Use a natural longer cymbal decay or a smoothly fading diffuse continuation. Preserve deliberate chokes. Store the tail with the trigger when it should move with each note. |
| A low pad buzzes | Solo oscillators, noise, drive, unison and returns. Inspect sustained notes as well as attacks. | Remove the offending source first. If needed, filter that layer and match the original low notes by ear and level. Check several pitches for key tracking. |
| A bow sounds like repeated key presses | Mute short strokes, quiet doubles and the hall. Inspect common tones and per-note envelopes. | [Connect each voice](orchestration.md#one-bow-through-a-chord-change) and keep the phrase moving across the join. |
| A slide sounds like tape speeding up | Check pitch-wheel data, built-in legato bend, LFOs and the actual sample. | Compare a wheel-free handoff with the approved take. Keep deliberate scoops local to one voice. |
| The choir sounds sour | Check low, high and inner parts, the pitched diction and old printed reverb separately. | Correct the voicing, then rebuild the wet return. Check the same interval in its next context. |
| The stereo mix clips | Check unexpectedly loud velocity layers, doubled parts, stacked alternates, routing and gain before limiting. | Correct the cause and bounce again. Keep optional substitutes silent in the main mix and document how to audition them. |

**One project-generation pitfall.** In a tested Logic Pro 13.0.1 session, an external writer advanced a MIDI placement field with the bar number. Logic interpreted this as a change in region Dynamics. Some regions displayed 400% although the stored note velocities were correct. The first region played fine. When working with such a writer, compare a good native region and a later one, then verify the fix in Logic on a copy. Don't assume file offsets are stable across writers or versions. Avoid direct package edits while the project is open.

## Measuring bounces

Run [check_bounce.py](../scripts/check_bounce.py) from the skill directory with Python 3, NumPy, SciPy and SoundFile. It reads audio and prints measurements. It never drives Logic or writes files.

```sh
python3 scripts/check_bounce.py "Mix.wav" --at 14.222 --at 28.444
python3 scripts/check_bounce.py "Reopened.wav" --compare "First bounce.wav"
python3 scripts/check_bounce.py "Print.wav" --stems "Stems/"*.wav --at 32
python3 scripts/check_bounce.py "Bass.wav" --compare "Reference bass.wav" --band 20 120 --start 12 --end 32
```

Choose windows and bands from the music. A low-band measurement on the full mix includes both bass and kick. Solo them to check the bass sound itself.

- Use `--stems` with full-length, time-aligned files at the mix gain. Keep the mix itself out of the stem glob. The checker adds samples at unity without pan, alignment, normalization or resampling. It rejects duplicate input files and mismatched lengths, rates or channel counts. For a comparable render, see [Printing a companion project](session-delivery.md#printing-a-companion-project).
- With `--compare`, use files of the same sample rate and channel count. Find corresponding attacks near both ends before measuring. Use `--offset N` when the reference has N extra frames at the front, or a negative value when the bounce starts earlier in its own timeline with extra lead-in. The reference index equals the bounce index plus N. A constant offset cannot fix drift. Check unmatched intros and tails separately.
- Check the measured frame range. An exact match applies to the unfiltered samples in that interval. Filter state can differ if the files have different audio before that interval. When samples differ, inspect both the first unequal frame and the largest sample difference. Measurements are diagnostic. Successful execution does not mean two mixes match.
- Times are seconds in the first file. Each `--at` shows four 50 ms RMS windows before the join and eight after. An unexpected step is a listening cue. Check the isolated stem if a new attack masks the problem. A sudden stop can be intentional.
- Full-scale counts cover individual channel samples. They flag possible clipping. The 4× oversampled peak is an estimate. For final loudness and true peak, use an appropriate meter. A quiet export can still contain distortion from an earlier stage.
- The optional band uses a sixth-order Butterworth bandpass applied identically to each file. Similarity is a normalized dot product. Difference RMS measures direct subtraction with no alignment or gain adjustment. Exact matches yield minus infinity. Dither, unison, free-running oscillators and reverbs can leave a residual. Inspect it before deciding to change anything.
