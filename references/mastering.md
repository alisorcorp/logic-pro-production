# Mastering and playback checks

Keep a clean bounce before changing the output. If the issue is a loud note, a metallic snare, a doubled bass or a swell that ducks, first isolate the track and any returns. A bus processor can hide the cause and change everything else.

## Set up Stereo Out

Inspect the existing channel strip, routing, automation and bypass states. Confirm which stereo output actually feeds the bounce. Preserve an approved chain as an alternate before replacing anything. Do not run a mastered print through the same processing again.

One tested orchestral chain used these inserts in order.

1. **Waves Abbey Road TG Mastering (s)** on **Stereo Out**. Choose the full stereo processor. In Waves' factory presets, find **Adair Daufembach → Master Bus: Glue & Punch**. The preset name may display with a slash in Logic. Verify the actual editor, active modules and bypass state. The Live version, meter bridge and dual mono instances are different choices.
2. **Logic Adaptive Limiter** in the following stereo slot. The chosen settings were **+1.0 dB Gain**, **−1.1 dB Out Ceiling**, **50 ms Lookahead**, **True Peak Detection on** and **Remove DC Offset on**. These are settings for one mix. Begin conservatively on a different one.

If a named plug-in or preset isn't installed, keep the clean version available and identify the substitution. For a similar effect with stock tools, try gentle tone shaping and compression followed by a true-peak limiter. Judge the bass, attack and release against the clean take at matched loudness.

**Gain** drives the signal into the limiter. **Gain reduction** shows how much the limiter turns it down at a given moment. **Out Ceiling** sets the output limit. A Gain display of +3 dB tells you neither how many dB were reduced nor the change in integrated loudness. Play the loudest collision, a quiet passage and the ending. Watch reduction and recovery while listening for softened attacks, pumping and a squeezed hall. Check the displayed gain and ceiling again after saving and reopening.

## Compare the same performance

- For the clearest A/B, feed one approved clean stereo take through both paths. Print dry, TG only and TG plus limiter when diagnosing which stage changed the sound. Bypass the whole chain for a clean comparison. Keep normalization off, use the project rate, and check latency, first transient and end frame.
- Try three eight-second windows around an exposed bow change, the first large drum and a rise into sustained strings. Use identical fades. Match integrated loudness **within each pair** using fixed gain on listening copies. If either would peak too high, attenuate both by the same extra amount. Recheck loudness and leave half a second between examples. Label order and start times.
- When using separate live passes, mention that the instruments can vary. A different choir take can dominate a null test. Verify a printed companion by summing its aligned tracks and shared returns **before** nonlinear processing. See [Printing a companion project](session-delivery.md#printing-a-companion-project).

### Make a listening copy

Use [make_comparison.py](../scripts/make_comparison.py) with local PCM WAV, AIFF or FLAC bounces at matching sample rates and channel counts. It needs FFmpeg with `ebur128`. Each `--pair` takes the start in A, the start in B and the shared duration, in seconds. Give the excerpt a lead-in and a release. In this example A has 0.36 seconds more lead-in than B.

```sh
uv run scripts/make_comparison.py "Approved.wav" "Revision.wav" "Listening test" \
  --pair 5.36 5 8 --pair 65.36 65 8 --pair 177.36 177 8
```

The new folder contains **Comparison.wav** and **Cues.csv**. Each pair plays A then B, with half a second of silence after each clip. The tool fades the edges before measurement, attenuates with fixed gain, leaves peak headroom and rechecks the 24-bit clips within 0.2 LU. The cue sheet records each source time, listening position, gain, loudness and peak. Keep the source filenames with the listening notes. Choose a longer, representative window if a passage is below the loudness gate. Compare the original untrimmed bounces for phase, latency and null tests.

## Test the delivery file

Use [check_master.py](../scripts/check_master.py) from the skill directory. It needs FFmpeg on PATH with the `ebur128` filter. The optional codec check uses FFmpeg's AAC and `libmp3lame` encoders. Run with `uv`, or use `python3` in an environment with NumPy, SciPy and SoundFile.

```sh
uv run scripts/check_master.py "Master.wav"
uv run scripts/check_master.py "Master.wav" --codecs
```

The tool reads a mono or stereo WAV, AIFF or FLAC. It reports integrated loudness, loudness range, sample peak, a 4× oversampled estimate and FFmpeg's true-peak reading. It flags measured peaks above zero. A successful command means the measurements completed. Review the values against the actual delivery spec and listen.

With `--codecs`, each encode starts from the master. Temporary AAC at 192 kb/s and MP3 at 320 kb/s are decoded to floating-point PCM so overs above full scale stay visible. These files are removed automatically. Allow temporary space for one decoded 32-bit file. Different encoders, playback systems and rates can give different results.

### Why keep headroom?

In one orchestral trial, +3 dB into a −0.1 dB ceiling gave a WAV sample peak around −0.14 dBFS. A decoded AAC copy reached **+0.024 dBFS**. The master had no full-scale samples, yet the encode still went over. Reducing the drive and lowering the ceiling preserved more room for the drum and string swells. Both settings changed, so this trial does not isolate either control. For a ceiling comparison, hold the drive fixed.

A later check of the delivered 48 kHz, 24-bit file with the settings above gave these readings.

| File | Integrated | Sample peak | 4× peak estimate |
| --- | ---: | ---: | ---: |
| WAV | −17.5 LUFS | −1.19 dBFS | −1.15 dB |
| AAC decoded | −17.6 LUFS | −1.42 dBFS | −1.24 dB |
| MP3 decoded | −17.5 LUFS | −1.10 dBFS | −1.08 dB |

A second, quieter arrangement used the same TG preset with **+3.8 dB** into the same **−1.1 dB** ceiling. Its master measured **−18.5 LUFS**, **7.3 LU** of range and **−2.2 dBTP**. The decoded AAC and MP3 measured about −2.0 and −2.2 dBTP. A higher input gain can still yield a quieter result on different source material. There was no reason to drive the last crescendo up to the ceiling.

On a denser industrial mix, the same TG preset fed a limiter with +8.7 dB input, −2.0 dB ceiling and 25 ms lookahead. The WAV measured −9.1 LUFS integrated and −1.9 dBTP. The decoded 320 kbps MP3 reached −1.2 dBTP. Apple AudioToolbox AAC at 192 and 256 kbps stayed below zero in that test, while a separate FFmpeg AAC encode at 192 kbps crossed zero. Record the encoder, bitrate and decoder. Test the **actual delivery file** and fix a failing derivative at its own encoding stage before changing an approved lossless master.

These measurements describe particular bounces and encoder runs. Choose gain and headroom by listening and testing the intended format. A streaming loudness target is a separate decision.

Deliver the processed version under a distinct name. Identify which version is clean, which has master processing, any lead-in or trim, and whether the live and audio-only sessions use the same chain.
