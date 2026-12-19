# Logic Pro Production

This Codex skill grew out of an 808 that started playing the wrong samples at bar 25. The velocities looked fine in the piano roll. The region’s Dynamics setting was at 400%.

Use it to [rebuild a track by ear](references/recreation.md), [smooth a string or choir line](references/orchestration.md), or [arrange around a melody you played](references/revisions.md).

## Try it

```sh
git clone https://github.com/alisorcorp/logic-pro-production.git ~/.codex/skills/logic-pro-production
```

Open a new Codex chat on your Mac with access to Logic Pro.

> Use `$logic-pro-production` to bring my cello phrase back at 2:46. Keep my notes and timing. Let the bass change under the repeated note and save the high strings for the last swell.

## Try the sounds

[Build 28 Sampler instruments and four stereo impulses](references/patches.md) locally with `uv`. Start with a plucked string and a bowed glass rim.

```sh
cd ~/.codex/skills/logic-pro-production
uv run scripts/build_instruments.py "$HOME/Music/Pluck and Glass" \
  --only "Qanun - Dark Silk" --only "Bowed Glass"
```

Load the two `.exs` files in Logic Sampler. Roll MIDI notes 50 and 57 on the qanun, then let 62 bloom on the glass. Both sounds work without extra libraries. You can also [test the patches without opening Logic](references/patches.md#check-the-actual-triggers).

The skill also includes [eight Pocket Strings presets](assets/pocket-strings), a [MIDI phrase checker](references/revisions.md#check-a-phrase-in-exported-midi), and tools for [matching listening levels](references/mastering.md#make-a-listening-copy) and [checking a stem mix](references/session-delivery.md#printing-a-companion-project).
