# ~/craft-suite — the ArtCraft Crafting Apps, owned and ready to drive

Everything needed to use the Craft apps (VectorCraft, LightCraft, PhotoCraft,
PdfCraft, FilmCraft, DesignCraft, EffectCraft, GridCraft, CADCraft, DeckCraft,
SoundCraft, WordCraft, FigCraft, AniCraft, TextureCraft, MaterialCraft) from any
project, by you or by an agent.

| Path | What |
|---|---|
| `repos/<app>` | git clones of **your forks** (`origin`), with `upstream` = storytold |
| `bin/<app>/<version>/` | the verified macOS CLI for each app; `bin/<app>/current` → latest |
| `~/.local/bin/<app>-cli` | PATH links to the current CLIs |
| `downloads/` | release zips + SHA256SUMS kept for audit |
| `projects/` | finished work produced with the suite (e.g. `colibri-brand/`) |
| `MASTER_PROMPT.md` | paste-in prompt for any chat/agent: how to run a creative job with the suite |
| `MASTER_PROMPT_build-the-skill.md` | paste-in prompt for Codex or any terminal agent: rebuild this whole setup and skill from scratch (scripts, driver, recipes and tests included) |
| `.suite-repos` | the repo list the scripts use |
| `repos/opentoonz` | clone of OpenToonz (`origin` = opentoonz/opentoonz) — the 2D animation app; source of truth for its file formats and FX |
| `apps/opentoonz/` | OpenToonz.app + `portablestuff/` (portable install, no sudo); `~/.local/bin/opentoonz-cli` wraps its headless tools |
| `projects/toonz/` | OpenToonz projects (scenes, drawings, renders) made with the suite |

## Scripts

```bash
./fork-all.sh        # fork every suite repo into your GitHub (backs off on GitHub's fork limit; re-runnable)
./clone-forks.sh     # clone/fetch your forks into repos/ (origin = fork, upstream = storytold)
./install-clis.sh    # install/update CLIs: SHA-256 checked against the release's SHA256SUMS
                     # and Apple Developer ID team DJ6XS33FX8 required; failures are refused
./sync.sh            # all of the above in one go: sync forks with upstream, pull, update CLIs,
                     # and reinstall OpenToonz when a newer release is out
./install-opentoonz.sh [vX.Y.Z]   # OpenToonz from its GitHub release; SHA-256 checked against
                                  # GitHub's asset digest (upstream doesn't code-sign it)
```

2D animation always goes through OpenToonz: build scenes with
`~/.claude/skills/craft-suite/scripts/toonz.py`, render with tcomposer
(`opentoonz-cli render scene.tnz out/`). See the skill's
`recipes/2d-animation-opentoonz.md`.

## Using it from Claude

- **Claude Code (any project):** the user skill `craft-suite` is installed at
  `~/.claude/skills/craft-suite/` and loads automatically when a task needs
  design/media/documents. Or just ask: "use the craft suite to …".
- **claude.ai / other chats:** upload `craft-suite-skill.zip` (this folder) as
  a skill, or paste `MASTER_PROMPT.md` and your brief.

Driver: `python3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py
{tools|commands|run|call} <app> …` — talks MCP to any of the CLIs.

## Licences

The apps are Apache-2.0 (see each repo). ArtCraft's logos and the apps' own
icons are trademarks licensed only unmodified inside their repositories — don't
reuse them in your products. Fonts you add must be licensed (e.g. SIL OFL).
