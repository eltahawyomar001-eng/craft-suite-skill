# vectorcraft — vectorcraft-cli 0.12.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`vectorcraft-cli --help`)

```
vectorcraft-cli — VectorCraft automation

USAGE:
  vectorcraft-cli mcp [--connect ADDR | --headless] [--automation-read-root DIR] [--automation-write-root DIR]
      Run the MCP server on stdio. Default: connect to a running app at 127.0.0.1:7979
      (vectorcraft --control 7979), falling back to a headless in-process session.
      --automation-read-root / --automation-write-root confine the files the agent's commands read
      (open, place, relink, library loads…) and write (save, export, package, library saves…) to
      DIR, links followed; a root left out grants none of its access. They imply --headless: a
      running app enforces its own (vectorcraft --control PORT --automation-read-root DIR …).

  vectorcraft-cli run [--in FILE] [--cmd ID [--params JSON]]... [--export FILE]... [--scale N]
      Headless batch: open FILE (any readable format) or start a new document, run commands in
      order, export each FILE in the format its extension picks (see Writable formats). Prints one
      JSON result per step.

  vectorcraft-cli commands
      Print the command catalogue as JSON.

  vectorcraft-cli convert IN OUT [--scale N] [--artboard I | --range R] [--outline-text] [--decimals N] [--replace-lossy] [--editing-data] [--ai-version 7|pdf] [--hidden-objects layer|omit|visible] [--transparent-images flatten|omit]
      Open IN (any readable format) and export OUT in the format its extension picks (see Writable
      formats). --artboard is 0-based, --range 1-based ("1-3,5"); a PDF gets every artboard
      unless one of them is given, EPS the bounds of the art, the other formats the first artboard.
      Live effects are kept, and hidden layers and objects (written hidden in SVG and PSD), with
      SVG's data-* attributes; --outline-text writes SVG text as paths, --decimals sets SVG's coordinate
      precision (1–7, default 3). OUT may not be IN when reading
      IN left things out (hidden text, art or layers it could not read; the notes say which) unless
      --replace-lossy is given. --editing-data opens a .ai from its editing copy even where that
      draws differently from its PDF part (which can be older), as long as it can be read. The
      result has the export's warnings, and importWarnings for what reading IN left out.
      --ai-version 7 writes a .ai as the legacy version 7 (layers, groups and type kept; one file
      per artboard, OUT-<artboard>.ai when there are several; default pdf, PDF-compatible), with
      --hidden-objects (default layer: a hidden layer above each layer's hidden objects; omit;
      visible), --transparent-images (default flatten, with the art under them; omit) and
      --outline-text (type as outlines instead of text).

  vectorcraft-cli info FILE
      Print a JSON summary: the import warnings (what didn't come in as it was, such as an EPS
      read from its preview and why), title, colour mode, units, artboards, object counts by
      kind, fonts.

  vectorcraft-cli bench FILE [--size WxH] [--iters N]
      Render FILE (any readable format) fitted to WxH (default 2880x1800) and print ms per frame
      (warm), multithreaded and single-threaded.

  vectorcraft-cli perf [--paths N] [--deep]
      Check the performance budgets (render, pan, hit test, save/load, SVG, Pathfinder, handle
      and segment drags) on a synthetic N-path document (default 50000). Exits non-zero if a
      budget is exceeded, unless the report says the machine is busy. --deep also times work with
      no budget yet and prints memory use (the working set on Windows), with the peak so far on
      Windows and Linux.

Readable formats: .vectorcraft, .drawcraft, .svg, .svgz, .pdf, .ai, .ait, .png, .jpg, .jpeg, .gif, .webp, .tif, .tiff, .bmp, .psd, .psb, .vctemplate, .dxf, .emf, .wmf, .eps, .af, .afdesign, .afpub
Writable formats: .vectorcraft, .svg, .svgz, .pdf, .ai, .png, .jpg, .gif, .webp, .tif, .bmp, .vctemplate, .txt, .dxf, .eps, .emf, .wmf, .tga, .psd
```

## MCP tools (`craft_mcp.py tools vectorcraft`)

- command_list(brief, enabled_only, filter, menu, query): Discover command ids, labels, parameter descriptions and enabled state. Returns an array. The whole catalogue is large: narrow it with filter (or query), menu, 
- command_run(id, params): Run an engine command by id with its JSON params. Command parameters follow the registry's descriptions.
- command_batch(atomic, label, steps, stop_on_error): Run steps in order; each edit is its own undo step, or with atomic:true the whole batch is one (named `label`, else after its first edit). A step's id is a comm
- doc_inspect(childLimit, depth): Summary of the active document, including artboards, layer tree, selection and history.
- render_preview(artboard, max_side): Render an artboard (default the first) as inline PNG without changing the document. max_side defaults to 1024, limited to 1..4096.
- ui_inspect(): Inspect the connected desktop interface; returns a tool error in headless mode.
- ui_screenshot(): Capture the connected desktop window as inline PNG; requires a running desktop app.
- list_commands(brief, enabledOnly, filter, menu, query): List VectorCraft commands (id, label, menu path, shortcut, parameter description, enabled state). Every editing action is a command; run any of them with run_co
- run_command(command, params): Execute any VectorCraft command by id with JSON params (see list_commands for ids and params). Examples: {"command":"object.group"}, {"command":"object.align","
- inspect_document(childLimit, depth): Summary of the active document: artboards, layer tree (ids, names, kinds, bounds, fill/stroke), selection, undo history, current tool and default paint. On a la
- inspect_ui(): UI state of the running desktop app: tool and options, panels, dialogs, view (zoom/center), window, documents, perf. Desktop app only.
- select_tool(tool): Switch the active tool (as clicking it in the Tools panel). Ids: selection, directSelection, groupSelection, pen, rectangle, roundedRectangle, ellipse, polygon,
- pointer_gesture(events, mods, tool): Drive the active tool with mouse events in document coordinates, exactly like the mouse would (e.g. a rectangle drag: down at (100,100), drag to (200,150), up a
- draw_path(cap, closed, d, dash, effects, fill, join, name, opacity, points, stroke, strokeWidth): Create a path from points ([[x,y],…] or [{x,y,in?:[x,y],out?:[x,y]},…] with Bézier handles) or SVG path data `d`, then apply optional paint, stroke dash/cap/joi
- draw_shape(cap, cx, cy, dash, effects, fill, height, join, name, opacity, points, radius, radius1, radius2, rotation, shape, sides, stroke, strokeWidth, width, x, x1, x2, y, y1, y2): Create a live shape and apply optional paint. rectangle/ellipse: x, y, width, height (rectangle: radius = corner radius). polygon: cx, cy, radius, sides. star: 
- set_paint(fill, ids, stroke, strokeWidth): Set fill, stroke and/or stroke weight on the selection (or `ids`) and as the default for new art.
- press_key(key, mods): Send a key press with modifiers, e.g. {key:"Z", mods:{cmd:true}} (undo), {key:"Escape"}, {key:"Enter"}. In the desktop app it goes through the real keyboard pat
- type_text(text): Type text into the focused widget (text tool, dialog field). Desktop app only.
- invoke_menu(command, params): Invoke a menu item by its command id (same ids as list_commands, including UI-only commands like view.zoomIn or window.* in the desktop app).
- open_panel(panel): Open a panel in the desktop app's dock by id (layers, swatches, stroke, align, pathfinder, transform, …; case-insensitive, display labels like "Layers" work too
- screenshot(artboard, path, scale, window): Render the active artboard to PNG and return it as an image (optionally also saving it to `path`). With window:true (desktop app only) captures the whole app wi
- open_file(path): Open a file as a new, active document: .vectorcraft, .drawcraft, .svg, .svgz, .pdf, .ai, .ait, .png, .jpg, .jpeg, .gif, .webp, .tif, .tiff, .bmp, .psd, .psb, .v
- save_file(path): Save the active document with the engine's document.save: by default to its own file in its own format (native .vectorcraft unless it was opened from or saved a
- export(artboard, format, options, outlineText, path, range, scale, selection): Export the active document with the engine's document.export (the same bytes in the app and headless), in any format of the `format` enum: vectors (svg/svgz wit
- add_text(color, fit, fitMinPercent, font, height, justify, mode, path, pathEffect, size, text, vertical, width, x, y): Create point type at (x, y) (the first baseline), area type when width/height are given (`fit` autoHeight grows the frame to the text, shrinkText scales the tex
- apply_effect(effect, ids, params): Append a live effect (Effect menu) to the selection or `ids`. Omit `effect` to get the catalogue (ids, parameters, defaults). Examples: stylize.dropShadow {x, y
- pathfinder(ids, operation): Combine the selected (or `ids`) objects destructively, back to front: unite, minusFront, intersect, exclude, divide, trim, merge, crop, outline, minusBack. For 
- transform(copy, dx, dy, ids, origin, reflect, rotate, scale, scaleX, scaleY, shear): Move, rotate, scale, reflect or shear the selection (or `ids`); several may be combined and run in that order. Angles in degrees (counter-clockwise), scale in %
- create_graph(categories, csv, height, rows, series, type, width, x, y): Create a graph (graph tools) in the plot rectangle. Data as `csv` (first row: empty cell then series names; then one row per category: label, values…) or `serie
- text_wrap(ids, invert, offset, release): Make the selected (or `ids`) objects wrap objects: area type below them in the same layer flows around them (offset in pt, invert = flow inside). `release: true
- undo(): Undo the last change (Edit → Undo).
- redo(): Redo the last undone change (Edit → Redo).

Find engine commands: `craft_mcp.py commands vectorcraft --grep <word>` (ids + parameter docs).
