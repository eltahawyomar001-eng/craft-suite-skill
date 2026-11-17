# Vector animation in AniCraft (Animate-style), and when to use OpenToonz instead

## Pick the animation app

| The animation is… | Use |
|---|---|
| Vector motion: logo stings, icon and UI micro-animations, web/app animations (Lottie, HTML), banners, explainers, tweened or bone-rigged symbols, camera moves over flat art | **AniCraft** |
| Hand-drawn character acting: frame-by-frame, boiling crayon lines, painterly sequences, Toonz FX (motion blur, glow, spin) | **OpenToonz** (`recipes/2d-animation-opentoonz.md`) |

Draw the artwork in VectorCraft (export SVG) or straight in AniCraft. Sound comes from the audio pipeline and goes onto an AniCraft layer with `file.import` of a .wav, .ogg or .mp3.

Tested on 2026-11-17 with AniCraft 0.2.1, an early alpha: always check the frames.

## Headless flow (tested)

```bash
anicraft-cli new --out ball.anicraft --width 640 --height 360 --fps 24
cat > ball.json <<'EOF'
[
 {"cmd":"draw.ellipse","params":{"x":60,"y":140,"w":80,"h":80,"fill":"#B8913A"}},
 {"cmd":"edit.select_all","params":{}},
 {"cmd":"modify.convert_to_symbol","params":{"name":"Ball"}},
 {"cmd":"timeline.insert_frame","params":{"frame":24}},
 {"cmd":"timeline.create_motion_tween","params":{}},
 {"cmd":"timeline.goto","params":{"frame":24}},
 {"cmd":"motion.set_key","params":{"property":"x","value":500}},
 {"cmd":"motion.set_key","params":{"property":"rotation","value":360}}
]
EOF
anicraft-cli run ball.anicraft ball.json --save ball-anim.anicraft
anicraft-cli render ball-anim.anicraft --out f12.png --frame 12 --scale 0.5     # CLI frames are 1-based
anicraft-cli exec ball-anim.anicraft file.export_lottie '{"path":"/abs/ball.json"}'
anicraft-cli exec ball-anim.anicraft file.export_video  '{"path":"/abs/ball.mp4"}'  # .mp4 or .webm
anicraft-cli gif ball-anim.anicraft --out ball.gif --scale 0.5 --overwrite yes
```

## Useful commands

List them all with `anicraft-cli commands`: there are 240.

- **Drawing:** `draw.rect | ellipse | star | line | path {d} | brush | freehand`, `file.import` (SVG, PNG, JPG or sound).
- **Symbols:** `modify.convert_to_symbol {name, kind: graphic|movie_clip|button}`, `modify.transform`, `library.*`.
- **Timeline:**
  - frames and keys: `timeline.insert_frame {frame, count?}`, `timeline.insert_keyframe`;
  - tweens: `timeline.create_motion_tween`, `timeline.create_tween` (classic), `timeline.create_shape_tween`;
  - easing: `timeline.set_easing {easing}`.
- **Motion tweens:**
  - keys: `motion.set_key {property: x|y|scale_x|scale_y|rotation|skew|alpha|brightness|tint…, value}`;
  - motion paths: `motion.set_path {d}` with `motion.orient`.
- **Rigs:** `bone.add {from, to}`, `bone.pose`, `bone.solve`.
- **Camera:** `camera.add`, `camera.set {x, y, zoom, rotation}`.
- **Export:**
  - formats: `file.export_video | export_lottie | export_html | export_svg | export_gif | export_png_sequence | export_sprite_sheet`;
  - publish: `publish.settings_set` then `file.publish` writes all formats at once.

## MCP

`craft_mcp.py run anicraft calls.json` gives these tools:
- `anicraft_commands`;
- `anicraft_run {command, params}`;
- `anicraft_run_script {steps}`;
- `anicraft_document`;
- `anicraft_render {frame (0-based), scale}`, which returns a PNG; save it with `save_image`.

## Checks before delivering

- Render the first, middle and last frames and look at them.
- Check that Lottie files play: open them in the site's player or a test page.
- Check that the MP4 has the right fps and length (`ffprobe`).
- Keep the `.anicraft` source next to the exports.
