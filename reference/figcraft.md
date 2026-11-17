# figcraft — figcraft-cli 0.6.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`figcraft-cli --help`)

```
figcraft-cli — FigCraft without a window

USAGE:
  figcraft-cli info <file> [--json]
  figcraft-cli export <file> -o <out> [--format png|jpg|svg|webp|pdf|fig] [--scale N] [--page NAME] [--node ID|NAME]
                      [--bleed LENGTH] [--crop-marks] [--bleed-marks] [--cmyk]
  figcraft-cli convert <in> <out>
  figcraft-cli render <file> -o <out.png> [--scale N] [--page NAME]
  figcraft-cli run <script.json|script.jsonl> [--in <file>] [--out <file>]
  figcraft-cli commands [--json] [--filter TEXT]
  figcraft-cli mcp [--attach PORT]
  figcraft-cli plugin publish <folder> --server ws://host:port/[?key=KEY]
  figcraft-cli perf [--layers N[,N...]] [--instances N[,N...]]
  figcraft-cli help | --help | --version

Every subcommand takes --no-system-fonts (or set FIGCRAFT_NO_SYSTEM_FONTS=1): text uses only the
fonts built into FigCraft, for renders that match on every machine. Otherwise installed fonts are
indexed the first time text is laid out, as in the app.

Files: .figcraft (native), .json (FigCraft or REST API file JSON), .fig (best effort; `info` lists what
wasn't imported), .svg, .png/.jpg/.webp/.gif/.bmp (open as an image layer). `export` writes one file
per top-level frame into the <out> directory, or one file when <out> has an image extension or --node
is given (`fig`, or an <out> ending in .fig: the whole file as .fig, experimental; other apps may
not open every file); PDFs take print options (a bleed like 3mm or 0.125in,
crop and bleed marks, CMYK colour). `run` executes a JSON array (or JSON lines) of
{"command": id, "params": {...}} in a headless session and prints one JSON result line per step.
`plugin publish` sends a plugin folder (figcraft-plugin.json, its module, an optional assets/ folder)
to a figcraft-server's plugin directory as a new version; the server's key comes from the address or
the FIGCRAFT_SERVER_KEY environment variable (which keeps it out of the shell history).
See docs/cli.md and docs/mcp.md.
```

## MCP tools (`craft_mcp.py tools figcraft`)

- list_commands(filter): List FigCraft commands: id, label, menu path, shortcut, whether it is undoable, and a parameter description. Every menu item, panel action and shortcut is a com
- run_command(command, params): Execute one FigCraft command by id with JSON params (ids and params from list_commands). Mutating commands are one undo step each; a failing command leaves the 
- batch(commands, label): Run several commands in order as ONE undo step (engine `command.batch`). If any command fails, everything is rolled back and the error names the failing step. R
- create_node(height, index, name, parent, path, props, text, type, width, x, y): Create a layer (engine `node.create`) and return its id and inspected properties. Coordinates are page units, y down; x/y are relative to the parent frame (the 
- set_properties(ids, props): Set properties on one or more layers as one undo step (engine `node.set`). Keys: name, visible, locked, opacity (0-1), blend, x, y (relative to the parent frame
- inspect_document(allPages, depth): The active document as JSON: name, path, dirty flag, current page, selection, the current page's layer tree (id, name, type, x/y relative to the parent frame (g
- get_node(depth, id): One layer as JSON (same fields as inspect_document) with its children to `depth`.
- select(ids): Replace the selection with `ids` (switching to their page). An empty array deselects everything. Most commands act on the selection when no `ids` are passed.
- export(bleed, bleedMarks, cmyk, contentsOnly, cropMarks, format, ids, includeBoundingBox, path, scale, size, svgIdAttribute, svgOutlineText, svgSimplifyStroke): Export layers (default: the selection, else every top-level layer of the current page) as png, jpg, svg, webp or pdf at `scale`, or the whole file as `fig` (exp
- screenshot(ids, maxSize, scale, window): Look at the design: renders the given layers (or the whole current page, with its background) to PNG and returns it as image content, plus its size and the scal
- open_file(path, variables): Open a .figcraft or .json document (FigCraft or REST API file JSON), a .fig file (best effort, with `warnings` for what wasn't imported), an .svg (becomes vecto
- save_file(path): Save the active document as a .figcraft file. `path` is required the first time (an untitled document has no path); later saves reuse it.
- undo(): Undo the last change (one command, batch or gesture). Returns {undone: bool}.
- redo(): Redo the last undone change. Returns {redone: bool}.
- pointer(alt, cmd, kind, pressure, pressureTo, shift, steps, to, tool, x, y): Drive the canvas with the mouse in page coordinates, exactly as a user would with the current tool: click to select, drag to move/resize/marquee, or draw with a
- key(alt, cmd, key, shift): Press a key or shortcut as if typed on the canvas: a menu shortcut (e.g. {"key":"G","cmd":true} groups, {"key":"A","alt":true,"shift":false} …), a tool key (R, 
- type_text(id, text): Type into a text layer. With `id`, starts editing that layer with all of its text selected (so the typed text replaces it), types, then stops editing. Without `
- inspect_ui(): UI state: current tool, view (zoom, centre), status, panels, timings and the app's windows (`windows`: id, title, files) when attached to the app; headless repo

Find engine commands: `craft_mcp.py commands figcraft --grep <word>` (ids + parameter docs).
