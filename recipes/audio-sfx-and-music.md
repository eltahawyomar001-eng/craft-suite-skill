# Audio: sound effects, UI sounds and music

**Rule: every audio asset goes through this pipeline.**

| Job | Make it with | Then |
|---|---|---|
| soundtrack, music bed, jingle, stinger | ACE-Step 1.5 sketches takes (`acestep-gen`) | LMMS arranges, refines, loops (`lmms-cli`) |
| SFX, UI feedback, impacts, textures, synth sounds | Surge XT (`surge-render`) for designed/tonal sounds, jfxr (`jfxr-render`) for retro/quick effects | |
| every asset, last step | | Audacity edits, balances, cleans, exports (`audacity-cli`) |

Do not ship SoundCraft-synthesised sounds as finished assets (they read as
generic test tones); SoundCraft stays for multitrack sessions if a project
already uses it. Interfaces: `reference/audio.md`.

## 0. Decide what the sound must feel like (before any render)

Write down, per sound: the moment it plays, how often (once a day, 50 times
a session, looping for 25 min), its length, and two or three feeling words
from the brief ("cosy", "soft", "satisfying"). Then find the physical truth
behind it and design around what the listener's speaker can play.

- **A sound that repeats must be gentle.** Taps and toggles play hundreds of
  times: 40 to 150 ms, soft attack (2 to 10 ms ramp, no click), no hard
  transient above ~4 kHz, a short tail. Rewards (completion, unlock) may be
  longer and brighter, but still rounded.
- **Loops are judged after five minutes, not five seconds.** A loop that plays
  under a 25-minute focus session must have no pitch the ear locks on to, no
  rhythm with a short period, no bright noise. Make it 10 to 20 s long, with
  slow drift (filter and level wandering over 2 to 5 s), and close it with an
  equal-power crossfade so the seam cannot be found.
- **Phone speakers drop the bass.** Small speakers give little below a few
  hundred hertz, so a low hum is heard only through its upper harmonics,
  which is usually the annoying part (a 46 Hz wing hum turns into a buzzy
  whine). Carry the feeling with what survives: air (filtered noise), mid
  tones, rhythm of the pulse. Keep the low body for headphones as a bonus.
- **Cosy means warm and rounded.** Energy in roughly 200 Hz to 2 kHz, gentle
  roll-off above, nothing harsh in 2.5 to 5 kHz, small soft room (short
  reverb, low wet level), natural variation instead of identical repeats.
  Materials help: wood, felt, paper, cloth, glass, water, breath.
- **One family.** All of an app's sounds share a palette: the same key or
  pentatonic set for tonal sounds, the same room, similar envelopes. Write the
  palette into the design script so every sound is generated from it.
- **Make variations.** For any sound that repeats, render 3 to 5 takes (seed,
  ±20 to 50 cents of pitch, small timing changes) and let the app pick one at
  random each time.

### What four rounds with a picky owner taught (a cute app creature)

| Tried | Heard as | Lesson |
|---|---|---|
| filtered noise "air", however dark | "a static tv shhhhh" | no broadband noise beds |
| a low sustained purr with pitch swoops | "a boss level in a game" | no drones, no big swoops |
| tiny pulsed tone flutters ("prrt") | "a frog at night" | amplitude-pulsed tone trains read as frogs and crickets |
| real CC0 bird chirps, cut single, softened | (round 4) | for a creature's voice, start from real recordings |

For a cute creature: real single chirps (pure, tonal, 2 to 4.5 kHz), lots of
silence, upward shapes for happy moments, a slight speed-up (+2 to +3
semitones) to sound smaller, very quiet (about -28 LUFS). `find_chirps`-style
auto-cutting (band energy 1.5 to 9 kHz, contrast against the neighbours,
spectrogram contact sheet, tonal purity) finds the usable ones fast; real
hummingbird chips are scratchy clicks, so a small songbird's tweet makes the
cuter "hummingbird" voice.

## 1. Sound effects

1. **Design script in the project** (`<project>/sound/design_<name>.py`), one
   function per candidate, every number named. Surge for anything tonal,
   breathy or evolving:

   ```python
   from surge import Surge, write_wav
   s = Surge(48000)
   s.set('Osc 1 Volume', 0.0); s.set('Noise Volume', 0.8); s.set('Noise Color', -0.4)
   s.set('Filter 1 Type', 'LP 12 dB'); s.set('Filter 1 Cutoff', 12 * math.log2(1500 / 440))
   s.set('LFO 1 Rate', math.log2(46)); s.mod('Noise Volume', 'lfo1', 0.18)
   write_wav('out/air_raw.wav', s.render([(0, 3.0, 60, 90)], 3.5), 48000)
   ```

   Run it with `surge-render py design_<name>.py OUT_DIR`. Start from a
   factory patch when one is close (`surge-render patches mallet`), and change
   only what the brief needs.
2. **jfxr** for retro and quick effects: start from a preset generator with a
   fixed seed, then override parameters (`jfxr-render --params` lists them).
3. **Raw renders stay raw** (`*_raw.wav`, 32-bit float). Never edit them in
   place.
4. **Finish in Audacity**, one chain per sound family, for example:

   ```bash
   audacity-cli process raw/tap_raw.wav out/tap.wav --channels 1 --fade-out 0.03 \
     "High-passFilter: FREQUENCY=120 ROLLOFF=dB12" \
     "Normalize: PeakLevel=-6 ApplyVolume=1 RemoveDcOffset=1"
   ```

   For loops, normalise by loudness instead (`LoudnessNormalization:
   LUFSLevel=-24 NormalizeTo=0 DualMono=1`) and never fade the loop ends.
5. **Loops that need room or filtering**: tile the seamless raw loop three
   times (`ffmpeg -stream_loop 2`), run the Audacity chain on that, and cut
   the middle copy (`atrim=start=L:end=2L`). The reverb tail then wraps
   around the seam and the finished loop stays seamless.
6. **Pick the loop window, don't take the first one.** Render 2 to 3 times
   the loop length and choose the window whose crossfade region has the
   loop's median level and brightness (an evolving sound otherwise puts its
   one dip or swell right at the seam, where it repeats). Close it with a
   sin/cos crossfade (equal power for noise; `sin²` dips 3 dB mid-fade).

## 2. Music

1. Write the caption like a musician's brief: genre, mood, instruments, tempo
   words, production ("soft felt piano, kalimba, warm tape, slow, intimate,
   lullaby"). Fix bpm, key and duration when you know them; that keeps the LM
   off (half the memory) and makes takes comparable.
2. `acestep-gen --caption "…" --duration 30 --bpm 72 --key "D major" --seeds 3 7 11 19 --out takes/`
   gives one take per seed. On a 16 GB Mac run nothing else heavy alongside.
3. Pick takes by listening (send them to the person) and by looking at their
   spectrograms. Treat every take as a sketch.
4. In LMMS, cut the best bars into a clip on a sample track
   (`Song.sample(name, wav, at_beat)`), add or replace parts with LMMS
   instruments, and render with `--loop` so the file length is exactly the
   arrangement length.
5. Finish in Audacity: high-pass ~40 Hz, loudness to the target, a ceiling
   limiter (`Limiter: thresholdDb=-1 makeupTargetDb=-1`).

Check the licence of what you ship: ACE-Step's code and weights are MIT, and
its takes are original output; do not caption for a named artist's style.

## 3. Levels and formats

| Kind | Level | Length |
|---|---|---|
| tap, tick, toggle | peak -9 to -6 dBFS | 40 to 150 ms |
| confirm, chirp, small reward | peak -6 to -3 dBFS | 150 to 600 ms |
| big reward, celebration | peak -3 to -1 dBFS | up to 2 s |
| ambient loop under other audio | -26 to -22 LUFS integrated | 10 to 20 s, seamless |
| music bed | -18 to -16 LUFS integrated, ceiling -1 dBTP | as arranged |

These are starting points for a phone app; balance them against each other
by ear (play them in sequence in one file), then let the app's own volume
settings do the rest. Short sounds are levelled by peak because integrated
LUFS is undefined below 0.4 s.

Export 48 kHz (or the project's existing rate) 16-bit WAV for the source of
truth. Convert for the platform if size matters: AAC `.m4a` or `.caf` on iOS,
OGG/Opus or AAC on Android, keeping the WAV next to it.

## 4. Check what you cannot hear

An agent cannot listen, so every result gets measured and looked at, and the
person listens before anything ships.

```bash
ffmpeg -nostats -i x.wav -af ebur128=peak=true -f null - 2>&1 | grep -E 'I:|Peak:'   # loudness + true peak
ffmpeg -v error -i x.wav -lavfi showspectrumpic=s=1200x500:legend=1:scale=log x_spec.png   # view it
ffmpeg -v error -i x.wav -af "highpass=f=300,lowpass=f=12000" x_phone.wav             # rough phone-speaker preview
```

- **Spectrogram**: look for energy where the speaker can play it, no harsh
  band in 2.5 to 5 kHz, no tonal line that would become a whine, and for a
  loop no visible seam.
- **Loop seam**: render the loop three times back to back
  (`ffmpeg -stream_loop 2 -i loop.wav loop_x3.wav`) and check its
  spectrogram for a break at each join.
- **Clicks**: the first and last samples of one-shots must be near zero
  (fades of 2 to 10 ms).
- **A/B**: render the old asset's spectrogram next to the new one.
- **Ask for a listen**: give the person the file paths of the candidates
  (and a short note on how each differs). Remake the rest only after they
  pick a direction.

## 5. Gotchas

- Audacity scripting ids are not menu names (`High-passFilter`, not
  `HighPassFilter`); run `audacity-cli doc` and copy the id and parameter
  names exactly.
- Audacity exports at the project rate; `Audacity.open()` sets it to the
  file's own rate.
- Quit Audacity after every batch (the wrapper does).
- Surge's init patch mutes Osc 2, Osc 3 and Noise: unmute them or the
  render is silent (measure every render; −70 LUFS means silence).
- Surge FX slots do not process in offline single-block renders the way they
  do live; add room in Audacity.
- jfxr output can exceed 0 dBTP; always normalise.
- ACE-Step loads ~6 GB (DiT only) or ~10 GB (with LM); never alongside a
  simulator, an emulator or a native compile on a 16 GB machine.
