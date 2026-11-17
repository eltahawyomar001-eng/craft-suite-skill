# concat: short-form video editor (jub0t/Concat), headless MCP

Tested 2026-11-07 on Concat 0.2.9 (macOS arm64, ad-hoc signed, not notarized).
Live tool list: `reference/concat-tools.md`. Upstream docs: `~/craft-suite/repos/concat/docs/MCP.md`,
https://concat.standalones.org/docs.

## Setup

```bash
~/craft-suite/install-concat.sh [vX.Y.Z]   # release DMG -> ~/craft-suite/apps/concat (SHA-256 checked twice)
concat-mcp version                         # installed version
python3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py tools concat
```

`concat-mcp` runs `Concat.app/Contents/MacOS/concat --mcp headless`: no window ever
opens. It may read and write under `$HOME`, `/private/tmp` and `/tmp`
(`CONCAT_MCP_ROOTS`). Do not run it while someone has the same project open in
the Concat window (the project folder is locked with `concat.lock`).

## Model

- A project is a folder. `project_create(location, name, video)` makes
  `location/name` and opens it; that folder is the `path` every other tool takes.
- Edits live in memory until `project_save`. Each MCP session starts empty:
  call `project_open(path)` first in every new session.
- Times are seconds on the timeline. Keyframe `at` is a fraction of the clip (0 to 1).
  Sizes and offsets are fractions of the frame (offsetY positive is down,
  `fontSize` is cap height as a fraction of frame height).
- New ids come back as `createdId` (media `m1`, clips `c5`, lanes `t11`).
  Lanes: `timeline_read` lists them (`T1`.. on a new project); titles and look
  layers with `above: true` make their own lanes on top.

## Calls that worked (JSON arguments)

```json
{"name":"project_create","arguments":{"location":"/Users/me/craft-suite/projects","name":"clip01","video":{"width":1080,"height":1920,"rateNum":30,"rateDen":1}}}
{"name":"edit_apply","arguments":{"path":"$P","command":{"op":"addFont","family":"Amiri Quran","path":"/Users/me/craft-suite/fonts/AmiriQuran-Regular.ttf"}}}
{"name":"media_import","arguments":{"path":"$P","file":"/abs/clip.mp4"}}
{"name":"clip_add","arguments":{"path":"$P","mediaId":"m1","trackId":"T1","start":0}}
{"name":"clip_trim","arguments":{"path":"$P","clipId":"c5","edge":"end","delta":1.0}}
{"name":"keyframe_set","arguments":{"path":"$P","clipId":"c5","property":"scale","at":0.0,"value":1.0}}
{"name":"keyframe_set","arguments":{"path":"$P","clipId":"c5","property":"scale","at":1.0,"value":1.08,"ease":[0.42,0,0.58,1]}}
{"name":"title_add","arguments":{"path":"$P","start":0,"duration":6,"above":true,"offsetY":-0.12,"style":{"content":"...","fontFamily":"Amiri Quran","fontSize":0.04,"fontWeight":400,"shadow":true}}}
{"name":"title_style_words","arguments":{"path":"$P","clipId":"c8","start":7,"end":14,"patch":{"color":"#f2c14e"}}}
{"name":"clip_update","arguments":{"path":"$P","clipId":"c8","patch":{"videoEffects":[{"id":"concat.glow","params":{"amount":0.6}}]}}}
{"name":"effect_layer_add","arguments":{"path":"$P","start":0,"duration":6,"effectId":"concat.film-grain","name":"grain"}}
{"name":"preview_frame","arguments":{"path":"$P","time":2.0,"width":1080,"height":1920,"output":"/abs/frame.png"}}
{"name":"project_save","arguments":{"path":"$P"}}
{"name":"export_start","arguments":{"path":"$P","output":"/abs/out.mp4","width":1080,"height":1920,"crf":18}}
{"name":"export_wait","arguments":{"job":"j1","timeoutSeconds":600}}
```

`clip_update` `patch.text` replaces a title's whole style (send every field you want).
`title_style_words` counts characters (Unicode scalar values, so Arabic harakat
count), `end` is one past the last: find a word with `content.index(word)` in Python.

## Text, fonts and Arabic

- Default family is Hanken Grotesk. Any family registered with `addFont` works
  in `fontFamily`, but register it under the font file's **real family name**
  (`fc-scan --format "%{family[0]}\n" file.ttf`). A made-up name ("Cormorant
  Garamond Italic") silently falls back to the default face; the italic file
  registered as "Cormorant Garamond" plus `"italic": true` worked.
- Arabic with full Uthmani harakat shapes correctly: right to left, joined
  letters, marks placed exactly as Chrome/HarfBuzz place them for the same font
  (compared pixel for pixel on the Basmala in Amiri Quran). Without a custom
  font, Arabic falls back to a system face and still shapes.
- Suite fonts (OFL, licence files next to them): `~/craft-suite/fonts/`
  (Amiri Quran, Amiri Regular/Bold, Cormorant Garamond upright and italic).
- Titles have `shadow`, `strokeWidth/strokeColor`, `background` (plate), `opacity`,
  `maxWidth` (wrap), `lineHeight`, `tracking`, `align`. There is no glow field:
  put `concat.glow` (or `concat.halation`) in the title clip's `videoEffects`.

## Effects (ids for `effect_layer_add` or a clip's `videoEffects`)

`effects_list` returns 128 packages (kinds effect, filter, transition, audio,
generator) with parameter keys and ranges. Useful for warm, archival looks:
`concat.film-grain` (amount), `concat.vignette` (strength), `concat.glow` (amount),
`concat.halation`, `concat.golden-hour` (glow, warmth), `concat.film` (grain, warmth),
`concat.super-8`, `concat.vintage` (age, tint), `concat.falling-dust` (dust, leak),
`concat.mono`, `concat.moody`, `concat.night`, `concat.umber`, `concat.ivory`.
Transitions: `concat.dissolve`, `concat.blur-dissolve`, `concat.fade-black`,
`concat.light-leak-transition` (as `transitionIn: {id, duration}` in `clip_update`).
Audio: `concat.loudness` (Normalize Loudness, target), `concat.denoise`,
`concat.enhance-voice`, `concat.hall`, `concat.room`.

## Export

`export_start` returns at once with a job id; `export_wait` (max 600 s per call,
call again for long renders) reports progress. Output: H.264 MP4 with AAC
48 kHz stereo. One export at a time.

Size gotcha: film grain (and any noise) defeats compression. A 6 s 1080x1920
test with grain at crf 18 was 161 MB. For uploads, export at crf 18, then
re-encode with ffmpeg to a capped bitrate, e.g.
`ffmpeg -i in.mp4 -c:v libx264 -preset slow -crf 20 -maxrate 12M -bufsize 24M -c:a aac -b:a 192k -movflags +faststart out.mp4`.

## Gotchas

- The helper argument name `name` collides with `project_create(name=...)`:
  in your own Python wrappers name the tool parameter something else.
- `preview_frame` without width/height fits 1280 px; give both for full size.
- `effects_list` output is large (about 120 KB): read it from `structuredContent`
  in code rather than printing it.
- The optional AI models (Whisper captions, voices, cutout) download from the
  app's Settings; nothing above needs them.
