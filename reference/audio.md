# Audio pipeline: interface notes

Hand-written (not generated), verified on macOS arm64 in October 2026. The
installer is `~/craft-suite/install-audio.sh`; every part is optional.

| Stage | Tool | Licence | Where | Wrapper |
|---|---|---|---|---|
| soundtrack, ideas | ACE-Step 1.5 (text-to-music, turbo DiT + optional 5Hz LM) | MIT | `repos/ACE-Step-1.5` (+ `.venv`), models `models/ace-step` | `acestep-gen` |
| soundtrack, arrangement + loops | LMMS 1.3.0-alpha.2 | GPL-2 | `apps/lmms/LMMS.app` | `lmms-cli` |
| SFX, synth sounds | Surge XT engine as `surgepy` (Python 3.12) + 3,561 patches | GPL-3 | `apps/surge/` (built from `repos/surge`) | `surge-render` |
| SFX, quick effects | jfxr (sfxr-style, JS) | BSD-3 | `repos/jfxr/lib/dist` | `jfxr-render` |
| final processing | Audacity 3.7.9 (mod-script-pipe) | GPL-2/3 | `apps/audacity/Audacity.app` | `audacity-cli` |

Python drivers live next to SKILL.md in `scripts/audio/`: `acestep_gen.py`,
`lmms.py`, `surge.py`, `jfxr_render.mjs`, `audacity.py`. Each header is its
manual. The wrappers put `scripts/audio` on `PYTHONPATH`, so a script can
`from surge import Surge`, `from lmms import Song`, `from audacity import Audacity`
or `from acestep_gen import Studio`.

## Install verification

- LMMS and Audacity: release `.dmg`, SHA-256 checked against the digest GitHub
  publishes for the asset. Audacity is Developer ID signed (MuseScore,
  team 6EPAF2X3PR); the LMMS 1.3 alpha is ad-hoc signed only, so the release
  digest is its trust anchor. The installer prints what it finds.
- Surge XT: built from source (`cmake -DSURGE_BUILD_PYTHON_BINDINGS=ON`, target
  `surgepy`); a heavy C++ compile (tens of minutes; run it alone on a 16 GB
  Mac). The Python it was built for is recorded in `apps/surge/PYTHON`;
  surgepy only imports there.
- jfxr: `npm install && npm run build` in `repos/jfxr/lib`.
- ACE-Step: `uv sync` (pulls torch, ~1.2 GB venv), then
  `install-audio.sh acestep-models` (10.1 GB: turbo DiT, 1.7B LM, Qwen3 text
  encoder, VAE). Models go to `ACESTEP_CHECKPOINTS_DIR` (the wrapper sets it).

## ACE-Step 1.5 (`acestep-gen`)

```bash
acestep-gen --caption "cosy music box lullaby, felt piano, soft, slow" \
            --duration 20 --bpm 72 --key "D major" --seeds 7 11 --out takes/
acestep-gen version          # commit + model folders
```

- Upstream `cli.py` is a wizard driven by a `.toml`; `acestep_gen.py` calls the
  Python API instead (`AceStepHandler.initialize_service` +
  `generate_music(dit, llm, GenerationParams, GenerationConfig, save_dir)`).
- Turbo DiT `acestep-v15-turbo`: 8 steps, `shift=3.0` (guidance is fixed to 1
  by the pipeline). Output `wav32` 48 kHz stereo, one take per seed, named
  `<stem>_s<seed>.wav`.
- The LM (`--lm`) only matters when bpm, key or duration are left open or
  there are lyrics. Without it the DiT runs alone (`generate_music` skips the
  LM when it is not initialised): about 6 GB instead of about 10 GB.
- On Apple Silicon: device `mps`; the LM uses the `mlx` backend; set
  `PYTORCH_ENABLE_MPS_FALLBACK=1` (the driver does).
- The wrapper refuses to run while an iOS simulator is booted
  (`ACESTEP_ALLOW_SIM=1` overrides). On a 16 GB Mac run it alone.
- `caption` max 512 chars; `duration` 10 to 600 s; `--lyrics "[Instrumental]"`
  (default) for beds.

## LMMS (`lmms-cli`)

```bash
lmms-cli render song.mmp song.wav --loop    # headless; --loop = exactly the song length
lmms-cli presets | grep -i bell             # instrument presets (.xpf) bundled with the app
lmms-cli py my_song.py                      # from lmms import Song
```

- `lmms render <project> -o out -f wav -s 48000 [-l] [-a]` is the real CLI;
  `-l` renders the loop length so the file tiles, `-a` = 32-bit float.
- Project XML: `lmms-project/head(bpm, timesig)/song/trackcontainer/track`.
  Instrument tracks `type=0`, sample tracks `type=2` (`sampletco src=` an
  absolute WAV path). Positions in ticks, 48 per beat. Written in the 1.2
  format; 1.3 upgrades it on load.
- Any `.xpf` preset's `instrumenttrack` drops straight into a project, which is
  how `Song.track(preset=…)` works. Bundled instruments: TripleOscillator,
  MalletsSTK, Organic, Kicker, sfxr, AudioFileProcessor, ZynAddSubFX, SF2.
- Verified: 8 beats at 84 bpm rendered with `--loop` to exactly 5.712 s.

## Surge XT (`surge-render`)

```bash
surge-render patches mallet                 # factory + third-party patch names
surge-render params 'Slowboat/Mallets/Kalimba'
surge-render note 'Slowboat/Mallets/Kalimba' k.wav 72 1.5 0.4   # key, seconds, hold
surge-render py design.py OUT_DIR           # from surge import Surge
```

- Patch names are paths under `data/patches_factory` or `patches_3rdparty`
  without `.fxp` (`Plucks/…`, `Slowboat/Mallets/Kalimba`, `Leads/…`); a
  unique substring also works.
- Parameters by Surge's display name (`Osc 1 Type`, `Filter 1 Cutoff`,
  `Amp EG Attack`, `LFO 1 Rate`, `Noise Volume`, `Noise Color`); scene ones
  take `scene='A'|'B'`. Values are native units: envelope times and LFO rates
  in log2 (seconds or Hz), cutoff in semitones from 440 Hz.
- Enums by display text: `s.set('Filter 1 Type', 'LP 12 dB')`; list choices
  with `s.options('Filter 1 Type')` (filters are `LP 12 dB`, `HP 12 dB`, …).
- Modulation: `s.mod(target, 'lfo1', depth01)`; sources `lfo1..6`,
  `slfo1..6`, `ampeg`, `filtereg`, `velocity`, `keytrack`, `random_*`.
- The init patch (no patch loaded) plays only Osc 1: **Osc 2, Osc 3, Noise
  and both ring modulators are muted**. Unmute what you use
  (`s.set('Noise Mute', 'Off')`), or a "noise" sound renders silent.
- FX slot types only take effect after a processing block; do room and space
  in Audacity (`Reverb`) instead of Surge FX for offline renders.
- `render()` returns float32 `(2, n)`; `write_wav` writes 32-bit float WAV.
  The kalimba test note came out at -26 LUFS: level everything in Audacity.

## jfxr (`jfxr-render`)

```bash
jfxr-render --presets     # Default Random Pickup/coin Laser/shoot Explosion Powerup Hit/hurt Jump Blip/select
jfxr-render --params      # every parameter: unit, range, default, help
echo '{"preset":"Blip/select","seed":7,"params":{"frequency":880}}' > b.json && jfxr-render b.json b.wav
```

- A seed makes preset randomisation reproducible; `params` override after
  the preset is applied. A `.jfxr` file saved from the web app renders as is.
- Output 44.1 kHz 16-bit mono. It can true-peak above 0 dBFS (a Blip/select
  measured +2.0 dBTP): always peak-normalise in Audacity.

## Audacity 3.7 (`audacity-cli`)

```bash
audacity-cli process in.wav out.wav --channels 1 --fade-out 0.05 \
  "High-passFilter: FREQUENCY=120 ROLLOFF=dB12" \
  "Normalize: PeakLevel=-3 ApplyVolume=1 RemoveDcOffset=1"
audacity-cli doc            # the live command list with parameter names and enums
audacity-cli quit
```

- Use 3.7.x: Audacity 4 has no mod-script-pipe.
- The pipe server serves ONE client per launch; `audacity.py` restarts the app
  when the FIFOs are gone. Every wrapper verb quits Audacity afterwards.
- Audacity only trusts the module when `ModuleDateTime` in `audacity.cfg`
  equals the `.so` file's mtime; otherwise it waits on an invisible dialog and
  every reply is empty. `ensure_config()` writes it.
- Until the project window exists (2 to 5 s after launch) replies are empty
  lines; the client polls `Help:` until a real reply arrives.
- Command ids are not the menu names. Verified ids: `High-passFilter`,
  `Low-passFilter` (Nyquist: upper-case `FREQUENCY`, `ROLLOFF=dB6|dB12|dB24|dB36|dB48`),
  `ClassicFilters`, `ShelfFilter`, `BassAndTreble`, `FilterCurve`, `Normalize`
  (`PeakLevel`, `ApplyVolume`, `RemoveDcOffset`), `LoudnessNormalization`
  (`LUFSLevel`, `NormalizeTo=0` for LUFS, `DualMono`), `Compressor`,
  `Limiter` (`thresholdDb`, `makeupTargetDb`), `Reverb` (`RoomSize`,
  `Reverberance`, `HfDamping`, `WetGain`, `DryGain`, `WetOnly`),
  `NoiseReduction`, `NoiseGate`, `TruncateSilence`, `ChangePitch`,
  `ChangeTempo`, `AdjustableFade`, `FadeIn`, `FadeOut`, `CrossfadeClips`,
  `Amplify`, `Import2`, `Export2` (`NumChannels`), `SetProject` (`Rate`).
- `Limiter: makeupTargetDb` adds gain when it is above the threshold; set it
  equal to `thresholdDb` for a pure ceiling.
- `Export2` writes at the project rate; `Audacity.open()` sets the project
  rate to the file's rate (Audacity would keep 44.1 kHz).
- Integrated LUFS is meaningless for sounds shorter than 0.4 s (EBU gating
  reads -70): level short SFX by peak, loops and music by LUFS.
