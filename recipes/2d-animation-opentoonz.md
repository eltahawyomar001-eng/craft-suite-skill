# 2D animation with OpenToonz

**Rule: every 2D animation goes through OpenToonz** — character and mascot
animation, sprite sheets and frame sequences for apps and games, animated
stickers/GIFs, loading and celebration clips, explainer shots. Draw with the
other craft apps (VectorCraft for vector art, PhotoCraft for paint, code for
procedural line work), but time, rig, add FX and render in OpenToonz. Other
tools only *play* what OpenToonz rendered (an app's runtime, EffectCraft for
compositing with live footage, FilmCraft for the edit).

Tested on an app mascot (an engraved hummingbird): a layered cut-out rig with
line boil, a 12-phase wingbeat rendered with OpenToonz Spin Blur about the
shoulder, and per-frame motion from a behaviour simulation baked to pegbar
keys and rendered with real motion blur.

## 0. What makes animation feel alive (decide this before building)

Study the reference frame by frame (download the clip, count drawings and
timing: an animated WebP/GIF gives every frame's duration — PIL or `webpinfo`).
Fluid, playful animation is rarely about frame rate — a famous "fluid" cat
mascot runs at ~8 drawings a second. It comes from:

- **distinct drawings, not one picture slid around**: every drawing is a new
  pose; secondary parts (tail, ears, paw, eyes) move on their own beats;
- **living line**: holds are drawn 2–3 times and cycled (line boil) so a
  still character still breathes;
- **arcs, anticipation, follow-through, overlapping action, squash & stretch,
  slow in/out** — springs and eases, never linear tweens or sine bobs;
- **behaviour**: the character *does* things (looks, reacts, rests, plays),
  arrives with a story (an intro), and reacts to the user;
- **species truth**: e.g. a hummingbird's wings beat ~50/s — a camera sees a
  blur in a new place every frame, so shuffle blurred wing phases instead of
  playing a slow flap; its head stays level while the body tilts; it darts
  and stops dead.

## 0b. Characters: research the real animal first

A believable character starts from the real one. Before drawing, look up and
write down the species' measurements (body, head, bill/snout, tail, wing or
limb lengths; e.g. ornithology/banding sources) and its colour map (which
region is which colour, borders, iridescence), plus shape facts (how the tail
grows out of the body, how far folded wings reach). Draw at a fixed
units-per-mm scale so proportions are right, and only nudge head and eye for
appeal. Build appendages from their real parts. A wing is ten primaries, the
secondaries and rows of coverts. A tail is its separate feathers rooted under
the coverts, and fanning rotates each feather about its root (never stretch
the shape). Show the user a model sheet at every step and let them circle what
looks off. Tested on the colibri (spec:
`~/craft-suite/projects/colibri-brand/character/research/`).

Painting engine used for it: `crayon.py` (Canvas.paint = lit three-tone
gouache with mottling, crayon tooth, fuzzy edge and a broken hand-drawn
outline; Canvas.stroke; seeded wobble = line boil). Copy it from the Colibri
repo (`assets/brand/motion/`) for new characters.

## 1. Art in layers

Draw each moving part as its own image on **one shared canvas** (same size,
same registration), so parts stack pixel-exact: e.g. far wing, tail, body,
near wing, feet, head. Export every variant you will swap: wing phases, 2–3
"boil" redraws of each still part, blink, mouth/beak open, fanned tail, poses.
Record the pivots in canvas px (neck, tail root, shoulder, body centre).

## 2. Scene in code (scripts/toonz.py)

```python
import os, sys; sys.path.insert(0, os.path.expanduser('~/.claude/skills/craft-suite/scripts'))
from toonz import Project, Scene
prj = Project('<project>/toonz')                      # OpenToonz project (created)
sc = Scene(prj, 'clip', 1080, 1080, fps=24)
L = {n: sc.level(n, files) for n, files in layers.items()}   # one level per part
rig = sc.pegbar('char', pivot=body_px_on_camera)       # the root bone
col = {n: sc.column(L[n], at=canvas_topleft_on_camera, pivot=PIVOT.get(n), parent=rig) for n in order}
col['body'].expose([1,1,1,2,2,2,3,3,3] * k)             # boil on threes
col['near'].expose(shuffled_wing_phases)                # every frame
rig.key(0, x=0, y=0).key(10, x=180, y=-40, rot=-12, interp='E', ease=40)  # eases into frame 10
col['head'].key(10, rot=8)                              # pivots: neck
col['near'].fx('spin_blur', center=SHOULDER, blur=30)   # level px
col['body'].fx('motion_blur', shutterStart=0.5, shutterEnd=0.0)
frames = sc.render('<out>')                             # tcomposer
sc.encode('<out>', '<out>/clip.mp4', bg='#14C3D6')
```

Columns are added bottom to top (first = furthest back). Bake simulated or
procedural motion as one `L` key per frame; hand-timed motion as few keys with
`E` (ease) or `C` (hold). `interp` on a key is how the motion *arrives* there
(toonz.py rewrites it to OpenToonz's "segment leaving the key" convention). Expose drawings "on twos/threes" for a hand-drawn
feel while the pegbar moves every frame.

## 3. FX worth using

- **Spin Blur** about a joint for anything that swings fast (wings, arms,
  wheels): `blur` ≈ the angle swept during the shutter; centre = the joint in
  level px.
- **Motion Blur (iwa)** for real movement blur (darts, throws, falls): set
  `shutterStart` 0.3–0.6 and `shutterEnd` 0 for a trailing smear; it reads
  the column's true path, so it needs real per-frame movement keys.
- **Directional / Radial blur, Glow** for speed lines, impacts and magic.

## 4. Look, then ship

- Contact-sheet the render (every 3rd–5th frame) and look at it; check
  registration at joints, blur direction, holds, and that nothing pops.
- Encode an MP4 preview for people; for apps ship what the runtime needs:
  - **frame sequences / sprite sheets** (crop each frame to the union bbox,
    WebP/PNG) for game engines and simple players;
  - **layer sprites** (render each part's variants through OpenToonz with its
    FX, cropped, plus a manifest of boxes and pivots) when the app animates
    the rig itself (React Native Reanimated, SpriteKit, Unity) — OpenToonz then
    owns the drawings' look (blur, glow), the runtime owns behaviour;
  - **Lottie is not an OpenToonz output** — don't promise it.
- Keep the generator script, the `.tnz` and the renders together; the scene
  opens in the OpenToonz GUI (`opentoonz-cli gui scene.tnz`) for hand tweaks.

## 5. Previews as films (OpenToonz renders them)

When an app drives the rig at runtime, simulate the runtime's behaviour frame
by frame (same code, run off-device), then bake it into an OpenToonz scene:
one pegbar for the whole character with a key per frame (x, y, rot, sx for
turning round, sy for squash, sc for size), child columns for the parts
with their own pivots and per-frame rot, xsheet cells = the drawing the
runtime picked, Motion Blur (iwa) per moving column, the backdrop as the
bottom column. Render with tcomposer and encode. Reference implementation:
the Colibri repo's `assets/brand/motion/toonz_clip.py` +
`test/tools/colibriSimulate.ts`. 1320 frames at 584x1266 with five
motion-blurred columns take ~10 minutes on an M-series Mac.

## Gotchas

- Scenes must be inside a project (`scenes/scenes.xml` with a quoted `".."`).
- tcomposer must run with cwd = the OpenToonz folder (portable mode) — the
  wrapper and toonz.py do this.
- Level dpi: PNGs carry their own dpi; toonz.py restamps at 120 to match the
  camera. Different canvas sizes inside one level are rejected.
- `Renderer` in `.toonzscript` hangs without the GUI loop; always render with tcomposer.
- Rotation in toonz.py is clockwise degrees (screen convention); the file
  stores counter-clockwise.
- FX parameters: enums (TIntEnumParam, e.g. Spin Blur `type`, Motion Blur
  `motionObjectType`) store ONE value; ints and bools store two (default and
  current). A wrong count fails the scene load ("Expected … end tag").
- Big painted backgrounds: compute lighting on a downsampled mask
  (crayon.py does it). A full-resolution blur with a radius of hundreds of
  px takes minutes per shape.
