# Logic session checks

## Opening and controlling Logic

- Before opening a generated project, verify that generation and copying succeeded. Check the resolved path is nonempty, points to the intended project and contains its project data. Stop the launch on a failed check. An empty argument can bring up a misleading file-open error.
- Confirm the active document by path, the transport is stopped and no unrelated dialog is waiting. Respect unsaved work. For scripted edits, address controls by role and label. Window positions, selection and menu availability can change when Logic loses focus. Reacquire the window after saves or layout changes. If a handle goes stale, check the saved result before repeating an action.
- Work on a closed copy when using an external writer. Verify the result in Logic before replacing a working version. Avoid changing audio hardware, monitoring or global preferences. Record and restore temporary export and bounce settings. Use unique output names and check the destination before confirming.

Read back plug-in names, bypass states and values after editing. An accessibility slider may move only one increment. Verify the number in the editor, close and reopen it, then check the saved state. Wait for a save or media copy to finish before issuing another command. Pause foreground control if the user starts working in Logic.

A save can briefly clear the edited flag while Logic is still collecting media or updating the overview. Wait for the target document to settle. Reacquire its path, edited state and progress dialogs. If a script timed out, inspect the destination for an already completed bounce before retrying. Resume from the first unverified operation. A bounce can be complete even when a later save failed. If someone else is editing, pause control.

## Preserving a local edit

For a sketch, locked performance or repeated melodic edit, [compare the MIDI first](revisions.md#check-a-phrase-in-exported-midi).

1. Mark the earliest pickup and latest affected decay, including sidechains, delays, automation and the shared hall. Keep an approved dry sum and a copy of the MIDI as a baseline.
2. Compare MIDI in absolute ticks, including note-offs, controller values, wheel resets, tempo and notes held across the boundary. Two identical later regions can start with different inherited state. Test both continuous playback and a start near the edit.
3. Reprint the affected tracks and the wet return with preroll and tail. Where possible, splice back to the approved take in a quiet, aligned section. A fresh pass through a randomized choir can change unrelated bars. On a printed hall, solo the return to check that the old notes are gone. For ongoing editing, mute the old return and feed a live hall instead.
4. Check the untouched range in a **clean** render against its original. For example, bar 28 at 150 BPM in 3/4 with a 0.36 s lead-in starts at 32.76 s. For two matching file origins, run the following from the skill folder.

```sh
python3 scripts/check_bounce.py "Revised.wav" --compare "Approved.wav" --start 32.76
```

A sample match can be expected when reusing the same audio at unity. Different live performances, dither or a master processor with memory can leave a residual. Compare the unchanged MIDI and listen to the join as well. Rebuild any listening excerpts, track maps and mastered files affected by the edit.

### Clear a section without erasing the room

Distinguish a section called **Return** from an effects return. “Turn off the women” calls for a reversible track mute. “No choir in Return” applies to all choir layers in that interval, including the muted part if it is later enabled. Start with the player's latest document. Preserve their faders, region deletions, controller edits and existing aux mutes.

1. Define the requested span as a half-open interval. In one 4/4 project at 132 BPM, bars 89–96 covered quarters `[352,384)`, from 2:40 to just before 2:54.54545…. Read the boundaries from the project when tempo or origin varies.
2. Inspect both neighbors. Two notes assigned to bar 97 actually began 202 and 58 ticks early at 960 PPQ. Moving the whole region would shift every later note. Trim just the pickups to the downbeat, retain their absolute releases, and rebase any region-relative events. Chase the last needed CC7 value onto the downbeat **before** the first note. Preserve the later curve. Check outgoing one-shots, held notes and pedal.
3. Solo each printed effect. Rebuild the wet path from the surviving sources with preroll. A shared room can still contain the old choir when its dry channel is muted. Preserve instrumental ambience. For a strict exclusion, check the isolated vocal contribution or the difference against a matching instrumental print. Silence on the entire shared aux would also remove wanted instruments. Check hidden media beyond trimmed edges, including the preceding region in the audio project.
4. Keep a muted part editable in Logic. If the combined MIDI must play like the mix, leave its named lane free of notes, controls, bends and program changes. Preserve the optional performance separately in a clearly labeled part file. Check playback when importing the combined file without Logic's mute settings.

Use the [phrase checker](../scripts/check_phrase.py) to test a deliberately empty MIDI passage and a whole muted lane.

```sh
uv run scripts/check_phrase.py "All Parts.mid" --track "Olympus Men" --expect-empty --span 352 384
uv run scripts/check_phrase.py "All Parts.mid" --track "Olympus Women" --expect-empty
```

A note crossing either edge counts. A release exactly at the start and an attack exactly at the end are outside the span. Other non-meta messages in the span also fail this strict check. A missing track is an input error. The tool checks explicit MIDI events. Verify inherited controller state, instrument tails and wet audio by listening from before the section and again at the following entry.

## Making the arrangement readable

Give musical families related colors and use an accent for a part the user may want to mute or audition. Keep track names informative without relying on color. Use section markers and region labels that distinguish repeated passages and alternate endings.

Check the **regions and track headers separately**. In a tested session, the color picker changed selected regions first. Selecting the intended track, coloring its regions, then clearing the region selection and applying the color again changed the header too. Verify the actual selection before each action, especially with multitrack selections. Keep the printed project in the same order.

On reload, inspect visible track names and markers. A generated session can display a preset name, section label or formatting text in place of a track name. Rename affected headers in Logic and check again after saving. Fit the arrangement to the window where useful. Preserve the user's existing view during a targeted repair.

## Printing a companion project

1. Make a diagnostic stereo bounce from the saved arrangement. Note the start, end, sample rate, tempo map, master processing and automation. Allow explicit space for releases. Keep normalization off. Avoid extending only some files with automatic tail capture.
2. Export one file per part from the same origin to the same end, including leading silence. Retain effects needed for the sound and decide where to print pan, gain, sends and automation. Print shared returns once. Keep sidechain triggers active. Avoid exporting a parent bus and summing its children into it again.
3. For a unity sum check, use stereo files with the intended pan and levels printed. Compare with an equivalent stereo bounce before nonlinear master processing. Bouncing each part through a limiter separately changes the sum. For mono or dry sources, reconstruct routing, pan law and gain in Logic first.
4. Keep the printed version independently playable. If trimming silence to make regions, place each at its original sample position. Preserve spill across boundaries and avoid adding fades to an already continuous join. Reopen the printed project and compare its bounce against the sum of the **same take**. Compare the live project separately.
5. Check the package for missing files, scratch paths and unused references. Verify that external libraries still load or document the dependency. When delivering reusable parts, pair MIDI files with their patches, keep the Sampler bank with its audio, and include the origin of any printed returns. A track map can list the role, first bar, key range, bend range and patch path.

### Check a large print

When the grid falls between samples, round each absolute position once. At 132 BPM and 48 kHz a quarter lasts 21,818.18… frames. Repeatedly adding 21,818 would put the end of 132 bars of 4/4 **96 frames early**. The correct end is 11,520,000 frames at a zero origin. Render test impulses near the start and end to check Logic's boundary rounding. Use the actual frame positions for trims and joins.

For one 88-bar, 4/4 session at 75 BPM, the end boundary was the start of bar 89. At 48 kHz this gave `88 × 4 × 60 / 75 × 48000 = 13,516,800` frames without a lead-in. Check the actual file header against the intended range. A ruler label or saved project length alone can mislead. Use the real tempo map when it varies.

In that session the 39 instruments and two printed rooms produced 41 stems. With both output inserts temporarily bypassed, **One File per Track** and **Extend File Length to Project End** kept the origins aligned. Verify the resulting files, then restore and check the previous bounce, export and insert states. A 32-bit float export loses a little precision when converted to 24-bit. Build the reference sum from the exact audio used in the companion. Reconstruct each trimmed region at its original sample position. Reopening that project and bouncing twice gave the same sum on every frame. Compare a new live render separately. Check short sections as well as the whole file.

## Interpreting a difference

- **The printed take differs from its own sum.** Check range, trim, channel order, routing, pan, normalization, dither and quantization. Start at the first unequal frame, then inspect the largest residual. A tiny difference at the first sample can hide a later dropped attack.
- **Only the fresh live bounce differs.** Compare separate passes of the affected instrument. Check per-note attack time, level, fundamental, bend path, stereo width and decay. Free-running voices, modulation, random samples or one-sample shifts can leave an audible difference signal. A whole-song score can hide a missing quiet part. Listen to the actual takes.
- **The user wants a fixed sound.** Preserve an approved performance as aligned audio alongside editable parts. Keep duplicate versions from playing together. Explain which take the master uses, any lead-in and how the gain differs from the session.

## Final transport and cleanup

Clear only temporary solos, mutes, cycle ranges, record enables and input monitoring. Restore the intended metronome state and save again after any change. Check for an accidentally soloed effects return. Restore the intended selection and playhead. Verify that the last chord and hall finish before the end marker. For a mastered delivery, [verify the chain](mastering.md) separately from the clean sum.

When asked to clear large backups, identify the working session and its companion by resolved path. Exclude both and their media, alternate takes the user wants, and any linked source a project still needs. Check dependencies before removing the identified backups. Never follow a directory symlink into another project.

For an authorized version cleanup, list the exact old items. The first version may share a parent folder with the survivor. Move just the old items aside on the same volume, retaining a way to restore them. Check for absolute paths and for files Logic may have followed to their new location. Reopen and bounce with those original locations unavailable. Compare with the approved bounce. Resolve any external media used by the survivor before deleting the isolated items. Verify the remaining projects and media again. Measure actual free space before and after. Logical file totals can overstate reclaimed space when files share storage.

Before saying “ready to play,” confirm the intended session is open, saved and stopped at its intended starting point with the expected mutes, solos and cycle state. Finish any foreground editing first.
