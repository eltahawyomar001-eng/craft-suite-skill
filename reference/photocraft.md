# photocraft — photocraft-cli 0.9.0 (c699e3cda, 2026-10-14)

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`photocraft-cli --help`)

```
photocraft-cli: headless Photocraft

USAGE:
  photocraft-cli convert <in> <out> [--format <ext>] [--quality <1-100>] [--tiff-layers] [--tga-bits <24|32>] [--dpx-bits <8|10|12|16>]
      Convert between formats (.pcraft, .psd, .png, .jpg, .tif, .webp, .exr, …).
      TIFF output is flat unless --tiff-layers keeps the layers (Photoshop layer data).
      --quality sets the JPEG or WebP quality; a WebP written with a quality is lossy, without one lossless.
      --tga-bits sets a TGA's bits per pixel: 32 writes the alpha channel (or else the transparency) as
      its alpha, 24 none. Without it: 32 with an alpha channel or transparency, else 24.
      --dpx-bits sets a DPX's bits per sample. Without it: 8 for an 8-bit document, else 16.
  photocraft-cli info <file> [--compact]
      Print the document as JSON (size, mode, depth, layer tree).
  photocraft-cli run (<file> | --new <json>) --cmd <id> [--params <json>] [--cmd …] [--out <file>] [--format <ext>] [--quality <1-100>] [--tiff-layers] [--tga-bits <24|32>] [--dpx-bits <8|10|12|16>]
      Open a file, run engine commands in order, save the result. Each --params
      applies to the preceding --cmd. Prints each command's JSON result.
  photocraft-cli batch --actions <actions.json|set.atn> [--action <name>] --in <dir> --out <dir> [--format <ext>] [--quality <1-100>] [--in-place] [--tiff-layers] [--tga-bits <24|32>] [--dpx-bits <8|10|12|16>]
      Apply an action list to every image in a directory. A Photoshop Actions file (.atn) is a
      set: its action --action names plays, as below. JSON steps are [id, params] pairs,
      {"command": id, "params": {…}} objects or bare ids, as a recorded action or droplet stores them
      (a list, or wrapped in {"actions": …}, {"steps": …} or a droplet). An Actions set (the Actions
      panel's actions.json, {"actions": [{"name", "steps"}…]}) plays the action --action names (needed
      when the set holds more than one) with the whole set loaded, so its steps can play other actions
      of the set. An --out folder that is the --in folder is refused, as the results would replace
      the originals; --in-place allows it.
  photocraft-cli droplet <file.pcdroplet> <file-or-dir>… [--out <dir>]
      Run a droplet (File › Automate › Create Droplet) on images and folders.
  photocraft-cli commands [--json] [--filter <text>]
      List the engine command registry.
  photocraft-cli mcp [--bridge <127.0.0.1:port>] [--control-token <64-hex> | --control-token-file <path>]
      [--automation-read-root <dir>] [--automation-write-root <dir>]
      Run the MCP server on stdio (headless engine, or bridge to a running `photocraft --control <port>`).
  photocraft-cli serve [--port <port>] [--control-token <64-hex> | --control-token-file <path>]
      [--automation-read-root <dir>] [--automation-write-root <dir>]
      Keep one headless session open and answer JSON lines ({"id","method","params"}) on stdio,
      or on 127.0.0.1:<port>. Methods: engine.execute, jobs.list/cancel, engine.commands,
      doc.open/new/place/save/exportLayers/exportDataSets/importDataSets/inspect/render/select/close, session.list, batch, methods
      (docs/control-protocol.md#headless-server).

  photocraft-cli <subcommand> --help (or -h) prints this text. A flag the subcommand doesn't take is
  an error.
```

## MCP tools (`craft_mcp.py tools photocraft`)

- command_batch(steps, stop_on_error): Run several engine commands in one call, in order (fewer round trips). Returns {completed, failed, results:[{ok, result|error}]}; stops at the first error unles
- command_list(enabled_only, filter): List engine commands. Returns a JSON array (no wrapper object) of {id, label, menu: [path], shortcut: string|null, params: doc string, enabled: bool, disabledRe
- command_run(id, params, wait): Run an engine command by id with JSON params (see command_list). Returns the command's JSON result. Long commands (filters, Content-Aware Fill/Scale, Photomerge
- control_call(method, params): Bridge mode: call any control-protocol method (docs/control-protocol.md) with raw params.
- doc_close(index): Close a document (default: the active one) without saving.
- doc_export(dpxBits, format, index, path, quality, tgaBits, tiffLayers): Export the document to another format (same as doc_save with an explicit path/format).
- doc_export_data_sets(data_sets, dir, format, index, naming): Export every data set of the document as its own flattened file beneath the write root (the capability-scoped Export Data Sets). The batch is planned first, so 
- doc_export_layers(dir, format, index, prefix, quality, visible_only): Export each exported layer of the document as its own file beneath the write root (the capability-scoped Layers to Files). A file that already exists is an erro
- doc_import_data_sets(delimiter, index, path): Import a data set CSV from the read root into the document (the capability-scoped Import Variable Data Sets).
- doc_inspect(index): Document state as JSON: layer tree (top to bottom), history, selection, active layer.
- doc_new(background, depth, height, mode, name, width): Create a new document (defaults: 1920x1080 RGB 8-bit white).
- doc_open(path): Open an image or document file and make it active. Returns index, size and import warnings.
- doc_place(center, fit, index, path, scale): Place a file into the document as a Smart Object layer (Place Embedded), reading `path` beneath the read root. `scale` (percent), `fit` and `center` are the com
- doc_render_preview(index, max_side): Render the flattened document and return it as a PNG image (bridge mode: window screenshot).
- doc_save(dpxBits, format, index, path, quality, tgaBits, tiffLayers): Save the document. `.pcraft` is the lossless native format (incremental); other extensions (psd, png, jpg, tif, webp, exr, …) export. Without `path` only a PSD,
- doc_select(index): Make the document at `index` active.
- jobs_cancel(job): Cancel a background job by id (or every running job when `job` is omitted). The document is left unchanged.
- jobs_list(): List background jobs: running ones with progress (0-1), message and elapsed time, then the last few that ended (state done|failed|cancelled with their result or
- render_preview(index, max_side): Render a bounded flattened PNG preview (bridge mode: app window screenshot).
- session_list(): List open documents (index, name, size, dirty) and the active index.
- ui_inspect(): Bridge mode: full UI state of the live app (tool, panels, views, dialogs, windows). For the menu tree, call `control_call` with method `ui.menu.list`.
- ui_menu_invoke(id): Bridge mode: activate a menu item by id.
- ui_pointer(button, events, modifiers): Bridge mode: send pointer events (document coordinates) to the active tool; with a Color Picker open they sample the image into it instead.
- ui_screenshot(max_side): Bridge mode: screenshot of the live app window as PNG.
- ui_set(fields): Bridge mode: change UI state (tool, panels, dock, zoom, center, fit, theme, brush settings; see `fields`). Unknown fields are an error.

Find engine commands: `craft_mcp.py commands photocraft --grep <word>` (ids + parameter docs).
