# Recipe: vertical short-form video in Concat (TikTok, Reels, Shorts)

Tested 2026-11-07 on three Quran-recitation videos (nature montage, night sky
with a live audience, a Blender-rendered vintage room). Worked example with
every script and spec: `~/craft-suite/projects/rare-quran-tiktok/`.
Tool reference: `reference/concat.md`.

## 0. The pipeline

```
audio (cut, level)  ->  timing (who says what when)  ->  pictures (plates)
   ->  spec.json  ->  scripts/concat_build.py (Concat MCP, headless)
   ->  preview frames, look  ->  export master  ->  ffmpeg upload copy  ->  check
```

`scripts/concat_build.py <spec.json> [--preview t1,t2] [--export]` rebuilds the
whole Concat project from the spec every time (shots end to end with
dissolves and a slow push, optional flicker overlay per shot, look layers with
optional masks, titles with fades, labels) and writes frames and the master to
`<root>/out/<name>/`. Keep the spec next to the project: it is the source.

## 1. Audio

- Cut with ffmpeg at real pauses; never cut inside a word. Remove silent
  splices left by uploaders; keep what gives the recording its character (a
  live audience reacting is part of it, keep it if the person wants it).
- Level with two-pass `loudnorm` at I=-14 LUFS, TP=-1.5 dBTP, `linear=true`:
  a gain change only, so a muffled mono archive recording keeps its sound.
  In zsh write `${5}` not `$5:` before a colon (`$5:l...` is a modifier).
- You cannot listen. Measure: `ebur128`, a mono/stereo width figure, 99 %
  roll-off (old recordings sit under 2-4 kHz), and the energy floor between
  phrases. Look at `showspectrumpic` images: one voice shows one harmonic
  stack with vibrato and consonant onsets; a crowd shows broadband noise with
  no harmonics; an instrument shows a second harmonic series.

## 2. Timing

- Whisper (`whisper-cli`, model `~/.cache/whisper/ggml-large-v3-turbo-q5_0.bin`,
  `-ml 1 -sow --prompt "<expected text>"`) gives word order and rough times.
- Whisper hallucinates on non-speech: "اشتركوا في القناة", "موسيقى",
  "ترجمة نانسي قنقر" are known fillers, not content. Check such stretches with
  a voicing/pitch measure and a spectrogram before believing them.
- On sung or elongated speech Whisper's word times run up to a second early.
  Set every on-screen change from a zoomed spectrogram (new consonant onset
  after a long held note), and switch text a little early rather than late.
- Never put words on screen that you could not verify against the audio; cut
  the video shorter instead.

## 3. Text

- Sacred or quoted text comes from a verified source (Quran: api.quran.com v4
  `text_uthmani` + translation ids, e.g. 20 Saheeh International, 27
  Bubenheim/Elyas German). Split it in code at real stop marks and assert the
  pieces rejoin to the source string; never retype it.
- Fonts (OFL) in `~/craft-suite/fonts/`: Amiri Quran for Uthmani text (end-of-ayah
  mark: `۝` + Arabic-Indic digits renders the ornament), Amiri, Cormorant
  Garamond italic for translations. Register each with `addFont` under its real
  family name.
- Sizes that read on a phone (fraction of frame height): main line 0.031-0.036,
  translation 0.019-0.0225 at weight 500-600, labels 0.0135-0.024.
- Safe area: keep words between about 12 % and 75 % of the height (TikTok's top
  tabs and bottom caption/sound bar cover the rest) and away from the right edge.

## 4. Pictures

- Conform every shot first with ffmpeg: 1080x1920, 30 fps, crop the 9:16 window
  where the subject is (`crop=ih*9/16:ih:x`), +1 s handle for the dissolve,
  crf 15. Prefer 1080p vertical or 4K landscape sources; 720p landscape cropped
  to vertical is visibly soft.
- Stock: Mixkit (`assets.mixkit.co/videos/<id>/<id>-<2160|1080>.mp4`, free
  licence, no attribution) is reachable from the terminal; Pexels and Pixabay
  block it. Filter out people for religious content.
- Legibility is the main failure. Fix it per shot, in this order: move the
  subject away from the words (`offsetY` on the clip, scale up to keep the
  frame covered: top edge = 0.5 - 0.5*scale + offsetY must stay <= 0), darken
  bright shots with `concat.exposure` (-0.3 to -1.1 stops) in the clip's
  `videoEffects`, then a masked look layer: `concat.exposure` -1.4 with
  `clip_mask` `{"shape":"mirror","y":0.135,"height":0.5,"width":2,"feather":0.55}`
  gives a soft dark band behind a text block.
- 3D sets (Blender, headless `-b --factory-startup`, delete the default cube
  first): Poly Haven models and textures via api.polyhaven.com (CC0; thumbnails
  need a browser User-Agent). Render a normal and a brighter variant of each
  still; the bright one on the lane above with random opacity keys makes a CRT
  or lamp flicker. Six 1080x1920 Cycles renders at 160 samples took 6.5 min on an M5.
- Lanes: a higher lane number draws on top (T2 over T1).

## 5. Looks

Nature: `concat.film` (grain 30, warmth 35-45) + `concat.vignette` 40-60, glow 35
on the main title. Archival room: `concat.vintage` (age 45, tint 40) +
`concat.film-grain` 16 + `concat.vignette` 65. Dissolves 0.6-1.0 s.

## 6. Export and check

1. `--export` writes the master (crf 17). Grain makes it huge (about 4-5 MB/s).
2. Upload copy: `ffmpeg -i master.mp4 -c:v libx264 -preset slow -crf 20 -maxrate 12M -bufsize 24M -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart upload.mp4`
3. Check the upload copy itself: `ffprobe` (1080x1920, 30 fps, duration),
   `ebur128` (about -14 LUFS), and a tile of frames at each phrase. Look at it.
4. Give the person the files to watch and the caption to approve before
   anything is posted.
