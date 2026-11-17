# effectcraft — effectcraft-cli 0.10.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`effectcraft-cli --help`)

```
usage: effectcraft-cli <info|commands|exec|run|props|get|set|render-frame|render|script|mcp> [args] [--json]
  info                                     project + engine summary
  commands [--filter TEXT] [--enabled]     list engine commands
  exec <command-id> [--params JSON]        run one engine command (exec --list: list them, as `commands`)
  run <id> <json> [<id> <json> ...]        run several commands in order
  props <comp> <layer> [--flat] [--time S] a layer's property tree with paths
  get <comp> <layer> <path> [--time S]     read a property
  set <comp> <layer> <path> <value> [--time S] [--expression E]
  render-frame [--comp C] [--time S | --frame N] [--max-side PX | --scale K] [--out F.png] [--transparent]
  render [--comp C] --out FILE [--format F] [--start S] [--end S] [--work-area] [--fps N]
         [--resolution full|half|third|quarter|K] [--quality best|draft] [--channels rgb|rgba]
         [--jpeg-quality N] [--bitrate KBPS] [--prores PROFILE] [--audio auto|on|off]
         [--profile main|main10] [--level auto|4.1] [--rate-control bitrate|quality] [--video-quality N]
         [--keyint FRAMES] [--webm-codec vp9|av1] [--audio-bitrate KBPS] [--opus-app audio|voice] | --queue
                                           (formats h264|hevc|av1|prores|webm|png|jpeg|tiff|exr|gif|wav|aiff;
                                           --profile..--keyint: HEVC / AV1, --audio-bitrate/--opus-app: WebM Opus)
                                           a relative --out is relative to the working directory
  render/render-frame --template T.ectemplate [--values V.json]   render one template instance
  bench [--comp C] [--time S] [--scale K] [--n N] [--play N] [--gpu [--adv3d]]   per-layer/effect render timings;
                                           --play N renders N consecutive frames with/without the layer cache;
                                           --gpu compares CPU and GPU ms/frame for every comp at Full and Half
  bench --ops [--small] [--layers N] [--comps N] [--footage N]
                                           everyday operations on a large generated project: startup, open,
                                           save, auto-save, edits + undo/redo, timeline, Project panel
  script FILE.jsx [F.ecproj] | --eval CODE run JavaScript with the After Effects-style object model
                                           (app.project, comps, layers, properties…); prints writeLn
                                           output and the result; errors exit 1 with file:line:col
  mcp [--autosave | --bridge PORT]         MCP server (JSON-RPC over stdio); --autosave preserves unsaved headless work
      [--automation-read-root DIR] [--automation-write-root DIR]
                                           confine the agent's file access: reads under a read or write root,
                                           writes under a write root (each repeatable); scripts are refused
options: --project F.ecproj | --demo | --empty   --save | --save-as F   --bridge PORT   --json   --gpu
<comp>: id or name, '-' = active comp; <layer>: id, '#n' or name; <value>: JSON or bare string
```

## MCP tools (`craft_mcp.py tools effectcraft`)

- list_commands(enabled_only, filter, schemas): List engine commands: id, label, menu path, shortcut, `params` doc (e.g. `{name?, width?, height?, frameRate?, duration? (s)}`) and whether it can run now (`why
- describe_command(command, id): One command in full: id, label, menu path, shortcut, the `params` doc, a JSON Schema of its parameters (`schema`: properties, required, additionalProperties) an
- execute_command(command, id, params): Run any engine command by id with JSON params; edits are undoable. Examples: comp.new {"name":"Main","width":1920,"height":1080,"frameRate":30,"duration":5}; la
- run_script(code, name): Run JavaScript with an After Effects-style scripting object model (app, app.project, items.addComp, comp.layers.addSolid/addText/addShape/addNull/addCamera/addL
- get_project(): Project overview: file path, dirty flag, bit depth, every item (id, name, type Composition/Footage/Solid/Folder, size, duration, layer count), the active comp i
- get_comp(comp): A composition: id, name, size, frame rate, duration, work area, background and its layers top to bottom (id, index, name, type, in/out/start seconds, blend mode
- get_layer(comp, depth, flat, layer, time): A layer's property tree (transform, masks, effects, text, shape contents, ...): leaf properties have a `path` usable with get_property/set_property/add_keyframe
- get_property(comp, layer, path, time): Read one property: type, value at `time` (comp seconds; default the current time), whether it is animated, its keyframes (time, value, in/out interpolation) and
- set_property(comp, expression, layer, path, time, timeBase, value): Set a property. Without `time`: sets the static value (or a key at the current time if already animated). With `time`: adds/replaces a keyframe there, turning t
- add_keyframe(comp, interpolation, keys, layer, path, time, timeBase, value): Add keyframes to a property (turns the stopwatch on): one with `time` (+ optional `value`, default the current value) or many with `keys: [{time, value}]`, then
- add_effect(comp, effect, layer, values): Apply an effect to a layer and optionally set its parameters in one undoable call. `effect` is an id (`ec.blur.gaussian`) or After Effects name (`Gaussian Blur`
- list_effects(filter): The effect registry: id, After Effects name, category, GPU and 32-bpc support. Narrow with `filter` (id, name or category text). Apply with add_effect.
- list_fonts(query, rescan, variable): The font families text layers can use, bundled and installed on this machine: family, styles, origin (bundled / system / user), whether it is a variable font an
- get_state(): Where things stand: the editor state (active comp, current time, selected layers/keys/items, open comps, tool, work area) plus what this build can do (`app`: ve
- render_frame(comp, inline, max_side, path, time, transparent): Render a composition frame (default: the active comp at the current time) and return it as a PNG image, longest side `max_side` (default 960, 0 = full size). `p
- open_project(demo, new, path): Open a project: `path` to an .ecproj file, `demo: true` for the built-in demo project, or `new: true` for an empty project. Returns the project overview.
- save_project(path): Save the project to its current file, or to `path` (Save As, .ecproj).
- undo(steps): Undo the last `steps` edits (default 1). Returns the remaining undo stack.
- redo(steps): Redo `steps` undone edits (default 1).
- history(goto): The branching undo history (History panel): without arguments lists every state {index, id, label, parent, depth (0 = working line, >0 = branch), current, futur
- script_ui(action, result, value, widget, window): Drive ScriptUI windows that scripts opened (dialogs, palettes, dockable panels). action `list` (default): open windows; `get`: a window's control tree (type, na
- batch(atomic, label, steps): Run several engine commands in one call as ONE undo step (engine.batch). Later steps can use earlier results: a string param "$N" or "$N.key" is step N's result
- command_list(enabled_only, filter, schemas): List engine commands: id, label, menu path, shortcut, `params` doc (e.g. `{name?, width?, height?, frameRate?, duration? (s)}`) and whether it can run now (`why
- command_run(id, params): Run any engine command by id with JSON params; edits are undoable. Examples: comp.new {"name":"Main","width":1920,"height":1080,"frameRate":30,"duration":5}; la
- render_preview(comp, max_side, time, transparent): Render a composition frame (default: the active comp at the current time) and return it as a PNG image, longest side `max_side` (default 960, 0 = full size). Us
- command_batch(steps, stop_on_error): Run commands in order, returning each result or error. Stop at the first error by default; stop_on_error: false continues. Each edit has its own undo step; use 
- doc_inspect(): Inspect the project overview and active composition (null when no composition is active).

Find engine commands: `craft_mcp.py commands effectcraft --grep <word>` (ids + parameter docs).
