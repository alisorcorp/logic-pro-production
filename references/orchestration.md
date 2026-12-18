# Orchestration by ear

Start with a dry, exposed phrase. Keep the preceding note, the release and the next entrance. Listen again with bass, countermelody and room. The numbers below come from a 150 BPM waltz in D minor. Adjust them to the player, register and tempo in front of you.

## Settle the notes before the texture

When the user prefers “the second one,” preserve that actual audition and label it. Record the pitch names, MIDI numbers, onsets, durations, articulation and any listening gain. An accidental in a later message may refer to a different position. Use the last confirmed correction and keep the accepted timing wherever possible. If two pitches remain plausible, compare just those two, with identical envelopes and level.

- Check the isolated line against the bass, the quiet desks and both statements of the phrase. Follow a candidate fundamental through several harmonics. A strong second harmonic alone cannot establish an octave double.
- Separate *when a note starts* from *how long its attack takes*. To bring a returning note forward, shorten the lead-in and move that entrance. Leave the rest of the phrase anchored. To round off a held note, extend its fade-in without shifting the whole line.
- In the waltz, the returning note came roughly a quarter second earlier. The penultimate note lasted about 1.3 s. The held C at MIDI 72 faded up over about 840 ms. A separate C at 84 entered about 580 ms later, well below the main line. Mute the upper note to check whether it adds air or sounds like a second tune.
- Trace the correction through the other desks, harmonic layer, next statement and printed reflections. Preserve a distinct harmony where it belongs. Restore the full mix after auditioning a solo.

## One bow through a chord change

A request to “slide” can describe the absence of a second attack. Listen for a continuous pitch sweep before drawing any bend. Start by making a single bow stroke audible through the change.

1. Split the chord into lines. Tie common pitches and keep the bass motion independent. Put independently moving desks on separate instances when they need different expression curves.
2. Hold the old note into the next attack. Start near 80–200 ms of overlap for slow sustained lines. Shorten it for a close dissonance, a quick passage or a patch that speaks immediately. Stagger changes slightly across the desks. Avoid a repeated note-on of the same key while its old note-off is pending.
3. Play through with a single expression arc. A CC on one MIDI channel affects every sounding note on it. For separate fades use independent channels, audio envelopes or Sampler layers. Verify the patch actually responds. On the [Pocket Strings settings](patches.md#pocket-strings), CC1 shapes timbre and CC11 controls expression.
4. For independent sampled takes, try a 270 ms crossfade. With progress `t` from 0 to 1, use `cos(πt/2)` on the outgoing take and `sin(πt/2)` on the incoming take. Match the sustained levels first. Closely related signals can get louder or cancel in mono. Adjust the curves by ear and check the sum.
5. If it sounds like a record changing speed, audition without wheel automation. Check the sampler audio, tuned delays, pitch LFO, legato transition and the instrument's own Bend control. Even a MIDI track with no bends can whine. Reserve audible portamento for a line that really has it.

**If a swell dips in the middle**, solo the long notes and listen through the first change with the room muted. Hold or increase the combined level until one intended crest. Avoid resetting CC11, restarting a synchronized shape or letting both articulations decay at the join. Compare short RMS windows on the stem and in mono. If the end collapses, sustain the underlying voices through the melody's release and let the hall decay afterward.

**If short notes arrive late**, shorten their attack first. If the pulse still lacks contact, pair a Short articulation with a quiet, separately editable bow transient. One useful offset was about 14 ms after the cello. Move both tracks together when the rhythm changes. Back down the transient at exposed entrances or where it makes a second click.

## Vowels that pass between sections

Use [Olympus in Kontakt](patches.md#olympus-micro-choir) for the sustained voices when available. Keep the exposed soprano line, inner women, low voices, short ensemble accents and synthetic diction separately muteable. With another library, audition the real note range, legato behavior and one transition before assigning the parts. A full ensemble patch may change register or internal voicing across one key.

- **Connection.** Try overlaps around 125 ms for the lead, 80 ms for the inner part and 40 ms for the lowest voice. Shorten them across a semitone. Let each voice breathe before a new syllable. Check the sound of the second note when starting playback mid-phrase. Use a continuous level curve across the handoff. The tested Kontakt instruments followed CC7.
- **Tuning.** Play the bass and one choir line at a time through the suspect interval. Check octave jumps, a suspended note from the previous chord, a long release, the pitched part of diction and the old hall print. Compare the corresponding repeat. Fix the note or release before adding depth.
- **Room.** For a dry gap between correctly tuned vowels, try a quiet, diffuse send from the sustained voices only. One version filtered it to 330–4,300 Hz, spread early reflections around 63, 134, 210 and 320 ms with slightly different left and right times, and used no feedback. Start near 21 dB below the choir. Fade the send across rests. If any syllable repeats distinctly, reduce the return or increase diffusion.
- **Diction.** For wordless syllables, place a short breath ahead of the vowel with a small, pitched formant cluster. Tune it with the actual line. Use the bundled Choir Diction patch for this texture. Leave the part out when the brief excludes voice-like sounds.

## Flute, percussion and the rise

A quiet flute can be a timbre problem. Compare a level-matched phrase against the strings before turning it up. For a high line, try a real legato flute with a rounded core and a quiet octave underneath. For the lower solo, retain more of the flute's breath, add gentle second and third harmonics and let the vibrato grow over roughly 150 ms. Smooth only slow level changes. Vary the breath and release at phrase boundaries. Keep any scoop brief and local.

For a metallic backbeat, first mute the bright rim and long room. Build a hollow stick sound from a short noise strike, damped wooden resonances and close reflections. Add a lower shell separately for stronger beats and rolls. Match the perceived loudness in the arrangement. A quieter, shorter hit can leave more room for the strings.

For a twang before a crescendo, separate the plucks from the continuous rise. In the [bar 56 example](recreation.md#keep-two-timelines-straight), the picks accelerated into a bridge texture pulsing from about 9 to 14 Hz. The rise entered at file time 1:06.49 and its envelope crested near 1:08.47, just ahead of the next downbeat. Keep the individual attacks editable, let the rise decay beneath the new chord and listen through the first swell after it.

When revising a saved take, [check the unchanged material and wet return](session-delivery.md#preserving-a-local-edit) as well as the repaired line.
