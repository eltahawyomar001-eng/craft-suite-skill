# 3D materials and texturing: MaterialCraft → TextureCraft → Blender

Use this for anything that needs a real surface on a 3D object:
- product and packaging mockups;
- props and game assets;
- character skins;
- stone, metal, fabric or wood;
- foil, emboss and paper stock on mockups;
- AR/USDZ models.

| Part of the job | App |
|---|---|
| A tileable, tweakable material (brushed gold, linen, marble, leather, rust) | **MaterialCraft** (node graph, `.sbs`) |
| Putting materials on a specific mesh: baking, edge wear, masks, hand-painted marks, decals | **TextureCraft** (`.tcraft`) |
| Scene, lighting, camera, final beauty render, turntables | **Blender** headless (`Blender -b -P script.py`) |
| Flat artwork that becomes a texture or mask (logo foil, label, print) | **VectorCraft** export PNG |

Tested on 2026-11-17: MaterialCraft 0.4.1, TextureCraft 0.6.1 and Blender 5.2, on an Apple M5.

## 1. MaterialCraft: author the material

```bash
materialcraft-cli new pbr gold.sbs --size 1024 --name BrushedGold   # templates: empty, pbr, atomics
materialcraft-cli nodes --filter noise                               # node library: ids, ports, params
materialcraft-cli info gold.sbs                                      # graphs, nodes, outputs (JSON)
materialcraft-cli render gold.sbs gold-ball.png --size 1024x1024 --hq --scene material_ball
materialcraft-cli export gold.sbs maps/ --size 2048 --format png     # every output: baseColor, normal, roughness, height…
```

- **Graph editing** works best through MCP. Run `craft_mcp.py run materialcraft calls.json --root WORKDIR`, with paths relative to the root.
  - Build with `package_open`, then `library_list` / `node_add` / `node_connect` / `node_param`.
  - Check with `view_render` (`hq: true`, or `view: "2d"` with a node for one output).
  - Finish with `outputs_export` and `package_save`.
- **Graph inputs** can be overridden at cook time: `--set roughness=0.4 --set tint="#aa7744"`.
- **Speed:** an HQ material-ball render takes under 1 s, on the CPU with no GPU needed.
- **Look at the render** before exporting maps, as with every Craft output.

## 2. TextureCraft: texture a mesh

```bash
texturecraft-cli new model.glb prop.tcraft --resolution 2048          # or builtin:material_ball|rounded_cube|crate|…
texturecraft-cli bake prop.tcraft --resolution 2048                   # AO, curvature, thickness… for smart materials
texturecraft-cli render prop.tcraft prop.png --size 1600x1600 --yaw 35 --pitch 20   # --samples 128 path-traces
texturecraft-cli export prop.tcraft tex/ --format png                 # PBR set per texture set
```

MCP route (`craft_mcp.py run texturecraft calls.json --root WORKDIR`). Tested steps:
1. `project_new {mesh, resolution}` or `mesh_import {path}`.
2. Optionally `bake`.
3. Add materials:
   - `material_load {path: x.tcmat}` for a smart material.
   - For MaterialCraft maps: `resource_import` each PNG, then `command_run` a fill layer that uses them (see `command_list`, filter `layer.add`).
4. `paint_stroke {points, color, roughness, metallic, height, size}` for hand-painted marks.
5. `textures_export {dir, format}` writes one file per channel, e.g. `rounded_cube_Box_baseColor.png`, `_metallic`, `_roughness`, `_height`, `_normal`.
6. `mesh_export {format: glb|usdz}` writes a model with its textures.
7. `viewport_render` (use `save_image` in the calls) and `project_save`.

A GPU render at 768 px took 2.4 s.

## 3. Blender: scene and final render

Use the exported maps in a Principled BSDF:
- Base colour in sRGB.
- Metallic, roughness and height as **Non-Color**.
- Normal map through a Normal Map node. If the lighting looks inverted, the green channel convention differs: flip G.

Load a textured GLB with `bpy.ops.import_scene.gltf`. Follow the existing Blender pattern in `~/craft-suite/projects/cd-crest-upwork/source/blender_cards.py`:
- the Standard view transform for brand-true colours;
- a bright-ish world so metals have something to reflect;
- area lights;
- a Track-To camera;
- a `.blend` saved next to the PNG.

## Gotchas

- **The `.mcmat` hand-off is broken between these versions.** MaterialCraft 0.4.1 `material_export` writes version 2; TextureCraft 0.6.1 reads only version 1. A `.mcraft` package fails to load too. Hand over PNG maps instead, and re-test after `~/craft-suite/sync.sh` updates either app.
- **MCP file access is confined to `--root`.** The CLIs take normal paths.
- **`.tcraft` files are large**: about 37 MB at 1024 px with baked maps. Keep them in project folders, not git.
- **Check sizes per target.** Web/AR GLB textures should be 1024 to 2048 px; print mockups render at 2000 px or more in Blender.
