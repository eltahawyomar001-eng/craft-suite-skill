# Recipe: photos and raster images (LightCraft, PhotoCraft)

## LightCraft — develop and grade (non-destructive)

One-shot (fastest):
```bash
lightcraft-cli render in.jpg -o out.jpg --size 2048 \
  --set light.exposure=0.3 --set light.contrast=12 --set color.vibrance=14
lightcraft-cli render in.dng -o out.webp --preset <id> --opt colorSpace=displayP3
```
Batch several commands:
```bash
lightcraft-cli run --import ~/Photos/shoot develop.auto app.export path=/abs/out.jpg longEdge=1600
```
Session (MCP) when you need to look between steps: start with the files as
arguments (`craft_mcp.py run lightcraft calls.json --mcp-args '/abs/photo.jpg'`)
or `--mcp-args '--library DIR'` to keep edits. Discover controls with
`craft_mcp.py commands lightcraft --grep develop`.

Grading a rendered asset (e.g. a logo render) for warmth/depth worked well with:
contrast +12, highlights −8, blacks −6, vibrance +14, clarity +6, dehaze +4,
split-tone highlights hue 38 / sat 8, shadows hue 160 / sat 7, vignette −16.

## PhotoCraft — layered pixel work (Photoshop-like)

Use it for compositing, masks, retouching, PSD in/out, text on images, and
pixel exports at exact sizes (store screenshots, sprites, textures).
Start every task with discovery:
```bash
python3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py tools photocraft
python3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py commands photocraft --grep layer
photocraft-cli --help        # batch verbs (convert/run/…)
```
Then script it as a calls.json session: open/new document → layers → filters
→ export, saving the native file next to the export. Read every exported image.

## Replacing handwritten text in a photo

See `recipes/photo-text-replace.md` (measured pen, paper and camera match,
PhotoCraft content-aware fill or line-period erase). Everyday images only.

## Game sprites and textures

- Draw vector sprites in VectorCraft (one artboard per frame or sprite), export
  PNG at the needed scales (`export {format: png, scale: 2}`), then pack/adjust
  in PhotoCraft if you need effects or a single atlas.
- Keep a manifest (name → size → pivot) alongside the exports for the engine.
