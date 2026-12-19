# Sampler instruments, rooms and presets

Build **57 Logic Sampler instruments** and [six stereo impulses](#convolution-impulses) locally. The default sounds use synthesis alone. The optional hybrid qanun uses locally supplied zither samples. The [eight Pocket Strings presets](#pocket-strings) need the installed Audio Unit. [Tokyo Scoring Strings](#tokyo-scoring-strings-free), [Conflux](#conflux-and-soft-keys), [Olympus](#olympus-micro-choir) and [Abbey Road](mastering.md) are settings for installed plug-ins.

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
bank="$HOME/Music/Logic Sampler Collection"
uv run scripts/build_instruments.py "$bank" --collection all
uv run scripts/check_zones.py "$bank/Audition.mid" "$bank/Sampler Zones.csv" --media-root "$bank"
```

With Python 3.10+ instead of `uv`, use an environment with `numpy scipy soundfile mido` installed and replace `uv run` with `python3`. Choose one collection, repeat `--only` with exact names from `--list`, or try [`--demo` for a short groove](industrial.md#play-the-instruments). The original orchestra remains the default.

| Collection | Instruments | WAV files | Zones | Approximate size |
| --- | ---: | ---: | ---: | ---: |
| `orchestra` (PM) | 21 | 429 | 429 | 397 MiB |
| `atmospheres` (NY) | 7 | 102 | 195 | 180 MiB |
| [`industrial` (VD)](industrial.md#play-the-instruments) | 29 | 2,044 | 2,044 | 1,164 MiB |
| `all` | 57 | 2,575 | 2,668 | 1,739 MiB |

The builder works outside Logic. It never opens a project or replaces an existing destination.

- Keep the `.exs` files and `Samples` together. The built maps contain **absolute sample paths**. Build in the final location. For a different Mac, rebuild there or collect the sampler audio in Logic and verify the collected copy. The `.exs.in` files in this repository are templates.
- `Audition.mid` plays one note per zone, bank by bank. Import its named regions onto the corresponding instrument tracks. The MIDI does not load the patches. Later tracks begin later on the timeline. With all three collections the check should report 2,668 unique zones, zero gaps and zero overlaps. The complete diagnostic takes about 126 minutes at 120 BPM because it leaves space between takes. For a quick audition, build a subset. Set your own **VD** groove to 132 BPM to line up its internal pulses. Test the saved Logic instruments too.
- Use MIDI numbers to avoid octave naming differences. The sounds are one-shots with their own endings. Some velocities select a different attack, duration or consonant. Use the fader to change level while keeping the same take. Prefer the original root keys for natural timing. Moving away from a root in Sampler can change the length.

### Check the actual triggers

On a Mac with Swift and the macOS SDK, use [check_sampler.swift](../scripts/check_sampler.swift) on a fresh bank from the builder. Use the same folder as above. The check runs offline through Apple's AVAudioUnitSampler. It leaves Logic and the system audio output alone.

```sh
xcrun swift -O scripts/check_sampler.swift "$bank" --edges
```

The checker loads each instrument in a separate process and resets the sampler before each trigger. In a shared test process some bass notes went silent after another instrument loaded. The same notes played correctly on a cold load. Test the complete stack in the intended host as well.

For each zone the checker plays the root key and compares up to the first three seconds of stereo audio with the expected WAV. The default uses the middle velocity. `--edges` also checks both velocity boundaries, giving 7,897 distinct test triggers for the full collection. An incorrect take can play at the right pitch. A waveform correlation below 0.98 flags that trigger for inspection. Exit 1 reports a mismatch. Exit 2 indicates an incomplete check, such as a missing file or silent trigger.

For repeated checks on large banks, compile once in a fresh temporary directory. This avoids compiling Swift again for each instrument.

```sh
work=$(mktemp -d) &&
  xcrun swiftc -O scripts/check_sampler.swift -o "$work/check_sampler" &&
  "$work/check_sampler" "$bank" --edges
```

This check ignores overall gain. Similar attacks can pass even when tails differ. Verify gain, transposed keys, note-offs, full tails and the actual MIDI in Logic after saving and reopening. Use [the zone checker](logic-checks.md#logic-sampler) for MIDI coverage.

### Orchestra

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

### Atmospheres and plucked strings

To hear the contrast, use `--only "Qanun - Dark Silk" --only "Bowed Glass"`. Roll the pluck from 50 to 57 and wait for the glass to bloom on 62. The [NY zone table](../assets/atmospheres/voices.csv) shows which velocities reuse a take at another gain and which switch sounds. Several zones can point to one WAV. Keep their individual level settings.

| Instrument | MIDI notes | Try this |
| --- | --- | --- |
| Qanun - Dark Silk | 40–82 | Three closely spaced plucks, a muted bridge and quiet octave resonances. On 50, velocity 90 gives about 1.6 seconds, while 84 gives about 5.5. |
| Dusk Current | 26–68 | Four detuned voices with a moving noise band. Start on 38, 43 or 45. The two-beat pulse is baked in at 75 BPM at each root. |
| Vesper Air | 31–91 | Five drifting voices. Try 50 and 57 underneath a single moving cello, then let 62 enter quietly. |
| Lantern Pulse | 32–76 | A rounded electronic pulse. Try velocities 55 and 120 on 38. Leave a gap where the hand drum answers. |
| Bowed Glass | 50–97 | A slowly ringing rim. On 55, alternate velocities 80 and 90 for two different attacks at the same zone gain. |
| Wind over Stone | 48–50, 60–61 | Keys 48–50 give 12.2 s of moving air. Keys 60–61 give 5.3 s swells. Start a swell about three seconds before a change. |
| Undertow | 18–48 | Centered bass with a second harmonic. Try 26 at velocity 100 for a long bed. Velocities 105–109 on this root have four kick dips printed in. Choose a steady take when writing your own ducking. |

The default qanun models all three strings. To reproduce the hybrid variant, point the builder to your local **Alchemy Zither** folder with the original mono `Zither F1.wav`, `Zither F2.wav` and `Zither C3.wav`. Two strings use these sources and the third stays synthetic. The builder reads the chosen files locally. No automatic library scan runs. The recipe expects the tuning of those specific samples.

```sh
uv run scripts/build_instruments.py "$HOME/Music/Hybrid Qanun" \
  --only "Qanun - Dark Silk" --zither-dir "/path/to/Zither"
```

Keep the room quiet during pitch checks. The octave pair and fifth can be louder than the fundamental late in a pluck. Compare the first stable part of the note and its tail separately. For changes to the synthesis, see [the NY voices](../scripts/_atmospheres.py) and [take settings](../assets/atmospheres/recipes.json).

### Industrial synthwave

See [the VD playing guide](industrial.md#play-the-instruments) for the 29 instruments, exact note ranges and [velocity choices](industrial.md#velocity-can-change-the-rhythm). The [take recipes](../assets/industrial/recipes.json) select layers in the [synthesis code](../scripts/_industrial.py). A pulse and a steady hold share the same underlying oscillators. Some pulses were applied to a 24-bit render. Keep that conversion when matching the original.

For comparisons that depend on exact sample bytes, record the Python and library versions. This build reproduced all 2,044 industrial WAVs byte for byte on the original Apple silicon Mac. Another set of library versions changed individual 24-bit samples by up to two counts. Check your own results when moving machines.

```sh
uv run --python 3.13 --with numpy==2.2.6 --with scipy==1.16.3 --with soundfile==0.13.1 \
  scripts/build_instruments.py "$HOME/Music/Industrial Reference" --collection industrial
```

In one offline AVAudioUnitSampler test, a single ungrouped map went silent from zone **257** onward. Loading only the upper range brought the same WAV back. Putting the upper and lower keys in two groups within the same instrument restored the missing triggers. Funeral Brass, Siren Array and Smoke Strings use this layout. If the upper range drops out, test zones around the boundary and the last velocity on the highest note. Check Logic separately before diagnosing a host limit or changing pitch.

## Convolution impulses

```sh
uv run scripts/build_rooms.py "$HOME/Music/Logic Rooms"
```

Load a generated stereo WAV in a convolution reverb such as Space Designer on an aux. Start fully wet on that aux with the send low. Keep the stereo channels separate. The files already contain the reflection timing. Disable added predelay and automatic level changes for the first comparison. These are 48 kHz float impulse responses. They contain no musical performance, send automation or tempo delays.

| Impulse | File length | Starting point |
| --- | ---: | --- |
| PM Hall | 4.8 s | The combined low, bright and late responses of the waltz. Filter the send around 195–7,800 Hz. Keep kick and sub dry. |
| PM Vowel Reflections | 0.92 s | Four diffuse clusters per side. Feed just the held vowels through a 330–4,300 Hz filter. Start around 21 dB below the choir, then automate the send into the gaps. |
| NY String Hall | 6.7 s | Long bows first, less bass and short contact. Filter around 163–7,640 Hz. Let the return grow as the arrangement empties. |
| NY Cathedral | 6.7 s | The shorter decay for keys, plucks, voices and hand percussion. Try 147–8,150 Hz. Send very little kick and no sub. |
| VD Choir Vault | 5.35 s | Long room for low choir or synth chords. Predelay 42 ms, diffuse band 240 Hz–7.8 kHz. |
| VD Steel Room | 1.12 s | Short metal and snare reflections. Predelay 12 ms, diffuse band 707 Hz–11.5 kHz. |

The two VD impulses include the reflection timing. The original sends mixed in 22% of the opposite channel before convolution and ducked around the kick. Set those separately.

The two NY files have equal durations and different decays. For the long version the diffuse bands start 17 ms later and each decay time is multiplied by 1.27. For a closer match to the printed returns, mix a little of the opposite channel into each filtered send before convolution. The string, cathedral, orchestral and vowel sends used about 29%, 22%, 20% and 38% respectively, replacing that fraction of the direct channel. Recheck mono. The original pluck also had quiet, filtered taps around 0.60, 1.20 and 2.40 seconds at 75 BPM.

## Tokyo Scoring Strings Free

In Kontakt 8, try separate violin and cello instances for the exposed lines and the answers. These are settings read back from the saved Audio Units. Keep the instrument library installed. Match control names in the loaded instrument.

| Control | Tested starting point |
| --- | --- |
| Engine / Legato mode / Speed | Standard / Mono / Fast |
| Arco / Arco Use Legato | Both on |
| Vel → Legato Speed / Smart Attack / Con Sordina | All off |
| Vibrato / Dynamic Range | 39% / 100% |
| Arco Offset / Attack | 9.9 ms / 85.9 ms |
| Arco Release | About 429 ms for cello and 437 ms for violin |
| Arco / Legato Slur / Rebow / Release (Natural) volumes | +4.7 / +5.2 / +4.5 / +3.4 dB |

These are internal relative levels. Leave output headroom. Start a held note and test CC1 for dynamics, CC11 for expression and CC7 for overall level. Listen to the first attack and then the joined note. A [short timing trial](orchestration.md#calibrate-the-bow-before-writing-the-part) reveals more than the displayed attack. Keep simultaneous pitches on separate mono instances. Pocket Strings can sustain a common note under them.

## Conflux and soft keys

- **Hybrid Mallet** in Kontakt 8 / Conflux. Pair the Sin-Square wavetable with the Kalumba sample. Try Metal and Disturb at zero, Mellow 7%, Blend 38%, Delay 47%, Reverb about 41%, Animator off, FX1 off and FX3 modulation amount zero. Try an amp attack of 8.7 ms, sustain at 31% and release around 270 ms. Both the wavetable and sample were tuned down 0.15 semitone in this particular patch. The two LFO 1 pitch depths were zero. Begin at concert pitch and compare several notes against a held instrument before applying that correction.
- **Tinged Heart** in Conflux. Leave the animator off. Pair the Pulse Sweep wavetable with the Harp sample. Try Blend around 74%, pitch offsets at zero and a very small LFO 1 movement on the wavetable only. Keep it under the transitions. If it competes with the bowed pitch, remove the movement. Test a fresh load for unexpected notes, octave doubles and echoes.
- **Upright, resonance and reverse felt.** Use a locally installed soft upright. The tested Vintage Upright combined the BK, AK47 and SF24 sustain mics in roughly 56:36:22 proportions. Start near velocities 39–44, soften the first 10 ms, filter below 53 Hz and tuck a darker copy under the hammer. Put a softer sustain on its own track, filtered to 114–2,160 Hz and faded in over 740 ms. For the reverse layer, reverse a dry upright take, filter it to 74–1,720 Hz and place its crest just before the next entrance. Check the pitch against the **incoming** chord.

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
| Short calls · 01 Full Ensemble | Ah Staccato / Oo Staccatos | 62 / 58 | 0 / 0 | 96 / 84 | Off |

For the soprano, enable both legato layers. Try speed 34%, bend 0%, range 18 semitones and vibrato depth 22% at 63% speed. Keep a single moving line on the legato instance. Use the regular divisi patches for independent harmony. For short calls, leave both legato layers and vibrato off. The saved blend amount was 18% with the blend switch off. Test CC7 on a held vowel, then [connect the sections by ear](orchestration.md#vowels-that-pass-between-sections). Trigger Choir Diction only on the vowel entrances that need an articulated consonant.

## Chamber strings and flute

Use locally installed orchestral articulations for these layers. For chamber strings, try the soft and mezzo-forte layers of Logic's legato violins, violas and cellos. Let the two desks start at slightly different points and crossfade their notes independently under Pocket Strings. For flute, try Logic's **Flute Solo** legato articulation with the [high and low treatments](orchestration.md#flute-percussion-and-the-rise). If a library is missing, choose an available sustained patch with a similar range and verify its attack. Preserve an approved audio print when exact recall matters.

The collection ships no reference recordings, song performances, Kontakt or Logic library samples, or Waves preset data. Keep local renders made with installed library content separate from the public synthesis recipes.
