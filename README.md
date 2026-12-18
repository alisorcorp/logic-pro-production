# Logic Pro Production

This Codex skill grew out of an 808 that started playing the wrong samples at bar 25. The MIDI velocities looked fine in the piano roll, but the region’s Dynamics setting was at 400%.

Use it to [rebuild a track by ear](references/recreation.md), fix a part that plays differently after a save, or [print an editable arrangement as separate audio tracks](references/session-delivery.md).

## Try it

```sh
git clone https://github.com/alisorcorp/logic-pro-production.git ~/.codex/skills/logic-pro-production
```

Open a new Codex chat on your Mac and give it a project to work on.

> Use `$logic-pro-production` to find out why the crash cuts off at the chorus. Let it ring out and leave the rest of the mix alone.

Codex needs access to Logic Pro to edit a session. Two read-only Python tools also work outside Logic. The [bounce checker](references/logic-checks.md#measuring-bounces) compares a mix with another bounce or the sum of its stems. The [zone checker](references/logic-checks.md#logic-sampler) finds MIDI notes that trigger the wrong number of samples.
