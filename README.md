# craft-suite skill

An agent skill that makes real design, media, animation, audio and document
files with the ArtCraft "Crafting Apps" (VectorCraft, FigCraft, PhotoCraft,
PdfCraft, AniCraft and the rest). It drives each app through its command-line
tool and its built-in MCP server, without opening any app window. It also
covers OpenToonz for hand-drawn 2D animation, an offline audio pipeline, and
Concat for short vertical video.

The skill was built and tested on macOS. `SKILL.md` is what the agent reads.

| Path | What |
|---|---|
| `SKILL.md` | the skill: which app fits which job, how to drive it, the working rules |
| `recipes/` | tested step-by-step methods (logos and icons, CAD, animation, audio, video …) |
| `reference/` | each app's real CLI and MCP interface, generated from the installed tools |
| `scripts/` | the MCP driver (`craft_mcp.py`), the OpenToonz scene builder, audio and video helpers |
| `suite/` | the macOS installers and wrappers (a copy of `~/craft-suite`): verified CLI install, sync, OpenToonz, audio, Concat |
| `MASTER_PROMPT.md` | a paste-in prompt for running a creative job with the suite |
| `WINDOWS_SETUP.md` | a paste-in prompt that installs and adapts the skill on Windows |

## Install on macOS (Claude Code)

```bash
git clone https://github.com/eltahawyomar001-eng/craft-suite-skill.git ~/.claude/skills/craft-suite
mkdir -p ~/craft-suite && cp -R ~/.claude/skills/craft-suite/suite/. ~/craft-suite/
~/craft-suite/install-clis.sh        # verified CLIs (SHA-256 + Apple Developer ID); needs the GitHub CLI, signed in
```

Then restart Claude Code and ask, for example: "use the craft suite to make an
app icon set for my app".

## Install on Windows

Open `WINDOWS_SETUP.md` and follow the instructions at the top. You send the
prompt to your agent, and it does the rest. No GitHub account is needed.

## Licences

The Crafting Apps are Apache-2.0. ArtCraft's logos and the apps' own icons are
trademarks: never reuse or adapt them. Use only fonts you're allowed to use.
