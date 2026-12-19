# Logic Pro Production

This Codex skill grew out of an 808 that started playing the wrong samples at bar 25. The velocities looked fine in the piano roll. The region’s Dynamics setting was at 400%.

Use it to [rebuild a track by ear](references/recreation.md), [smooth a string or choir line](references/orchestration.md), [arrange around a melody you played](references/revisions.md), or [build an industrial synthwave track](references/industrial.md).

## Try it

```sh
git clone https://github.com/alisorcorp/logic-pro-production.git ~/.codex/skills/logic-pro-production
```

Open a new Codex chat on your Mac with access to Logic Pro.

> Use `$logic-pro-production` to bring my cello phrase back at 2:46. Keep my notes and timing. Let the bass change under the repeated note and save the high strings for the last swell.

## Try the sounds

Hear nine Vesper Drive patches in an original eight-bar groove. Run this with [uv](https://docs.astral.sh/uv/) from the skill folder.

```sh
cd ~/.codex/skills/logic-pro-production
uv run scripts/build_instruments.py "$HOME/Music/Industrial Demo" --demo
```

Play `Groove.wav`. To change the riff, import `Groove.mid` at 132 BPM and load each matching `.exs` in Logic Sampler. Try velocities 70 and 84 on Halation. The pitch stays put, but the pulse shifts by half a beat.

The [full collection](references/patches.md) has 57 Sampler instruments and six stereo impulses. Use `--collection industrial` for [all 29 Vesper Drive sounds](references/industrial.md#play-the-instruments). They work without extra libraries. The [Massive X recipes and Scream preset](references/industrial.md#massive-x-and-parallel-effects) use the installed Audio Units.

The skill also includes [eight Pocket Strings presets](assets/pocket-strings), a [MIDI phrase checker](references/revisions.md#check-a-phrase-in-exported-midi), and tools for [matching listening levels](references/mastering.md#make-a-listening-copy) and [checking a stem mix](references/session-delivery.md#printing-a-companion-project).
