---
name: logic-pro-production
description: Build, recreate, revise or troubleshoot music in Logic Pro. Use for editable arrangements, instrumental remakes, locked MIDI edits, industrial synthwave and darksynth, orchestral legato and choir, Sampler patches, Kontakt, Massive X, missing notes, cut releases, aligned stems, native bounces and mastering. Standalone lyrics, ABC transcription and music prompts are outside this workflow.
---

# Logic Pro production

Start with the requested result. For a recreation, identify the musical details that need to match. For an original, write fresh material using only the requested qualities. For revisions, preserve approved sounds, balances and edits outside the change.

Honor exclusions even when the inspiration prompt describes those elements. For instrumental requests, listen for spoken tags, breaths, chants and vocal delays. If the user later allows a synthetic substitute for one part, keep the other exclusions in force.

When the user rules out sampling the song, use it for analysis only. Rebuild every layer, including consonants, transitions and reverb. Distinguish permission to use installed sample libraries from a request for synthesis only. Keep a source note for each sound.

## Before arranging

- Identify the latest session and check the current Logic document, playback and unsaved work. Preserve the reference and unrelated sessions. Keep a recoverable copy before substantial edits. If the user pauses, stop after any expressly requested final step.
- Listen across the intro, busiest section, breakdown and ending. Map meter, tempo changes, tuning, pickups, breaks and decay. Check early and late attacks against the grid. Record the offset between file start and bar 1. Follow a loose performance with a tempo map when appropriate.
- For close matches, test the hardest phrase first. Include its entrance and release. Save a level-matched preview as a baseline if the user likes it. Use [Rebuilding a reference](references/recreation.md) for isolating parts, shaping bass and bent leads, synthetic calls, pads and transitions.
- For a timestamped revision, locate it by ear and on the ruler. Distinguish musical position, elapsed time and timecode. Include the preceding notes and next phrase.
- When given a sketch or player-edited MIDI, [write around the edit](references/revisions.md). Distinguish the locked notes, timing and drum changes from the parts open to interpretation. Check the pickup, note-offs and return in the saved arrangement.
- For a correction by ear, keep the approved example, write down the exact notes and timing, and change one variable per audition. Check the answer with neighboring parts and at every repeat before extending the edit.

## Build the session

- Give independently editable parts their own named tracks. Keep requested notes, bends and automation editable. Name regions by role and section. Mark section starts. Identify printed effects returns. Use the same names, order and colors for corresponding parts in companion projects.
- Verify the actual instrument and library load. Test the lowest, highest, quietest and overlapping notes. Resolve octave labels with MIDI numbers before considering transposition. Use [Sampler and plug-in checks](references/logic-checks.md#matching-a-recording) for velocity switches, pitch bends, preset names or recall problems.
- For string handoffs, repeated bow attacks, a swell that dips, choir tuning or a thin flute, use [Orchestration by ear](references/orchestration.md). Try phrasing and voice leading before adding a slide. The [patch guide](references/patches.md) covers the Sampler and impulse builders, Pocket Strings, Tokyo Scoring Strings Free, Olympus and Conflux.
- For darksynth, industrial bass, a thin lead, a second hook, snare pickups or washes at a drop, use [Industrial synthwave](references/industrial.md). Check whether velocity selects pulse phase or duration before editing dynamics. Keep rhythmic one-shots on their intended grid.
- Let musical tails overlap boundaries unless the arrangement calls for a choke. Listen through joins with cycle off and solo the outgoing part if the next attack masks a cut. Check cymbals, pads, delays and the final chord individually.
- Use [the symptom guide](references/logic-checks.md#diagnosing-a-session) to find the responsible track before touching the stereo bus. Choose the tempo, key, sounds, dynamics and vocal treatment for this song. Keep other projects’ samples and patches separate unless the user asks to reuse them.

For a targeted revision, trace doubles, automated controllers, printed reflections and companion audio. Preserve the approved take outside the repair. When [clearing a section](references/session-delivery.md#clear-a-section-without-erasing-the-room), check pickups from the next section and the playback state of the combined MIDI export. For Stereo Out settings, level-matched A/B clips or encoded peaks, follow [Mastering and playback checks](references/mastering.md).

## Verify and hand off

1. Confirm the intended project is active and stopped before making changes. Check names, routing, faders, mutes, solos, cycle, start and end. Allow room for the longest intended release. For scripted edits, colors or exports, follow [Logic session checks](references/session-delivery.md).
2. Bounce in Logic at project rate over a known range, with normalization off. Compare at equivalent gain. If a part differs, export isolated tracks and locate the first discrepancy. The [read-only bounce checker](references/logic-checks.md#measuring-bounces) compares two files or sums aligned stems.
3. Audition reported problems in context. For a full arrangement, listen through the whole render, including sparse sections, repeated hooks and final decay. Check for vocal leaks, missing notes, unwanted restarts and clipping.
4. For a new or substantially rebuilt session, save, reopen and bounce again when feasible. Verify sounds, regions, labels and media after reload. A parser, MIDI file or external instrument render alone cannot establish native playback. If Logic is unavailable, finish independent work and state what remains unverified.
5. Update all deliverables affected by the revision. Verify a printed fallback against its source tracks. Report what changed, what you verified, any intentional master gain or start offset, dependencies, source-derived material and remaining differences. Leave the intended project saved, stopped and ready to audition. Once the user takes over playback, leave Logic alone.
