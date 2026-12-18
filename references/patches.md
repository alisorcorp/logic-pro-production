# Orchestral patches

The collection has **21 original Logic Sampler instruments** and **eight Pocket Strings settings**. The Sampler sounds come from oscillators, filtered noise and synthesized rooms. They need no commercial libraries. The Pocket Strings settings need the installed instrument. The [Olympus settings](#olympus-micro-choir) and [Abbey Road chain](mastering.md) are recipes for plug-ins you own.

## Try two sounds

Run from the skill directory with `uv`. For the standard installation, start with `cd ~/.codex/skills/logic-pro-production`. The new folder you choose is where the samples will live. Use a fresh path each time.

```sh
uv run scripts/build_instruments.py "$HOME/Music/PM Strings" \
  --only "Wire Tremolo" --only "Tremolo Rise"
```

In Logic, create two stereo software instrument tracks with **Sampler**. Load the corresponding `.exs` instruments from the new folder. Play MIDI 62 on Wire Tremolo at a few velocities, then trigger MIDI 62 once on Tremolo Rise. Let it ring. The first is an individual pick. The second swells for about two seconds before trailing away.

## Build the collection

```sh
uv run scripts/build_instruments.py --list
bank="$HOME/Music/PM Orchestra"
uv run scripts/build_instruments.py "$bank"
uv run scripts/check_zones.py "$bank/Audition.mid" "$bank/Sampler Zones.csv" --media-root "$bank"
```

With Python 3.10+ instead of `uv`, use an environment with `numpy scipy soundfile mido` installed and replace `uv run` with `python3`. The full set needs about 400 MiB. The builder works outside Logic. It never opens a project or replaces an existing destination.

- Keep the `.exs` files and `Samples` together. The built maps contain **absolute sample paths**. Build in the final location. For a different Mac, rebuild there or collect the sampler audio in Logic and verify the collected copy. The `.exs.in` files in this repository are templates.
- `Audition.mid` plays one note per zone, bank by bank. Import its named regions onto the corresponding instrument tracks. The MIDI does not load the patches. Later tracks begin later on the timeline. The full check should report 429 unique zones, zero gaps and zero overlaps. Test the saved Logic instruments too.
- Use MIDI numbers to avoid octave naming differences. The sounds are one-shots with their own endings. Some velocities select a different attack, duration or consonant. Use the fader to change level while keeping the same take. Prefer the original root keys for natural timing. Moving away from a root in Sampler can change the length.

### What to play

The table gives mapped notes, including transposed zones. Commas indicate separate keys. [The zone table](../assets/sampler/voices.csv) has every root and inclusive velocity split.

| Instrument | MIDI notes | Try this |
| --- | --- | --- |
| Bow Contact | 30–91 | A quiet layer just behind short cello strokes. Keep it off sustained lines. |
| Bass Bows | 26–55 | Bowed low support. Try 38 or 45 under the cellos. |
| Glass Harmonics | 50–106 | A high shimmer with softer and brighter attacks. Start near 72–84. |
| Court Harp | 33–94 | Compare velocities 80 and 120 on 43 for softened and brighter plucks. |
| Wire Lute | 30–89 | A ringing double course. Original roots are 50, 57 and 62. |
| Wire Tremolo | 35–86 | Individual picks. Try 43, 57, 60, 62 and 67. Alternate velocities on 62. |
| Tremolo Rise | 62 | Place one onset about 1.98 s before the desired crest. |
| Silken Air | 35–90 | A slow pad. Check the previous chord's tail before stacking another. |
| Under Current | 18–49 | A low fundamental and strong second harmonic. Match its release to the bowed bass. |
| Choir Diction | 45–89 | Synthetic attacks for wordless vowels. On 65, velocities 80, 94, 105, 115 and 124 select L, H, D, V and S colors. |
| Deep Step | 36 | Velocities 1–107 select the shorter hit and 108–127 select the longer one. |
| Hollow Wood | 37 | A light, hollow backbeat. Try 75 and 115. |
| Wooden Snare | 38, 40 | Deeper accents on 38 and many levels for rolls on 40. |
| Frame Drums | 45, 47, 50, 54 | Low skin to high rim. Leave a little space around the downbeat. |
| Seed Shaker | 70 | Alternate takes with small velocity changes. |
| Silver Jingles | 54, 55 | Short and long bright accents. |
| Gran Cassa | 36, 38, 41 | Felt mallet strikes with a long resonant body. |
| Timpani | 38, 45, 50 | Vary the velocity across a roll and leave room for the last stroke. |
| Suspended Bronze | 49 | A long metallic wash. Preserve the tail across the next region. |
| Cymbal Swells | 55 | Velocities 80, 90, 99, 108, 117 and 125 give rises of about 1.5, 1.1, 0.6, 0.8, 0.7 and 0.4 s. |
| Distant Thunder | 32 | A low bloom with a long room tail. Check it against the sub in mono. |

To adapt a sound, start in [the synthesis functions](../scripts/_instruments.py) and [per-take settings](../assets/sampler/recipes.json). Each `stream` restores a deterministic noise generator so a single bank can be rendered independently. Keep sample lengths, filenames and zone maps in sync. Velocity variants can have different lengths. If you change length or mapping, update the Sampler zones and their end frames in Logic.

## Pocket Strings

Use **The Crow Hill Company Pocket Strings** Audio Unit. These [eight .aupreset files](../assets/pocket-strings) were tested with version 1.0.0. In Logic, insert the stereo instrument and load the matching Audio Unit setting from the plug-in header. If the setting browser needs a local folder, save a uniquely named test setting to locate the plug-in's user preset directory and copy the desired files there. Avoid overwriting existing settings. Confirm the active articulation and audition after reopening.

Start with one instance per independently phrased desk. The presets have expression at 100, bass octaves off, shape modulation off and internal reverb bypassed. CC1 controls timbre and CC11 expression. The last column shows the musical range used for each part in one arrangement. Test the playable limits on your installed version.

| Setting | Articulation | Timbre | X / Y | Volume | MIDI used |
| --- | --- | ---: | ---: | ---: | ---: |
| PM First Violins | Long | 94 | 4 / 99 | −0.1 dB | 67–79 |
| PM Second Violins | Long | 90 | 7 / 94 | −0.1 dB | 57–82 |
| PM Inner Strings | Long | 86 | 4 / 99 | −4.4 dB | 57–69 |
| PM Violas Divisi | Long | 87 | 7 / 94 | −4.4 dB | 58–86 |
| PM Cello Cantabile | Long | 93 | 4 / 99 | −1.8 dB | 36–62 |
| PM Cellos Divisi | Long | 86 | 7 / 94 | −1.8 dB | 38–63 |
| PM Cello Spiccato | Short | 100 | 10 / 92 | −2.1 dB | 36–77 |
| PM Pizzicato | Pluck | 100 | 7 / 94 | −5.2 dB | 50–67 |

## Olympus Micro Choir

In **Kontakt 8**, load the named Soundiron **Olympus Micro** instruments separately. These settings are starting points from the instrument readouts. Values are percentages, with each pair in layer order. Leave the sustained releases at 100% to start, center both layers and use zero offset. Check room buildup in the actual arrangement.

| Role and instrument | Sounds | Swell | Attack | Relative volume | Blend |
| --- | --- | --- | --- | --- | --- |
| Soprano · 06 Divisi Women Legato | Ah / Oo | 54 / 48 | 3 / 3 | 63 / 72 | 15 |
| Inner voices · 05 Divisi Women | Oo / Ah | 52 / 60 | 4 / 4 | 74 / 62 | 44 |
| Bass and tenor · 03 Divisi Men | Oo / Ah | 47 / 51 | 2 / 3 | 65 / 70 | 58 |

For the soprano, enable both legato layers. Try speed 34%, bend 0%, range 18 semitones and vibrato depth 22% at 63% speed. Keep a single moving line on the legato instance. Use the regular divisi patches for independent harmony. Put short marcato calls on **01 Full Ensemble** with a separate envelope. Test CC7 on a held vowel, then [connect the sections by ear](orchestration.md#vowels-that-pass-between-sections). Trigger Choir Diction only on the vowel entrances that need an articulated consonant.

## Chamber strings and flute

Use locally installed orchestral articulations for these layers. For chamber strings, try the soft and mezzo-forte layers of Logic's legato violins, violas and cellos. Let the two desks start at slightly different points and crossfade their notes independently under Pocket Strings. For flute, try Logic's **Flute Solo** legato articulation with the [high and low treatments](orchestration.md#flute-percussion-and-the-rise). If a library is missing, choose an available sustained patch with a similar range and verify its attack. Preserve an approved audio print when exact recall matters.

The collection ships no reference recording, project performance, Kontakt library content, Logic orchestral samples or Waves preset data.
