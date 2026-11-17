# deckcraft — deckcraft-cli 0.7.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`deckcraft-cli --help`)

```
usage: deckcraft-cli info FILE
       deckcraft-cli render (FILE | --sample) [--slide N | --all] [--scale S] [--edit] OUT
       deckcraft-cli render-transition FILE --slide N --t T[,T...] [--width PX] OUT.png
       deckcraft-cli convert IN OUT
       deckcraft-cli run [--in FILE | --sample] [--cmd ID[=JSON]]... [--save OUT] [--export OUT] [--print]
       deckcraft-cli commands [FILTER]
       deckcraft-cli describe COMMAND
       deckcraft-cli app [--port PORT] COMMAND [JSON] | --method METHOD [JSON]
       deckcraft-cli mcp [--connect PORT] [--sample]
       deckcraft-cli links | --version

Community: https://discord.gg/artcraft  ·  https://getartcraft.com/apps/deckcraft
```

## MCP tools (`craft_mcp.py tools deckcraft`)

- list_commands(filter): Every command (id, label, ribbon/menu place, shortcut, parameter summary, whether it is enabled now). Filter by a substring of id or label.
- run_command(command, params): Run any command by id with JSON parameters. This is how everything is done: slide.new, shape.insert, text.set, format.bold, shape.fill, design.theme, transition
- batch(commands, keepGoing): Run commands in order; stops at the first error unless keepGoing. Returns each result.
- new_presentation(blank, theme): Start a new presentation (one title slide). Optional theme: DeckCraft, Harbor, Ember, Meadow, Nocturne, Paper, Coral Reef, Slate.
- open_presentation(path): Open a .deckcraft or .pptx file by path.
- save_presentation(path): Save the active presentation (.deckcraft or .pptx by extension).
- export(all, dpi, format, frame, includeHidden, layout, path, perPage, scale, slide, slides, textLayer): Export slides: png/jpeg (one slide, or all with all:true), pptx, deckcraft, outline text, or pdf (slides, notes pages or handouts).
- inspect_document(): Slides (index, id, title, layout, shape count, transition, animations, notes), sections, theme, layouts, media and the selection.
- inspect_slide(index): One slide's shapes with ids, kinds, boxes [x,y,w,h], placeholder types, text, fills, tables, charts; plus background, transition, animations, notes.
- render_slide(edit, scale, slide): Render a slide to a PNG image and return it, to check your work visually.
- add_slide(body, layout, title): Insert a slide after the current one with a layout (title, titleAndContent, sectionHeader, twoContent, comparison, titleOnly, blank, contentWithCaption, picture
- go_to_slide(index): Make a slide current (shape commands act on the current slide).
- add_shape(fill, h, line, preset, text, w, x, y): Insert a preset shape (rect, roundRect, ellipse, triangle, diamond, rightArrow, chevron, star5, heart, cloud, wedgeRectCallout, line, straightConnector1… see sh
- add_text_box(align, color, h, size, text, w, x, y): Insert a text box. Height grows to fit the text.
- set_text(id, text): Replace a shape's text (keeps its first run's formatting). Leading tabs set bullet levels.
- insert_picture(data, h, name, path, w, x, y): Insert a picture from a file path or base64 data, optionally at a box.
- insert_table(cols, data, h, rows, w, x, y): Insert a table with rows×cols and optional cell text (data: rows of strings).
- insert_chart(categories, series, title, type): Insert a chart (column, bar, line, pie, doughnut, area, scatter, stackedColumn…) with categories and series.
- select(ids): Select shapes by id (formatting commands then act on them).
- pointer(events, mods): Drive the active tool with pointer events in slide points: down/drag/up/move/doubleclick, exactly like the mouse (draws, moves, resizes, rotates, places the car
- select_tool(preset, tool): Pick the pointer tool: select, textBox, shape (with preset), pen, highlighter, eraser — or a preset name.
- key(key, mods): Press a key as on the keyboard: text editing keys (arrows, Backspace, Enter, Tab), nudges, and shortcuts (cmd+B…).
- type_text(text): Type text into the text being edited (or into the selected shape).
- screenshot(): Screenshot of the whole DeckCraft window (UI included). Desktop app only (`deckcraft-cli mcp --connect PORT`).
- call_app(method, params): Call any control-channel method (ui.click, ui.set, ui.dialog.*, ui.inspect…). Desktop app only (`deckcraft-cli mcp --connect PORT`).

Find engine commands: `craft_mcp.py commands deckcraft --grep <word>` (ids + parameter docs).
