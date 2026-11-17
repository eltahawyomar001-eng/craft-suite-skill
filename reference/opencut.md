# opencut: open-source CapCut alternative (OpenCut-app/OpenCut), status

Checked 2026-11-07. Clone: `~/craft-suite/repos/opencut` (origin = the user's fork
eltahawyomar001-eng/OpenCut, upstream = OpenCut-app/OpenCut, MIT).

## Status: not drivable by an agent yet

- The main repo is a ground-up rewrite (Rust core, GPUI desktop shell, web app
  stub). Its README lists an Editor API, an MCP server, headless mode (batch
  rendering) and a scripting tab as coming, none shipped. Last upstream commit
  when checked: 2026-09-24.
- The usable version is `OpenCut-app/opencut-classic` (archived): a browser-only
  Next.js editor that renders in the browser. No CLI, no MCP, no headless export.
  It runs at https://opencut.app for hand editing.

Until OpenCut ships headless rendering or MCP, **Concat is the engine for
short-form video** (`reference/concat.md`). Do not build OpenCut from source on
this Mac (disk is tight and nothing headless would come out of it).

## What to check after each `~/craft-suite/sync.sh`

```bash
git -C ~/craft-suite/repos/opencut log --oneline -15
grep -n -i -E "mcp|headless|cli|batch" ~/craft-suite/repos/opencut/README.md
ls ~/craft-suite/repos/opencut/apps ~/craft-suite/repos/opencut/crates
gh api repos/OpenCut-app/OpenCut/releases --jq '.[0].tag_name' 2>/dev/null
```

When a release ships an MCP server or a headless render command: add an
installer like `install-concat.sh`, map it in `scripts/craft_mcp.py`
(`MCP_SERVERS`), test it the way `reference/concat.md` was tested, and rewrite
this file.
