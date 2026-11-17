# designcraft — designcraft-cli 0.8.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`designcraft-cli --help`)

```
usage: designcraft-cli run [--in FILE | --sample] [--cmd ID[=JSON]]... [--page N] [--scale S] [--pdf-options JSON] [--export OUT] [--all-pages DIR]
         (--page, --scale and --pdf-options apply to the exports that follow them)
       designcraft-cli commands [FILTER]
       designcraft-cli describe COMMAND
       designcraft-cli script [FILE|-] [--in FILE | --sample] [--connect PORT] [--save OUT] [--export OUT] [--keep-going]
       designcraft-cli app [--port PORT] COMMAND [JSON] | --method METHOD [JSON]
       designcraft-cli mcp [--connect PORT] [--sample]
       designcraft-cli perf [--pages N] [--runs N] [--strict]
       designcraft-cli bench FILE [--runs N]
       designcraft-cli links
       designcraft-cli --version

Community: https://discord.gg/artcraft  ·  https://getartcraft.com/apps/designcraft  ·  https://github.com/storytold/designcraft
```

## MCP tools (`craft_mcp.py tools designcraft`)

- list_commands(enabledOnly, filter): List DesignCraft commands: id, label, menu path, shortcut, parameter description and whether it can run right now. Every user-visible action is a command (frame
- execute(command, params): Run any DesignCraft command by id with JSON params (ids and params from list_commands). Examples: {"command":"frame.create","params":{"rect":[36,36,576,300],"co
- batch(commands, script): Run several commands in order, stopping at the first error. Returns each result; on failure also the failing index and message (earlier commands stay applied; u
- inspect_document(): Summary of the active document: settings, pages (index, name, bounds, margins, columns), spreads with items (id, kind, bounds, fill, stroke, story), stories (id
- get_story(frame, story): Full text of a story plus its length, frames, paragraph count, line count and overset position (length and positions are UTF-8 byte offsets, the unit text.selec
- set_story_text(frame, story, text): Replace the whole text of a story (keeps the first paragraph's and character's formatting). Use \n for paragraph breaks. Identify the story by `story` id or by 
- new_document(bleed, columns, facingPages, gutter, height, margins, pages, preset, sample, title, width): Create a new document and make it active. Sizes are in points (72 pt = 1 in). sample:true opens the multi-page magazine sample instead.
- open_document(path): Open a .designcraft file as a new, active document.
- save_document(path): Save the active document in the native .designcraft format.
- place_image(base64, frame, name, path, spread, width, x, y): Place an image (PNG, JPEG, WebP, GIF, TIFF) from a file `path` or `base64` data. It goes into `frame` (or the selected empty/graphic frame), otherwise into a ne
- render_page(bleed, page, path, scale): Render one page of the active document (printing items only, like Preview) and return it as a PNG image. Optionally also write it to `path`.
- export_png(page, path, scale): Export one page as a PNG (or JPEG if the path ends in .jpg) file. Returns the path and pixel size.
- screenshot(path): Capture the whole app window (menus, panels, canvas) and return it as a PNG image. Optionally also keep it at `path`. Desktop app only (`designcraft-cli mcp --c
- select_tool(tool): Switch the active tool (as clicking it in the Tools panel). Ids: selection, directSelection, type, rectangleFrame, ellipseFrame, polygonFrame, rectangle, ellips
- pointer(events, mods, tool): Drive the active tool with mouse events, exactly like the mouse would. Coordinates are spread points (space "doc", default) or, in the desktop app, screen point
- key(alt, cmd, ctrl, key, shift): Press a key with modifiers, e.g. {key:"Z", cmd:true} (undo), {key:"Escape"}, {key:"Enter"}, {key:"Left", shift:true}. In the desktop app it goes through the rea
- type_text(text): Type text at the text insertion point, independently of the active tool, or into the focused dialog field in the desktop app. Put a caret first with pointer (to
- click(alt, button, cmd, count, ctrl, shift, x, y): Click at a screen point (egui points, top-left of the window = 0,0) through the real pointer path: reaches menus, panels, flyouts and dialogs. Find coordinates 
- drag(alt, cmd, shift, steps, toX, toY, x, y): Press at (x, y), move to (toX, toY) in `steps` moves and release, in screen points through the real pointer path. Desktop app only (`designcraft-cli mcp --conne
- menu_list(): The menu bar tree (menus, entries as cmd:/ui: command ids, separators, submenus). Desktop app only (`designcraft-cli mcp --connect PORT`).
- ui_inspect(): UI state: active tool, panels, view (zoom, origin), canvas rect in screen points, window size, documents, open dialog, perf. Desktop app only (`designcraft-cli 
- ui_set(baselineGrid, brightness, fit, frameEdges, guides, page, panel, rulers, screenMode, textThreads, zoom): Change UI state: panel to open, brightness, rulers/guides/frameEdges/baselineGrid/textThreads, screenMode, zoom, page (1-based), fit (page|spread). Desktop app 
- dialog_set(field, value): Set a field of the open dialog (see ui_inspect → dialog for its fields). Desktop app only (`designcraft-cli mcp --connect PORT`).
- dialog_confirm(): Press OK in the open dialog. Desktop app only (`designcraft-cli mcp --connect PORT`).
- dialog_cancel(): Press Cancel in the open dialog. Desktop app only (`designcraft-cli mcp --connect PORT`).

Find engine commands: `craft_mcp.py commands designcraft --grep <word>` (ids + parameter docs).
