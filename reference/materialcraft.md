# materialcraft — materialcraft-cli 0.4.1 (65f7bfd 2026-11-12)

Generated 2026-11-17 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`materialcraft-cli --help`)

```
materialcraft-cli: headless MaterialCraft

USAGE:
  materialcraft-cli --version
  materialcraft-cli info <package.sbs | sample>
      Graphs, nodes, outputs and cook results, as JSON.
  materialcraft-cli commands [--filter <text>]
      List the engine commands (id, label, params).
  materialcraft-cli nodes [--filter <text>] [--category <text>]
      List the node library (ids, ports, parameters).
  materialcraft-cli run <input> <command-id> [params-json] [-o <out.sbs>]
      Run one command and print its JSON result; -o saves the package.
  materialcraft-cli batch <script.json>
      Run [{"id", "params"}, ...] or {"open": <input>, "steps": [...], "save": <out.sbs>}.
  materialcraft-cli new <template> <out.sbs> [--size <px>] [--name <name>]
      A new package with one graph from a template (empty, pbr, atomics).
  materialcraft-cli cook <input> [--graph <index>] [--set <input>=<value>]... [--full]
      Cook a graph and print per-node timings and errors.
  materialcraft-cli export <input> <dir> [--graph <index>] [--set <input>=<value>]... [--format <ext>]
                   [--depth 8|16|32] [--size <px>] [--pattern <p>]
      Cook at full size and write every output (png, jpg, tga, tif, bmp, webp, exr, hdr).
  materialcraft-cli render <input> <out.png> [--size <W>x<H>] [--view 3d|2d] [--scene <id>] [--node <id>]
                   [--yaw <deg>] [--pitch <deg>] [--graph <index>] [--set <input>=<value>]... [--full]
                   [--tiling <n>] [--hq [--displacement <radii>]]
      Render the material on a 3D scene (rounded_cube, cube, sphere, cylinder, plane, torus,
      material_ball), or one node's output (--view 2d), to PNG. No GPU needed. The height output
      raises the surface; --hq is a beauty render with a finer mesh, ambient occlusion and a key light.
  materialcraft-cli mcp [--bridge <port>] [--token <token>] [--read-root <dir>] [--write-root <dir>]
      MCP server on stdio: headless (file access only below the roots), or bridged to
      `materialcraft --control <port>`. --automation-read-root / --automation-write-root are
      the same as --read-root / --write-root (mcp and serve).
  materialcraft-cli serve [--port <port>] [--read-root <dir>] [--write-root <dir>]
      JSON lines ({"id","method","params"}) on stdio, or on 127.0.0.1:<port> with a token.

<input> is an .sbs package or `sample` (the built-in atomic sample). Packages save as native SBS. --set gives a graph input a value
(JSON, e.g. `--set roughness=0.4 --set tint="#aa7744"`) before cooking. See docs/control-protocol.md.
```

## MCP tools (`craft_mcp.py tools materialcraft`)

- bitmap_import(name, path): Embed an image (path relative to the read root) as a bitmap resource. Returns its name, for a `bitmap` node's `resource` parameter.
- command_batch(steps): Run several commands in order: steps [{id, params}]. Stops at the first error. Returns {completed, results, failed: {index, id, error} | null}; a failed batch i
- command_list(filter): List engine commands: id, label, menu path, shortcut, params doc and whether it can run now.
- command_run(id, params): Run an engine command by id with JSON params (see command_list). Runs with defaults, never opens a dialog. Commands given host paths are disabled: use package_o
- graph_new(name, size, template): Add a new graph to the package from a template and open it. Returns {graph, name}.
- library_list(category, filter): The node library: every node's id, label, category, input and output ports and parameters (id, default, range, enum options). Filter by text or category.
- material_export(graph, path, size, values): Cook a graph at full size and write it as a portable .mcmat material (cooked maps, exposed inputs, source package) to a path relative to the write root, for Tex
- node_add(at, connectFrom, def, params): Add a node to the open graph (optionally wired from another node's output). Returns {id}.
- node_connect(from, fromPort, to, toPort): Wire an output port of one node into an input port of another (replacing what fed that input).
- node_param(id, param, value): Set one parameter of a node.
- outputs_export(colorSpaces, depth, dir, format, graph, outputs, pattern, size): Cook a graph at full size and write every output (base color, normal, roughness, …) into a folder relative to the write root. Returns the written files.
- package_open(path): Open an .sbs or .mcraft package (path relative to the read root). Returns the session; `package.warnings` lists unsupported content (missing nodes are kept as p
- package_save(path): Save the package (path relative to the write root; omit to save to its own file). Writes .sbs XML with adjacent resources/ or a self-contained .mcraft ZIP. In b
- session_inspect(): The whole session as JSON: package, graphs, the open graph's nodes (definition, parameters, base parameters, ports, cook errors, timings, mean values), connecti
- ui_input(events): Bridge mode: synthesize mouse, keyboard and text input in the app window (clicks, drags between node ports, scrolling, shortcuts, typing). Positions are window 
- ui_inspect(): Bridge mode: the app's UI state (panels, windows, graph view camera, node rectangles on screen, toasts).
- ui_menu_invoke(id): Bridge mode: activate a menu item by id like a click (may open a window); returns an error while a dialog or prompt blocks it. ui.menu.list lists ids and which 
- ui_screenshot(): Bridge mode: PNG of the whole app window (downscaled to 2048 px a side at most).
- view_render(displacement, full, height, hq, node, pitch, port, scene, tiling, view, width, yaw): Headless: render the material on the 3D view's scene, or a node's output (view 2d), as a PNG up to 2048 px a side. In bridge mode use view_screenshot.
- view_screenshot(view): Bridge mode: PNG of the live app's 3D or 2D view.

Find engine commands: `craft_mcp.py commands materialcraft --grep <word>` (ids + parameter docs).
