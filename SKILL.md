---
name: logic-pro-production
description: Build, recreate, revise or troubleshoot music in Logic Pro. Use for editable MIDI arrangements, reference matching, Logic Sampler or Massive X sound design, missing notes, abrupt releases, mix checks and native Logic bounces. Standalone lyrics, ABC transcription and music prompts are outside this workflow.
---

# Logic Pro production

Start with the requested deliverable. For a recreation, establish what needs to match. For an original, borrow only the requested qualities and write fresh material. For a revision, preserve the approved balance, arrangement and edits outside the requested change. An inspiration prompt can describe elements the user specifically excludes. Follow the exclusion, including speech and vocal tags when the user wants no vocals.

## Before arranging

- Work from the latest saved session and check for unsaved work in Logic. Keep a recoverable copy before substantial edits. Preserve the reference and unrelated sessions. If the user pauses, stop after any expressly requested final step.
- Listen across the intro, busiest section, breakdown and ending. Map the actual meter, tempo changes, tuning, pickups, first downbeat, breaks and decay. Verify the grid against early and late attacks. Track any difference between the file start and bar 1. Don't force a loose performance onto a fixed grid.
- For a close recreation, test the hardest phrase early. Compare at matched loudness and listen to the difference. For bass, drums, sampling and synth patches, use [Sound and playback checks](references/logic-checks.md#matching-a-recording).
- For a timestamped revision, locate it by ear and on the ruler. Check whether the user is reading musical time, elapsed time or timecode. Include the preceding notes and the next phrase in the audition.

## Building an editable session

- Give independently editable parts their own named tracks. Keep MIDI, bends and automation editable where requested. Name regions by musical role and section. A printed effect return is fine when useful. Identify it clearly.
- Load and test the actual patch. Check the lowest, highest, quietest and overlapping notes against the instrument's playable range and velocity zones. Use MIDI note numbers to resolve octave-label differences. Don't transpose the whole melody on a guess.
- Let musical tails overlap section boundaries unless the arrangement calls for a choke. Listen through the join with cycle off. Solo the outgoing part if the next downbeat masks a cut. Check cymbals, pads, delays and the last chord individually.
- For a bad transition, a buzzy low layer, or notes that change after import, use [the symptom guide](references/logic-checks.md#diagnosing-a-session). Fix the responsible track before touching the stereo bus.
- Don't paste another song's tempo, key, instrument choices, cutoffs, mastering levels, or vocal policy into this one. Keep samples and patches specific to the current project unless the user requests reuse.

## Verify the saved result

1. For a Logic delivery, confirm the intended project is active and playback is stopped before changing it. Check the patch names, routing, faders, mutes, cycle, start and end. Give the longest intended release room. Avoid changing hardware, monitoring or global preferences to solve a project problem.
2. Bounce in Logic with the intended range, project sample rate, stereo routing and normalization off for diagnosis. Compare the dry mix or stems at equivalent gain. A master may intentionally be louder. If the result differs, export isolated tracks and check the first point of divergence.
3. Listen to every reported problem spot in context. For a full arrangement, audition the whole render, including repeated passages, sparse bars and the final decay. Check for unwanted vocals, missing notes, abrupt cutoffs and clipping. Use the [read-only bounce checker](references/logic-checks.md#measuring-bounces) to locate suspicious changes.
4. For a new or substantially rebuilt session, save, reopen and bounce again when feasible. Confirm the sounds, region playback, labels and media survive reload. Check for temporary paths and missing assets. Don't claim native verification from MIDI inspection, a parsed project, or an external render. If Logic is unavailable, finish the independent work and say what remains unverified.
5. Update the deliverables affected by the edit. If providing a printed fallback, keep separate aligned tracks and compare their sum with the same unmastered mix. If supplying a listening master, state any intentional start offset. Leave the intended session stopped and ready to audition. Report what changed, what was actually checked, and any remaining limits.
