# Logic session checks

## Opening and controlling Logic

- Before opening a generated project, verify that generation and copying succeeded. Check the resolved path is nonempty, points to the intended project and contains its project data. Stop the launch on a failed check. An empty argument can bring up a misleading file-open error.
- Confirm the active document by path, the transport is stopped and no unrelated dialog is waiting. Respect unsaved work. For scripted edits, address controls by role and label. Window positions, selection and menu availability can change when Logic loses focus. Reacquire the window after saves or layout changes. If a handle goes stale, check the saved result before repeating an action.
- Work on a closed copy when using an external writer. Verify the result in Logic before replacing a working version. Avoid changing audio hardware, monitoring or global preferences. Record and restore temporary export and bounce settings. Use unique output names and check the destination before confirming.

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

## Interpreting a difference

- **The printed take differs from its own sum.** Check range, trim, channel order, routing, pan, normalization, dither and quantization. Start at the first unequal frame, then inspect the largest residual. A tiny difference at the first sample can hide a later dropped attack.
- **Only the fresh live bounce differs.** Compare separate passes of the affected instrument. Check per-note attack time, level, fundamental, bend path, stereo width and decay. Free-running voices, modulation, random samples or one-sample shifts can leave an audible difference signal. A whole-song score can hide a missing quiet part. Listen to the actual takes.
- **The user wants a fixed sound.** Preserve an approved performance as aligned audio alongside editable parts. Keep duplicate versions from playing together. Explain which take the master uses, any lead-in and how the gain differs from the session.

Before saying “ready to play,” confirm the intended session is open, saved and stopped at its intended starting point with the expected mutes, solos and cycle state. Finish any foreground editing first.
