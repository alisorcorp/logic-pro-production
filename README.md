# Logic Pro Production

This Codex skill grew out of an 808 that started playing the wrong samples at bar 25. The MIDI velocities looked fine in the piano roll, but the region’s Dynamics setting was at 400%.

Use it to build an editable arrangement in Logic Pro or track down a problem you can hear in a bounce.

## Try it

```sh
git clone https://github.com/alisorcorp/logic-pro-production.git ~/.codex/skills/logic-pro-production
```

Open a new Codex chat on your Mac and give it a project to work on.

> Use `$logic-pro-production` to find out why the crash cuts off at the chorus. Let it ring out and leave the rest of the mix alone.

Codex needs access to Logic Pro to edit a session. If you’ve already exported a WAV, the [Python bounce checker](references/logic-checks.md#measuring-bounces) can check levels and compare two mixes without opening Logic.
