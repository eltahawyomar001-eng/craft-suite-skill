---
name: craft-suite
description: Drive the ArtCraft "Crafting Apps" headlessly — VectorCraft (vector/logos/icons), LightCraft (photo grading), PhotoCraft (pixel editing), PdfCraft (PDF), FilmCraft (video edit), DesignCraft (page layout), EffectCraft (motion/compositing), GridCraft (spreadsheets), CADCraft (CAD), DeckCraft (slides), SoundCraft (audio), WordCraft (documents), FigCraft (UI design), AniCraft (2D vector animation, Animate-style), TextureCraft (3D texture painting, Substance Painter-style), MaterialCraft (node-based PBR materials, Substance Designer-style) — plus OpenToonz (the Studio Ghibli 2D animation suite) for hand-drawn/frame-by-frame animation and an audio pipeline for ALL sound (ACE-Step 1.5 + LMMS for music, Surge XT + jfxr for SFX, Audacity to finish) and Concat (open-source CapCut alternative, headless MCP) for short-form vertical video, via CLIs, MCP servers and renderers, to make real design, media, animation, audio and document assets for any app, site or game. Use whenever the user wants logos, icons, vector art, sprites, PBR materials, textures for 3D models, Lottie/vector animations, character/mascot animation, animated sequences or sprite sheets, graded photos, PDFs, decks, spreadsheets, documents, sound effects, UI sounds, music, loops or video produced, or wants TikTok/Reels/Shorts videos edited, or names any *Craft app (AniCraft, TextureCraft, MaterialCraft included), OpenToonz, ACE-Step, LMMS, Surge, jfxr, Audacity, Concat, OpenCut, CapCut or "the craft apps".
---

# Craft Suite (ArtCraft Crafting Apps, headless)

Sixteen open-source creative apps (clean-room Rust re-implementations of the
Adobe/Microsoft/Autodesk classics). Every app ships a notarized macOS CLI with
batch commands and a stdio **MCP server**, so an agent can build real files —
native sources plus exports — without touching the GUI. Plus **OpenToonz**,
the open-source Toonz used by Studio Ghibli, for 2D animation: scenes are
built in code (`scripts/toonz.py`) and rendered by OpenToonz's own renderer.
Plus an **audio pipeline** for every sound: ACE-Step 1.5 and LMMS for music,
Surge XT and jfxr for sound effects, Audacity for the finish, all driven from
code (`scripts/audio/`). Plus **Concat** (open-source CapCut alternative,
Rust, headless MCP server) for short-form vertical video, and **OpenCut**
(cloned and tracked; no headless interface yet).

## 0. Check the setup first

```bash
ls ~/.local/bin/*craft-cli                 # installed CLIs (on PATH)
~/craft-suite/install-clis.sh [app …]      # install / update (verifies SHA-256 + Developer ID)
opentoonz-cli version                      # OpenToonz; install/update: ~/craft-suite/install-opentoonz.sh
for t in acestep-gen lmms-cli surge-render audacity-cli; do $t version; done; jfxr-render --presets | head -1
                                           # audio; install/update: ~/craft-suite/install-audio.sh [part …]
concat-mcp version                         # Concat; install/update: ~/craft-suite/install-concat.sh
~/craft-suite/.venv/bin/python -c 'import numpy, cv2, PIL'   # analysis Python (numpy, OpenCV, Pillow)
~/craft-suite/sync.sh                      # update your forks + local clones from upstream
python3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py tools <app>   # what the MCP server offers
```

Sources: forks in the user's GitHub, clones in `~/craft-suite/repos/<app>`
(`origin` = fork, `upstream` = storytold). Per-app interface notes generated
from the real CLIs: `reference/<app>.md` next to this file. Read the one for the
app you're about to use before writing calls.

**On Windows** the same checks are:

```bash
ls ~/.local/bin/*craft-cli.exe                               # installed CLIs
py -3 ~/.claude/skills/craft-suite/windows/install_clis.py [app …]   # install / update (SHA-256 + Authenticode)
py -3 ~/.claude/skills/craft-suite/scripts/gen_reference.py  # refresh reference/ after an update
py -3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py tools <app>
```

Use `py -3` wherever this file says `python3`, `blender.exe -b` for headless
Blender, and Python's `tempfile` where an example writes to `/tmp`.
`WINDOWS.md` next to this file (written by the setup) records what was
installed on this PC and what is untested there.

## 1. Pick the app

**Measure the fit before every task, then use the app that fits (Omar's
standing rule, for every kind of work, not only logos).** Split the job into
its parts (mark, type, layout, photo, texture, material, animation, sound,
video, document, 3D) and give each part the app whose row below matches it.
Use the app even when code could fake the result: code only generates
procedural geometry and data that the app then works on. Say which apps you
picked and why in one line before starting. Blender (headless, `-b`) covers
3D scenes, mockups and final renders around the Craft outputs.

| App | Like | Use it for |
|---|---|---|
| vectorcraft | Illustrator | logos, icons, app-icon sets, vector illustration, SVG/PDF/AI/EPS, Pathfinder, type to outlines |
| lightcraft | Lightroom | raw/photo development, grading, batch export, presets |
| photocraft | Photoshop | layered pixel editing, masks, retouching, PSD |
| pdfcraft | Acrobat | read, edit, merge, split, annotate, export PDFs |
| filmcraft | Premiere | non-linear video editing, timelines, export |
| designcraft | InDesign | page layout, print documents, IDML |
| effectcraft | After Effects | motion graphics, compositing, animated exports |
| gridcraft | Excel | spreadsheets, formulas, charts, XLSX/CSV |
| cadcraft | AutoCAD | 2D drafting, DXF/DWG-style drawings |
| deckcraft | PowerPoint | slide decks, presentations |
| soundcraft | Pro Tools | multitrack sessions, mixing, bounce (not for making finished sounds: use the audio pipeline below) |
| wordcraft | Word | documents, DOCX |
| figcraft | Figma | UI design, prototypes, components |
| **anicraft** | Adobe Animate | **2D vector animation**: symbols, classic/motion/shape tweens, motion paths, bones, camera, sound; exports MP4/WebM, **Lottie**, HTML, SVG, GIF, PNG sequences, sprite sheets |
| **texturecraft** | Substance Painter | **texturing 3D models**: import GLB/FBX/OBJ/USD, bake mesh maps (AO, curvature…), smart materials, paint strokes, export PBR texture sets and textured GLB/USDZ, path-traced renders |
| **materialcraft** | Substance Designer | **procedural PBR materials**: node graphs (.sbs native), exposed parameters, cook and export base colour/normal/roughness/height maps, material-ball renders |
| **opentoonz** | Toonz Harlequin (Ghibli) | **hand-drawn 2D animation**: frame-by-frame, cut-out rigs, xsheet timing, pegbars, FX (spin/motion blur, glow), boiling line, painterly sequences |
| **acestep-gen** | Suno-style text-to-music, offline | **music ideas**: takes for beds, loops, jingles, stingers (ACE-Step 1.5) |
| **lmms-cli** | FL Studio | **music arrangement**: cut, layer, refine and loop takes; instruments and presets |
| **surge-render** | Serum / Massive | **designed SFX and synth sounds**: UI feedback, textures, ambiences, hums (Surge XT engine) |
| **jfxr-render** | sfxr / Bfxr | **quick stylised SFX**: blips, pickups, jumps, impacts |
| **audacity-cli** | Audacity | **finishing every sound**: filter, level (peak/LUFS), fade, clean, export |
| **concat** | CapCut | **short-form vertical video**: TikTok/Reels/Shorts edits, titles with per-word styling, Arabic/RTL text, keyframes, looks (grain, glow, vignette), export |
| opencut | CapCut | cloned and tracked only: no headless or MCP interface yet (`reference/opencut.md`) |

**2D animation = AniCraft or OpenToonz, picked by fit.** AniCraft for vector
motion: logo stings, UI and web animations (Lottie, HTML), explainers,
banners, tweened or bone-rigged symbols, anything that should stay vector
(`recipes/vector-animation-anicraft.md`, `reference/anicraft.md`). OpenToonz
for hand-drawn character work: frame-by-frame, boiling crayon lines,
painterly sequences, Toonz FX (`scripts/toonz.py` → `tcomposer`;
`recipes/2d-animation-opentoonz.md`, `reference/opentoonz.md`). Draw parts in
VectorCraft/PhotoCraft either way. Runtimes (an app, a game engine) only play
what the animation app rendered or exported.

**3D surfaces = MaterialCraft + TextureCraft, scene and final render in
Blender.** MaterialCraft authors tileable procedural materials, TextureCraft
paints and bakes them onto a specific mesh, Blender lights and renders
(`recipes/3d-materials-and-texturing.md`). Flat print/foil masks for mockups
still come from VectorCraft.

**Audio = the audio pipeline, always.** Music: ACE-Step 1.5 sketches takes,
LMMS arranges and loops them. SFX: Surge XT for designed and tonal sounds,
jfxr for quick stylised ones. Every asset is finished in Audacity. Follow
`recipes/audio-sfx-and-music.md` and `reference/audio.md`. Never ship a
SoundCraft-synthesised sound as a finished asset. An agent cannot listen:
measure (loudness, true peak, spectrogram) and give the person the candidate
files to hear before remaking the rest.

**Short-form vertical video = Concat (headless MCP).** Build from a JSON spec
with `scripts/concat_build.py` (or drive tools directly via
`craft_mcp.py run concat calls.json`; server `concat-mcp`, never opens a
window); follow `recipes/short-form-video-concat.md` and `reference/concat.md`.
Long-form timeline work stays in FilmCraft. OpenCut takes over only once it
ships headless rendering.

## 2. Three ways to drive an app (cheapest first)

1. **One-shot batch** — no session: `vectorcraft-cli convert in.svg out.pdf`,
   `vectorcraft-cli run --in a.svg --cmd ID --params '{…}' --export out.png`,
   `lightcraft-cli render in.jpg -o out.jpg --set light.exposure=0.4 --size 2048`.
   Each app's `--help` (and `reference/<app>.md`) lists its batch verbs.
2. **MCP session** — many steps in one live document:
   `craft_mcp.py run <app> calls.json [--root WORKDIR]`
   (see the script header for the calls format: `save_id` / `$ID`
   substitution, `save_image`, `print`, `sleep`).
3. **Discovery** — when you don't know a command:
   `craft_mcp.py commands <app> --grep <word>` prints matching command ids with
   their parameter docs; then call them through `run_command` / `command_run`.

`--root` matters for apps that confine file access (VectorCraft): every input
and output path must sit inside it. Other apps open files by absolute path.

## 3. Working rules (they keep results honest and reproducible)

- Work in a project folder (e.g. `<project>/design/` or a scratch dir), never in
  the app repos. Keep the **native source** (`.vectorcraft`, `.photocraft`, …)
  next to every export, plus the script/calls that produced it.
- **Look at every result.** Export a PNG and read it (the Read tool shows
  images) before calling anything done; iterate on what you see.
- Generate geometry with code when it's procedural (hatching, patterns, grids,
  charts) and send it as path data (`draw_path` with SVG `d`); let the app do
  booleans (`pathfinder`), clipping, type, effects and export.
- Compound paths fill with the **nonzero** rule: give every subpath the same
  winding or overlaps will punch holes.
- Fonts: only fonts you're licensed to use (SIL OFL etc.). Install into the app
  with `text.findFontFiles` (exact family + style) then `text.addFontFiles`;
  outline type for logos (`type.createOutlines` or SVG export `outlineText`).
- Brand/trademark: ArtCraft's logos and the Craft apps' own icons are trademarks
  licensed only unmodified inside their repos — never reuse or adapt them; match
  a *style* with original artwork only.
- Don't claim what wasn't verified: report which files exist, their sizes, and
  what you looked at.

## 4. Recipes

Detailed, tested recipes live in `recipes/`:

- `recipes/logo-and-app-icons.md` — research → concept → engraved/flat mark in
  VectorCraft → wordmark → lockups → full iOS/Android/web icon set (the
  pipeline used for the Colibri brand).
- `recipes/photo-and-raster.md` — LightCraft grading/batch export, PhotoCraft
  layered edits.
- `recipes/documents-data-media.md` — PDF, decks, spreadsheets, documents,
  CAD, audio, video and motion: how to discover and chain each app's commands.
- `recipes/2d-animation-opentoonz.md` — what makes animation feel alive,
  layered art, OpenToonz scenes in code (levels, xsheet timing, pegbar rigs,
  keyframes, Spin/Motion Blur), rendering with tcomposer, shipping frames or
  layer sprites to apps.
- `recipes/audio-sfx-and-music.md` — what makes app sounds cosy instead of
  annoying, SFX in Surge XT / jfxr, music with ACE-Step + LMMS, finishing in
  Audacity, levels and formats, and checking sound you cannot hear.
- `recipes/3d-characters-and-vehicles.md` — game-studio practice for live 3D
  scenes: Rocketbox mocap workers retargeted and shared, IK-derived driving and
  pushing clips, rigged machines (wheels, steering, tools), routes validated
  against footprints, real-time pacing; scripts in `scripts/blender3d/` and
  `scripts/web3d/` (Blender headless + three.js).
- `recipes/3d-materials-and-texturing.md` — MaterialCraft procedural PBR
  materials → TextureCraft texturing on a real mesh (bake, smart materials,
  paint, export maps / textured GLB) → Blender scene and final render.
- `recipes/vector-animation-anicraft.md` — AniCraft symbols, motion tweens,
  motion paths, bones and camera; MP4/WebM/Lottie/HTML/GIF/sprite exports; when
  to use OpenToonz instead.
- `recipes/cad-production-drawings.md` — CADCraft production drawing sets
  (true-scale ISO A3 sheets, sections, title blocks), CNC/laser DXFs with
  nesting, and wordless flat-pack assembly instructions; with checks.
- `recipes/photo-text-replace.md`: swap handwritten text in a photo so it
  matches the pen, paper and camera (`scripts/photo_text_replace.py`). Not for
  official, identity, medical, financial or legal documents.
- `recipes/short-form-video-concat.md` — vertical 1080x1920 videos in Concat:
  audio bed, slow keyframed push on footage, Arabic and Latin titles with
  per-word timing and colour, looks, export, loudness and frame checks.

## 5. Rebuilding an app or service (clean-room)

The Craft apps are themselves clean-room rebuilds. To rebuild a product the
same way, use the `reverse-engineer-anything` skill (REA) for evidence, and
the case list for prior art:

- `~/craft-suite/repos/awesome-reverse-engineer-anything` (your fork,
  `upstream` = AIshihzong; kept current by `sync.sh`): `docs/by-app.md` finds
  existing rebuilds by the product they replace, `README.md` lists cases,
  tools, research on whether REA helps, and the legal notes.
- Search it: `python3 ~/.claude/skills/reverse-engineer-anything/scripts/catalog.py <terms>`.
- Method: study what the product does from evidence you are entitled to
  (public pages, docs, your own licensed copy), mark each finding proven,
  inferred or unknown, write a spec, then build from the spec. For a hosted
  SaaS the logic runs on their servers, so the spec comes from public
  behaviour, not from code.
- Rules (REA's DISCLAIMER and the list's own): no copying protected code,
  prompts, texts or assets; no bypassing logins, paywalls or licence checks;
  respect the target's terms of service. Features and ideas are free to
  rebuild; the expression of them is not.

## 6. Known gotchas

- VectorCraft 0.11 `draw_shape`/`draw_path` reject `name` and `effects`
  arguments — create first, then `apply_effect` by id. 0.12 adds
  `command_list` / `command_run` / `command_batch` tools.
- `text.findFontFiles` answers immediately with `state: searching`; sleep a
  second and call it again without params before `text.addFontFiles`.
- `object.clippingMask.make`: the **topmost** selected path clips the rest —
  draw the mask last, `select.set` all ids, then make.
- LightCraft's MCP imports the files/folders given as arguments; use
  `--mcp-args '--library DIR'` to keep edits, `--demo` to try commands.
- GitHub limits fork creation; `~/craft-suite/fork-all.sh` retries with
  backoff — rerun it later if some forks are missing.
- OpenToonz: scenes must sit in a project (`toonz.Project` makes one); run
  tcomposer from the OpenToonz folder (portable mode — the wrapper does it);
  `Renderer` inside `.toonzscript` hangs headless, render with tcomposer;
  the macOS build is x86_64 (Rosetta) and unsigned upstream — the installer
  verifies the GitHub release digest instead.
- Audio: Audacity scripting ids differ from menu names (`High-passFilter`,
  upper-case Nyquist params) — copy them from `audacity-cli doc`; use
  Audacity 3.7 (4.x has no scripting); quit it after every batch (the
  wrapper does). surgepy imports only in the Python it was built for
  (`surge-render` handles it). ACE-Step needs ~6 GB without its LM, ~10 GB
  with it: never alongside a simulator, emulator or native compile on 16 GB.
- MaterialCraft 0.4.1 → TextureCraft 0.6.1: `material_export` writes `.mcmat`
  version 2 but TextureCraft reads only version 1 ("unsupported: MaterialCraft
  material version 2"), and loading a `.mcraft` package fails ("specified file
  not found in archive"). Until a newer release fixes it, hand over **maps**:
  `outputs_export` / `materialcraft-cli export` PNGs, imported into TextureCraft
  with `resource_import` (or wired straight into Blender's Principled BSDF).
  Re-test after `sync.sh` updates either app.
- MaterialCraft/TextureCraft MCP servers confine files to `--root` (paths are
  relative to it); their CLIs take absolute paths. A TextureCraft project with
  `--sample` at 1024 px is ~37 MB (baked maps): keep `.tcraft` files out of git.
- AniCraft: CLI frames are 1-based (as in the timeline), MCP `anicraft_render`
  frames are 0-based. `anicraft-cli run <file> script.json` takes
  `[{"cmd","params"}]`; `exec <file> file.export_lottie|export_video …` exports.
- VectorCraft fonts added with `text.addFontFiles` stay installed across runs;
  afterwards `text.findFontFiles` errors "they are all available" (harmless),
  and `addFontFiles` only accepts files the last search found.
- Concat: every MCP session starts empty, so `project_open` first; edits stay
  in memory until `project_save`. Register fonts with `edit_apply`
  `{"op":"addFont"}` under the file's real family name or titles silently
  fall back. Film grain bloats exports (crf 18: about 27 MB a second at
  1080x1920): re-encode with a capped bitrate before upload.
