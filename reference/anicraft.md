# anicraft — anicraft-cli 0.2.1

Generated 2026-11-17 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`anicraft-cli --help`)

```
AniCraft CLI — headless animation engine

USAGE:
  anicraft-cli info <file|--sample>
  anicraft-cli render <file|--sample> --out <frame.png> [--frame N] [--scale S]
  anicraft-cli render-seq <file|--sample> --out-dir <dir> [--from A] [--to B] [--scale S]
  anicraft-cli gif <file|--sample> --out <anim.gif> [--from A] [--to B] [--scale S] [--overwrite yes]
  anicraft-cli commands
  anicraft-cli run <file|--sample> <script.json> [--save <out.anicraft>]
  anicraft-cli exec <file|--sample> <command.id> [<json-params>] [--save <out.anicraft>]
  anicraft-cli new --out <file.anicraft> [--width W] [--height H] [--fps F]
  anicraft-cli bench [--layers N] [--shapes N] [--frames N]   performance probe (use --release)
  anicraft-cli bench --check yes         the default scenario against the budgets in
                                         docs/performance.md; fails when one is missed
  anicraft-cli serve [file|--sample]     JSON-lines on stdin/stdout:
        {"id":1,"cmd":"draw.rect","params":{"x":10,"y":10,"w":50,"h":50}}
  anicraft-cli mcp [file|--sample]       Model Context Protocol server on stdin/stdout,
                                         for AI assistants (see docs/mcp.md)
  anicraft-cli --version

  --plugins <folder>   loads the WebAssembly plug-ins in a folder first (also the
                       ANICRAFT_PLUGINS environment variable); see docs/plugins.md.
                       Without it, headless runs use no plug-ins, so they are repeatable.

Frames on the command line are 1-based, as in the timeline.
```

## MCP tools (`craft_mcp.py tools anicraft`)

- anicraft_commands(filter): Lists the commands anicraft_run accepts: id, label, menu, shortcut, a summary of their params, and whether they change the document. Optionally only those whose
- anicraft_run(command, params): Runs one command (see anicraft_commands) with its params and returns its result, plus the document revision and current frame. Commands that would lose work or 
- anicraft_run_script(steps): Runs commands in order and returns each result. Stops at the first error and says which step failed; the steps before it stay done (undo them with edit.undo).
- anicraft_document(): The open document: stage size and frame rate, scenes, the current scene's layers and keyframes, library symbols, and the current scene, frame, layer and selecti
- anicraft_render(frame, scale): A frame of the current scene as a PNG picture, exactly as exported. `frame` is 0-based (default: the current frame); `scale` defaults to 0.5 of the stage size.

Find engine commands: `craft_mcp.py commands anicraft --grep <word>` (ids + parameter docs).
