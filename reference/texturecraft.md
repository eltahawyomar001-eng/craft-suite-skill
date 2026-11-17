# texturecraft — TextureCraft 0.6.1 (34a1961 2026-11-12)

Generated 2026-11-17 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`texturecraft-cli --help`)

```
texturecraft-cli: headless TextureCraft

USAGE:
  texturecraft-cli --version
  texturecraft-cli info <project.tcraft | mesh file | builtin:<id>>
      Texture sets, layers, triangles, materials and the UV report, as JSON.
  texturecraft-cli commands [--filter <text>]
      List the engine commands (id, label, params).
  texturecraft-cli run <input> <command-id> [params-json] [-o <out.tcraft>]
      Run one command and print its JSON result; -o saves the project.
  texturecraft-cli batch <script.json>
      Run [{"id", "params"}, ...] or {"open": <input>, "steps": [...], "save": <out.tcraft>}.
  texturecraft-cli bake <input> [-o <out.tcraft>] [--resolution <px>] [--maps <id,id,...>]
      Bake mesh maps for every texture set (a project is saved in place without -o).
  texturecraft-cli export <input> <dir> [--preset <name>] [--format <ext>] [--padding <mode>] [--size <px>]
      Export textures (default preset: Document channels + Normal + AO).
  texturecraft-cli render <input> <out.png> [--size <W>x<H>] [--view 3d|2d] [--camera <name>] [--yaw <deg>]
                   [--pitch <deg>] [--samples <n>] [--bounces <n>] [--cpu]
      Render the viewport to PNG (needs a GPU or software adapter); --camera looks through a
      camera saved in the project (camera.add); --samples path traces it instead (Rendering
      mode), on the GPU when it has compute shaders, else (or with --cpu) on the CPU.
  texturecraft-cli new <mesh file | builtin:<id>> <out.tcraft> [--resolution <px>] [--sample]
      New project; --sample bakes and applies a smart material to every texture set. The
      sample's mesh maps are baked at the resolution up to 1024 px (most of the file's size),
      so a 2048 sample project is as large as a 1024 one.
  texturecraft-cli mcp [--bridge <port>] [--token <token>] [--read-root <dir>] [--write-root <dir>]
      MCP server on stdio: headless (file access only below the roots), or bridged to
      `texturecraft --control <port>`. --automation-read-root / --automation-write-root are
      the same as --read-root / --write-root (mcp and serve).
  texturecraft-cli serve [--port <port>] [--read-root <dir>] [--write-root <dir>]
      JSON lines ({"id","method","params"}) on stdio, or on 127.0.0.1:<port> with a token.

<input> is a .tcraft project, a mesh file (.glb .gltf .fbx .dae .usd .usda .usdc .usdz .abc .obj .ply .stl)
or builtin:<id> (material_ball, sphere, cube, rounded_cube, cylinder, torus, plane, crate, udim_plane).
See docs/control-protocol.md.
```

## MCP tools (`craft_mcp.py tools texturecraft`)

- bake(cpu, maps, resolution, ts): Bake mesh maps (ambient occlusion, curvature, thickness, …) for generators and smart materials. Rays run on the GPU when there is one (`cpu: true` forces the CP
- bake_mesh_add(cage, path): Add a high-definition mesh for baking (path relative to the read root), or with `cage: true` set the bake cage. Files next to a .gltf or USD layer (buffers, bas
- command_batch(steps): Run several commands in order: steps [{id, params}]. Stops at the first error. Returns {completed, results, failed: {index, id, error} | null}; a failed batch i
- command_list(filter): List engine commands: id, label, menu path, shortcut, params doc and whether it can run now.
- command_run(id, params): Run an engine command by id with JSON params (see command_list). Runs with defaults, never opens a dialog. Commands given host paths (file.open, file.save, reso
- material_load(path): Add a smart material from a .tcmat file (relative to the read root) above the selection. Returns its layer.
- material_save(layer, name, path): Save a layer or folder (default: the selected one) as a smart material file (.tcmat) below the write root.
- mesh_export(format, path): Export the mesh with its textures (obj, glb, usda, usdc or usdz; path relative to the write root). Returns {path, textures?}.
- mesh_import(path, resolution): New project from a mesh file (path relative to the read root): one texture set per material. Returns the session; import warnings are in the session log.
- mesh_reimport(path, preserveStrokes): Reimport the project's mesh from a file (path relative to the read root) or, without a path, from the project's own copy. Texture sets map by material index; `p
- paint_stroke(color, hardness, height, metallic, points, roughness, size, viewport): Paint a stroke with the paint tool on the selected layer (or its mask target): sets the brush material (color, roughness, metallic, height) and size/hardness, t
- project_new(mesh, name, resolution, template): Start a new project on a built-in mesh (one texture set per material, each with an empty paint layer). Returns the session.
- project_open(path): Open a .tcraft project or a mesh file (path relative to the read root). Returns the session.
- project_save(path): Save the project as .tcraft (path relative to the write root; omit to save to its own file).
- resource_import(path): Import an image (png, jpg, tga, tif, bmp, webp, exr, hdr; path relative to the read root) as a project resource. Returns its name, for command_run layer.add.ima
- session_inspect(): The whole session as JSON: project, mesh, texture sets (resolution, channels, baked maps), the layer stack top to bottom (fill sources, masks, effects, painted 
- textures_export(dir, format, padding, preset, size, ts): Export textures with a preset into a folder relative to the write root. Returns the written files and warnings.
- ui_inspect(): Bridge mode: the app's UI state (panels, windows, mode, layout, viewport rect, toasts).
- ui_menu_invoke(id): Bridge mode: activate a menu item by id like a click (may open a window). ui.menu.list lists ids.
- ui_screenshot(): Bridge mode: PNG of the whole app window (downscaled to 2048 px a side at most).
- viewport_render(bounces, cpu, height, pitch, samples, view, width, yaw): Headless: render the 3D view (or the 2D UV view) as a PNG image, up to 2048 px a side. Camera yaw/pitch apply to this render only. In bridge mode use viewport_s
- viewport_screenshot(view): Bridge mode: PNG of the live app's 3D or 2D viewport.

Find engine commands: `craft_mcp.py commands texturecraft --grep <word>` (ids + parameter docs).
