# Rebuilding a reference

## Keep two timelines straight

Find the first musical downbeat in the decoded recording. Keep pickups. If the file has extra silence, decide whether it belongs in the session or only in the listening copy. For a steady tempo, with bar 1 at session time zero, use

```text
seconds per bar = 60 / quarter-note BPM × numerator × 4 / denominator
file time = downbeat offset + (Logic bar − 1) × seconds per bar + time within bar
frame = round(file time × sample rate)
```

For tempo or meter changes, integrate each segment up to the event. Round absolute event positions once to avoid cumulative drift. Measure the delay introduced by decoding, resampling or separation against the original attacks. Applying the source offset again to stems that already start at bar 1 shifts every hit.

**Triple meter example.** In 3/4 at 150 quarter notes per minute, each bar lasts 1.2 seconds. At 960 PPQ and 48 kHz that is 2,880 ticks or 57,600 frames per bar, with 20 frames per tick. A file with 0.36 seconds of lead-in has 17,280 extra frames. Bar 56 begins at 1:06.000 in the session and 1:06.360 in the file. Bar 58 begins at 1:08.400 and 1:08.760 respectively. Check the time signature in both the MIDI and the reopened Logic project. An export dialog using a different meter can display a plausible but wrong bar count. Verify the actual start and end in frames.

Audition a short loop of the most exposed gesture with the preceding pickup and following gap. Compare the reference, reconstruction and difference at matched gain. Keep the first approved take and record the bar range and any listening gain. Recheck it after adding returns, doubles and mastering.

## Recover the instrumental parts

- Use separation to locate elements. Check each estimate against the original stereo, center and sides. A snare crack can migrate to the vocal estimate, and a whispered consonant can remain in a hat or reverb.
- Align repeated phrases on their attacks. Compare the first and last beats as well as the body. A cleaner repeat can supply a missing attack, cymbal or pitched fragment. Match pitch, envelope, phase and room tail before swapping. Preserve fills and changed endings.
- Where sampling fits the request, isolate clean hits or individual note articulations. Solo the full sample through its release. Trim clicks with short fades and preserve transient edges. If a glide, duck or echo is baked in, hear it before adding another. For synth-only work, measure the motion and rebuild it with fresh oscillators, envelopes and effects.
- Mark which elements are synthesized, sampled from the recording or printed from the arrangement. Keep analysis stems and the reference out of the playback path.

If the user rules out sampling after an early test, remove source-derived sounds from the delivery and replace their printed tails too. Check the final audio paths. A muted guide bundled in a project is still a copy of the recording. For orchestral phrasing and synthetic diction, see [Orchestration by ear](orchestration.md).

## Build sound in layers

**Kick and bass.** Identify the kick transient, pitch drop and decay separately from the sustained bass. Track the fundamental, octave changes, slides, note ends, retriggers and gain dips. Compare solo, together and in mono at the busiest collision. Check attack polarity and whether the oscillator restarts or runs freely. For clean lows with an aggressive edge, try a separate sub and a filtered drive layer. Mute each in turn to catch doubled fundamentals or buzz.

**Bending lead.** Trace the center pitch, scoops, vibrato depth and rate through the whole phrase. Put the anchor notes in MIDI. Match the patch's bend range to the encoded wheel data, set the starting bend before the note and reset it after the last affected note. Check retriggers and region starts for stale bend values. A shared pitch wheel also bends overlapping notes on that channel. Separate independent lines when needed.

For a gritty saw, audition the dry voice first, then vary detuning, unison, filtering, drive and attack. Add a separate band-limited stereo reflection if the reference widens above the core pitch. Compare the same two bars dry, layered and in the mix. A moving effect can make a static patch sound like a different melody.

**Synthetic calls.** When requested as a substitute, measure the timing, length, pitch contour, resonant bands and stereo decay of several calls. Start with detuned pulses or harmonic clusters, a short noise attack and moving formant filters. Shape the attack, pitch rise or fall and damped echo. Vary repeated hits slightly. Use fresh carriers and noise, and keep this part on a single muteable track. Listen with it muted for human syllables, breaths and delayed words in other parts. Preserve intentional empty space.

**Pads and transitions.** Check whether a repeated lift is a reverse cymbal, a rising chord or both. Separate their triggers and align the crest to the cutoff. One occurrence may keep only the pitched layer. On the breakdown and outro, follow each sustained octave and upper echo to its own end. Check the patch's built-in delay and reverb against the return before increasing release. Preserve sudden stops that are part of the groove.
