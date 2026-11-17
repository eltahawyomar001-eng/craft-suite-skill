# soundcraft — SoundCraft CLI 0.7.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`soundcraft-cli --help`)

```
soundcraft-cli info FILE                       audio file or .scraft summary
soundcraft-cli convert IN OUT [--bit-depth 16|24|32f] [--rate HZ] [--normalize]
soundcraft-cli run [--in S.scraft | --demo] [--cmd ID[=JSON]]… [--bounce OUT] [--start T --end T] [--save S.scraft] [--inspect]
soundcraft-cli script FILE [--in S | --demo] [--save S] [--bounce OUT]   (one `ID JSON` per line)
soundcraft-cli commands [FILTER]               list commands
soundcraft-cli describe ID                     one command's details
soundcraft-cli app [--port P] METHOD [JSON]     call a running app's control channel
soundcraft-cli mcp [--connect PORT] [--demo] [--automation-read-root DIR] [--automation-write-root DIR]
                                                MCP server on stdio. The two roots confine every file the
                                                agent's commands read (open, import, presets) and write
                                                (save, bounce, export) to those folders, links followed;
                                                a root left out grants none of its access. They run the
                                                in-process server, so they conflict with --connect.
soundcraft-cli parity [--write PATH]            parity report (markdown)
soundcraft-cli plugins                          list built-in plugins
```

## MCP tools (`craft_mcp.py tools soundcraft`)

- list_commands(filter): List SoundCraft commands (id, label, menu path, shortcut, params doc, enabled).
- execute(command, params): Run one command by id with JSON params. Returns the command's result.
- batch(calls, keep_going): Run several commands in order; stops at the first error unless keep_going.
- inspect_session(detail): The whole session as JSON: tracks (clips, inserts, sends, automation), busses, markers, groups, selection, transport.
- new_session(name, sample_rate, template): Start a new session (optionally the built-in demo).
- open_session(path): Open a .scraft session file.
- save_session(path, replace): Save the session (path required the first time; replace: true to save over another existing file).
- import_audio(at, path, track): Import an audio file (WAV, AIFF, FLAC, MP3, OGG, AAC/M4A, ALAC, CAF) onto a new or existing track.
- bounce_mix(bit_depth, end, format, normalize, path, start): Render the mix to an audio file. Returns peak dBFS and integrated LUFS.
- parity(): Feature-parity report against the incumbent's menu catalog.
- screenshot(path): APP_ONLY. Screenshot the app window (PNG).
- ui_inspect(): APP_ONLY. UI state: front window, panels, layout rectangles of tracks, dialogs.
- ui_set(state): APP_ONLY. Set UI state fields, e.g. {"window": "Mix"}.
- menu_invoke(path): APP_ONLY. Invoke a menu item like a click (may open its dialog), e.g. "Track > New...".
- click(button, count, x, y): APP_ONLY. Click at window coordinates (points).
- drag(to_x, to_y, x, y): APP_ONLY. Drag with the primary button.
- key(alt, cmd, ctrl, key, shift): APP_ONLY. Press a key with modifiers.

Find engine commands: `craft_mcp.py commands soundcraft --grep <word>` (ids + parameter docs).
