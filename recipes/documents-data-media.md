# Recipe: documents, data and media apps

PdfCraft · DesignCraft · DeckCraft · WordCraft · GridCraft · CADCraft ·
FilmCraft · EffectCraft · SoundCraft · FigCraft

These share one pattern. Always do the three discovery steps first — the apps
are young and evolve weekly, so read the live interface instead of guessing:

```bash
<app>-cli --help                                                   # batch verbs and formats
python3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py tools <app>      # MCP tools
python3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py commands <app> --grep <topic>
```
`reference/<app>.md` (generated from the installed CLI) has the same
information offline.

Then:
1. Prefer a one-shot verb if one exists (`convert`, `render`, `run …`).
2. Otherwise write a calls.json session: new/open document → commands
   (`command_run` / `run_command` with ids from `commands`) → save native →
   export the deliverable format(s).
3. Verify: export a preview PNG/PDF page and look at it; for data files, read
   them back (`info`/inspect tools) and check values.

Typical uses
- **PdfCraft**: merge/split, fill or flatten forms, annotate, extract text or
  pages, export pages to images (deck handouts, invoices, reports).
- **DesignCraft**: multi-page layout from text + images (one-pagers,
  brochures, menus); reads IDML.
- **DeckCraft**: pitch decks / presentations from an outline; reuse a master.
- **WordCraft**: DOCX documents (specs, letters, reports).
- **GridCraft**: XLSX/CSV with formulas and charts (financial models, game
  balancing tables).
- **CADCraft**: 2D plans, technical drawings, DXF for laser cutting.
- **FilmCraft**: assemble clips, trims, titles → MP4 (trailers, app previews).
- **EffectCraft**: motion graphics and compositing (animated logos, UI motion).
- **SoundCraft**: multitrack sessions, mix and bounce. To *make* sound effects,
  UI sounds or music use the audio pipeline instead: `recipes/audio-sfx-and-music.md`.
- **FigCraft**: UI screens and components (mock-ups, store screenshots).
