# Writing around a player's edit

## Find the musical decision

Open the exact **Edit** document the player names. Check its path, whether it has unsaved changes and whether it is being played. A saved file on disk can lag the piano roll. If necessary, capture a named copy or export with the user's latest changes before working on the next version. Compare the saved source again before switching projects. A changed playhead alone can change the file hash.

Compare the previous arrangement and the edit by **part**. Look for changed pitches, note-offs, overlapping notes, new pickups and extra drum hits, as well as altered track or region settings. Separate three kinds of instruction.

| What the player gives you | What to keep | Where to experiment |
| --- | --- | --- |
| A sketch to show the shape | Its characteristic intervals, rests and rhythmic emphasis | Try a shorter ending or vary the return. Save the original audition. |
| Locked notes and timing, dynamics left open | Every pitch, attack, release, gap, overlap and rearticulation | Shape velocity, dynamics and expression. Check velocity switching. |
| A hook on a velocity-switched one-shot | Exact velocities, note positions, releases, channel and phase against the kick | Use track gain for level. Change the supporting harmony or density. |
| An edited drum part to carry forward | The actual events and the samples they trigger | Change the bass envelope or supporting parts around the hits. |

Distinguish temporary audition mutes and solos from deliberate mix decisions. Preserve the source. A fresh version can restore the full arrangement when the user wants the other parts adapted. If an old tune survives at a later return, check whether the new phrase belongs there. Preserve distinct answers and endings.

## Keep the pickup and the release

Work in absolute ticks relative to a known musical origin. Import the **played events** with Logic's region offset, transpose, quantization, loops and velocity processing accounted for. Check the result against a fresh MIDI export. For each note store start, pitch, end, velocity and channel. Preserve the order of releases and retriggers on a shared key.

One nine-note cello pickup started **432 ticks before** the next downbeat at 960 PPQ. A region rule that looked back only 420 ticks split the phrase. Put the boundary before the first pickup and its controller preparation. Look for held notes on the other side of the boundary. If a safe cut is unavailable, keep the phrase together. Test playback from the previous bar and from the region itself.

In the same phrase, the first D ended on the tick the second D began. The second D was a new bow stroke. Release the first D before retriggering the next at that tick. Leave deliberate overlaps between *different* notes intact. A brief passing tone before the last sustained note needs enough room to speak. Check that note on the audio stem, including the instrument's transition time.

### Check a phrase in exported MIDI

Use [check_phrase.py](../scripts/check_phrase.py) from the skill directory. Compare the saved edit with both a fresh export of the new project and any MIDI files being delivered. The tool reads Standard MIDI files. Export the parts from the same project origin with the tempo track and leading silence intact.

```sh
uv run scripts/check_phrase.py "Edit.mid" "Revision.mid" \
  --track "Cello Cantabile" --span 28 64 --at 28 --at 204 --ignore-velocity
uv run scripts/check_phrase.py "Edit.mid" "Revision.mid" --track "Deep Step"
```

- Positions are **quarter notes from zero**. Fractions such as `57/2` are valid. In 4/4, bars 8 through 16 occupy `[28,64)`. The same window starts at 204 for bar 52. Moving it 44 bars shifts both ends of every note by 168,960 ticks at 960 PPQ. For a meter change, count actual quarters up to the boundary.
- The named track must be unique in each file. Without a span, the tool compares the whole part. With a span, every intersecting note counts, including notes sustained across either edge. The end is exclusive. Give the pickup some space. Each `--at` uses the same window length. Omit `--at` for an in-place correction.
- Pitch, onset, release, channel, attack velocity and local tempo are checked, even across different PPQs. Use `--ignore-velocity` only when dynamics are free. Use `--ignore-channel` only when the exporter remapped the same part. Missing and unexpected notes use positions relative to the selected start. Exit 1 reports a difference. Exit 2 indicates unusable input, including ambiguous overlapping notes on the same key and channel.
- This compares musical positions and the tempo **within** each window. Check elapsed file times, controller curves, bends, keyswitches, sustain pedal, starting state and audio separately. An earlier tempo change can move a passage in seconds. A MIDI match cannot prove the right sample played.

### Carry a velocity-switched hook

A player edited two adjacent eight-bar regions on [Halation](industrial.md#velocity-can-change-the-rhythm). At 132 BPM in 4/4, bars 41–56 span quarters `[160,224)`. The same statement at bars 105–120 starts at quarter 416. Copy both regions together. Add 256 quarters to **each endpoint** (245,760 ticks at 960 PPQ). Preserve the overlaps, gaps and exact velocity values. Remove the earlier tune where it would double the new one.

```sh
uv run scripts/check_phrase.py "Approved.mid" "All Parts.mid" \
  --track Halation --span 160 224 --at 160 --at 416
```

Both statements in this case contained 32 attacks. One three-beat note selected a **four-beat** take. The patch plays through its recorded duration, release and stereo echo. Shortening the trigger, normalizing velocities or cutting the print at the region boundary can all give misleading results. Check the current [zone map](logic-checks.md#logic-sampler) and solo each entrance through the next downbeat. Listen for the old answer in printed effects. When the user has made further edits in place, compare against the most recent saved or exported performance before reusing any cached MIDI.

## Let the arrangement respond

Build the quietest statement first. Make a second pass with just the bass and a third with the surrounding strings. If the onset disappears, hold back the nearest competing desk or thin its voicing. Recheck the short notes in the room. A stronger return can have exactly the same note lengths. In one test, a small increase in bow pressure and a B♭ to G bass change under a repeated D did more than another countermelody.

- **Too many keys being pressed.** Give the foreground one moving line. Tie common tones in the supporting parts and let a second desk enter inside a long note. Save a real rebow where the melody repeats a pitch. Try a single long controller arc across the bar line. See [the bow tests](orchestration.md#one-bow-through-a-chord-change).
- **Too sweet or theatrical.** Lower the melodic center and let tension come from the interval against a moving bass. Try letting a leading tone ring into silence before another instrument resolves it. Let a quiet piano recall the last two intervals. At the crest, stretch a fragment into a few long higher notes instead of doubling every onset an octave up.
- **A new color enters halfway through.** Let the plucked instrument answer an established rhythm. A rolled open interval, an isolated low string and a delayed mallet can carry more identity than a scale run. Try [the plucked strings](patches.md#atmospheres-and-plucked-strings) and [Conflux mallet settings](patches.md#conflux-and-soft-keys). At an exact midpoint check both the first MIDI attack and the first audible sample, including reverse layers and returns.
- **Loose drums, then a metronomic beat.** Lock the structural hits first. Get movement from rests, omitted downbeats and alternating frame drum tones. Remove a redundant kick before adding swing. Vary a shaker around an intact anchor. Compare the audible transient to the grid, since a late sample and a late MIDI note need different fixes.
- **An added kick disappears.** Preserve the hit. Try dipping only the sub a few dB, beginning just ahead of the transient and returning over about 200 ms. Compare soloed bass, kick plus bass and mono playback. Check the selected one-shot for existing gain dips before adding more.

If the user asks for the *same* percussion, compare the resolved sample content, root, zone gain and key/velocity split. A renamed file can contain the right sound. Two identically named kits can select different takes. Copy requested material into the new session, keep a source-to-copy list with checksums, then play the actual MIDI through the collected instrument.

## Listen to the revision

Reprint the affected reflections with the new notes. Bring back the approved room in a quiet overlap after the old notes have decayed. Audition the wet return, dry sum and full mix through the splice. An old melody in a printed hall can sound like an out-of-key live player. Keep a [matched comparison](mastering.md#make-a-listening-copy) that covers the entrance, the answer and the return. Mark which version plays first. Finish with [a saved-project playback check](session-delivery.md#final-transport-and-cleanup).
