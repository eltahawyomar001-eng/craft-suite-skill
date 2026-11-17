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
| `WINDOWS_SETUP.md` | the steps an agent follows to install the skill on Windows (see below) |
| `windows/` | `install_clis.py`: the verified Windows installer for the apps' CLIs |

## Install on macOS (Claude Code)

```bash
git clone https://github.com/eltahawyomar001-eng/craft-suite-skill.git ~/.claude/skills/craft-suite
mkdir -p ~/craft-suite && cp -R ~/.claude/skills/craft-suite/suite/. ~/craft-suite/
~/craft-suite/install-clis.sh        # verified CLIs (SHA-256 + Apple Developer ID); needs the GitHub CLI, signed in
```

Then restart Claude Code and ask, for example: "use the craft suite to make an
app icon set for my app".

## Install on Windows

You need Windows 10 or 11 and an AI agent with a terminal (Claude Code works
best). No GitHub account is needed. Send the agent this one message, and it
does the rest:

```text
Please set up the "craft-suite" skill on this Windows PC for me, from start to
finish, without asking me questions along the way.

1. If git isn't installed, install it: winget install --id Git.Git -e --source winget --accept-package-agreements --accept-source-agreements
2. Clone https://github.com/eltahawyomar001-eng/craft-suite-skill.git into
   %USERPROFILE%\.claude\skills\craft-suite (it's public, no GitHub account
   needed). If you aren't Claude Code, use your own skills folder instead.
3. Open WINDOWS_SETUP.md in that folder and carry out every phase in it. I
   approve everything it lists under "What is already approved".
4. Only stop if a download fails its checksum or signature check, or if
   Windows needs me to click Yes on a permission prompt.
5. When you're done, tell me in plain words what works, and remind me to
   restart you.
```

The agent installs the apps' Windows command-line tools with
`windows/install_clis.py`, which checks each download against the release's
SHA-256 sums and its signature. It then runs a few test jobs and reports. Most
of the time goes into downloading about 1.4 GB.

## Licences

The Crafting Apps are Apache-2.0. ArtCraft's logos and the apps' own icons are
trademarks: never reuse or adapt them. Use only fonts you're allowed to use.
