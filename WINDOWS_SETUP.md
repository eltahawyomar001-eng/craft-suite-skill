# Craft Suite on Windows: setup prompt

## Read this first (for the person using the prompt)

**What this does.** You paste the prompt below into an AI agent that can run
commands on your Windows PC. Claude Code works best; Codex, Gemini CLI or
Cursor's agent also work. The agent then:

- gets the `craft-suite` skill;
- installs the Windows command-line tools of the ArtCraft "Crafting Apps",
  checking every download;
- adapts the parts of the skill that were written for macOS;
- proves the skill works with small test jobs.

The Crafting Apps are free, open-source rewrites of the classic creative
tools: VectorCraft (Illustrator), FigCraft (Figma), PhotoCraft (Photoshop),
PdfCraft (Acrobat), AniCraft (Animate) and more. With the skill installed,
the agent can make real logos, icons, UI screens, PDFs, documents,
animations and video from a plain request, without opening the apps.

**What you need**

- **Windows 10 or 11**, x64 or ARM64.
- **An agent with a terminal.** Claude Code on Windows also needs Git for
  Windows.
- **Git and Python 3.11 or newer.** The agent installs either one if it's
  missing, with winget, after asking you.
- **No GitHub account.** The skill repo,
  `github.com/eltahawyomar001-eng/craft-suite-skill`, is public, and the
  agent downloads the apps through GitHub's public pages. If you were sent
  `craft-suite-skill.zip` instead, that works too.
- **Disk space.** About 2 GB for the apps. The optional audio pipeline
  needs about 15 GB more, and its music model really wants an NVIDIA GPU.

Nothing here costs money.

**How to use it**

1. Open your agent in your home folder (`C:\Users\<you>`).
2. Check the settings under "PROMPT START". `SKILL_SOURCE` already points to
   the repo; change it only if you're using the zip.
3. Copy everything from "PROMPT START" to the end and send it as one
   message.
4. When it's done, restart the agent so it loads the skill. Then ask for real
   work, for example: "use the craft suite to make an app icon set for my
   app".

=============================== PROMPT START ===============================

## Settings

```
SKILL_SOURCE = https://github.com/eltahawyomar001-eng/craft-suite-skill.git   # public repo,
                                                          # or the full path to craft-suite-skill.zip
SKILL_DIR    = %USERPROFILE%\.claude\skills\craft-suite   # Claude Code.
                                                          # Codex: %USERPROFILE%\.codex\skills\craft-suite
SUITE_DIR    = %USERPROFILE%\craft-suite                  # apps, downloads, test projects
APPS         = vectorcraft figcraft photocraft lightcraft pdfcraft wordcraft gridcraft
               deckcraft designcraft cadcraft effectcraft filmcraft soundcraft
               anicraft texturecraft materialcraft
OPENTOONZ    = yes   # hand-drawn 2D animation; its installer needs one admin prompt
CONCAT       = no    # short-form vertical video (CapCut-style)
AUDIO        = no    # ACE-Step, LMMS, Surge XT, jfxr, Audacity: large, slow, untested on Windows
```

## Your job

Install the `craft-suite` agent skill on this Windows PC and make it work
here.

The skill was built and tested on macOS. It drives the ArtCraft "Crafting
Apps" through two interfaces of each app:

- the app's command-line tool, `<app>-cli`;
- its built-in MCP server (`<app>-cli mcp`).

It never opens an app window. The apps are open source (Apache-2.0), published
by `storytold` on GitHub.

Every app release ships `<app>-<version>-windows-<arch>-portable.zip`. The
apps' Windows packaging script puts `<app>-cli.exe` in that zip, next to the
GUI app.

The skill's `suite/` folder holds the macOS installers and wrapper scripts.
Read them to see what each Windows version has to do; don't run them.

Your job has three parts:

1. Install those CLIs safely.
2. Change only what the macOS setup needs changed.
3. Prove that the skill works on this PC.

Work through Phases 1 to 8 in order. Each phase ends with a **Check**. Don't
start the next phase until the check passes. If a check can't pass, stop and
tell me why.

## Rules for every phase

1. **Verify every download before you run it.** Its SHA-256 must match the
   release's `SHA256SUMS.txt` (or GitHub's asset digest). On a mismatch,
   stop. Never weaken, skip or edit a check to get past it.
2. **Read before you run.** Read SKILL.md, the scripts, and any recipe you use
   before you execute anything from the skill.
3. **Leave system security alone.**
   - Don't turn off Defender or SmartScreen.
   - Don't change the machine-wide execution policy. Use
     `-ExecutionPolicy Bypass` on the one command that needs it.
   - Don't use admin rights unless a step needs them, and ask me first when
     one does.
4. **Ask before anything outward-facing or costly:** forks, pushes, accounts,
   paid services. Never print, copy or log tokens or credential files.
5. **Learn the real interface; don't guess.** These apps change every week,
   and the skill's reference files describe the macOS versions it was built
   with. Read `--help`, the MCP tool list and the command list before you
   write calls.
6. **Change as little as possible.** Keep the skill's method, rules and
   recipes. Make the macOS-only parts work on Windows, and log every change in
   `WINDOWS.md`.
7. **Look at every result.** Export a PNG and view it, or read the file back,
   before you call a step done.
8. **Report honestly.** Say what you verified and how. Mark everything else
   untested.
9. **Respect licences.**
   - The apps are Apache-2.0.
   - ArtCraft's logos and the apps' own icons are trademarks: never reuse or
     adapt them.
   - Use only fonts you're allowed to use, for example SIL OFL fonts.

## Phase 1: check the machine

1. Read the machine:
   - architecture from `$env:PROCESSOR_ARCHITECTURE` (AMD64 means x64, ARM64
     means arm64);
   - Windows version;
   - free disk space and RAM.
2. Check the tools: `git --version` and `py -3 --version` (3.11 or newer).
   If either is missing, list them and ask me once. Then install them with
   winget: `Git.Git`, `Python.Python.3.12`.
3. **I have no GitHub account.**
   - Don't install `gh` and don't ask me to sign in to anything.
   - Read release information from GitHub's public API with
     `Invoke-RestMethod`, for example
     `https://api.github.com/repos/<owner>/<repo>/releases/latest`.
   - Download files from each asset's `browser_download_url` with
     `Invoke-WebRequest`.
   - Without an account the API allows 60 requests an hour. Save each answer
     to a file and reuse it instead of asking again. If you hit the limit,
     wait for the reset time in the response; never work around it.
4. Know your shell. Claude Code on Windows runs commands through Git Bash.
   There, run PowerShell scripts with
   `powershell -NoProfile -ExecutionPolicy Bypass -File <script>`. In Git
   Bash, `~` and `%USERPROFILE%` are the same folder.
5. Create SUITE_DIR with these folders: `bin`, `downloads`, `apps` and
   `projects`.
6. Create a Python venv at `SUITE_DIR\.venv` and install the skill's
   verification toolkit: `numpy pillow opencv-python-headless ezdxf pypdf
   shapely`.

**Check:** git and Python print their versions, one call to the public API
works (`https://api.github.com/repos/storytold/vectorcraft/releases/latest`
returns a tag name), and the venv imports all six packages.

## Phase 2: get the skill

1. Get the files:
   - **Repo:** `git clone <SKILL_SOURCE> "<SKILL_DIR>"`. The repo is public,
     so no sign-in is needed.
   - **Zip:** expand it into a new, empty folder first and look at what's
     inside. Then move the `craft-suite` folder to SKILL_DIR.
2. Track your changes in git:
   - If the skill came from the repo, keep `origin`, so Omar's updates can be
     pulled later.
   - If it came from a zip, run `git init` in SKILL_DIR and commit the files
     as they are.
   - Create a local branch named `windows` so every change you make is a
     reviewable diff, and later updates can be merged.
   - Don't push.
3. Read SKILL.md fully, then `scripts/craft_mcp.py`, `scripts/toonz.py`,
   `scripts/gen_reference.sh` and `suite/README.md`.
4. Write every macOS assumption you find into `SKILL_DIR\WINDOWS.md`. Look
   for:
   - paths: `~/.local/bin`, `.app/Contents/MacOS`, `~/Library/...`, `/tmp`;
   - `python3`;
   - the `.sh` installers;
   - `codesign` and `ditto`.

**Check:** SKILL.md is in SKILL_DIR, and WINDOWS.md lists the macOS
assumptions.

## Phase 3: install the CLIs, verified

Write `SUITE_DIR\install-clis.ps1` and run it for APPS. It replaces the macOS
`suite/install-clis.sh` and `suite/sync.sh`: read both first, and keep every
check they make that still applies on Windows.

**What it does for each app:**

1. Find the latest release of `storytold/<app>` from the public API
   (`https://api.github.com/repos/storytold/<app>/releases/latest`), and pick
   `<app>-<ver>-windows-<arch>-portable.zip` from its `assets`. If there is
   none, skip the app and note it.
2. Download the zip and `SHA256SUMS.txt` from their `browser_download_url`s
   into `SUITE_DIR\downloads\<app>\<ver>\`. Compare the zip's
   `Get-FileHash -Algorithm SHA256` with the listed hash. On a mismatch,
   stop.
3. Expand the zip into `SUITE_DIR\bin\<app>\<ver>\` and find
   `<app>-cli.exe` inside. If it isn't there, skip the app and note it.
4. Check the signature with `Get-AuthenticodeSignature`:
   - **Valid:** record the signer's name.
   - **NotSigned:** tell me, and continue only if I agree.
   - **Anything else** (HashMismatch, NotTrusted …): refuse.
5. Put the CLI on PATH:
   - create `%USERPROFILE%\.local\bin`;
   - hard-link `<app>-cli.exe` there (re-link on every update);
   - add that folder once to the **user** PATH, never the machine PATH.
6. Run `<app>-cli --version` and `<app>-cli --help`. The help must list an
   `mcp` command.

**The script must be safe to re-run:** a new run updates every app to its
latest version.

**Check:** a table with one row per app: app, version, SHA-256 OK, signer,
`mcp` listed.

## Phase 4: make the skill run on Windows

1. **`scripts/craft_mcp.py`:**
   - `find_cli` must also try `<name>.exe` in its BIN_DIRS;
   - its error messages must point to `install-clis.ps1`;
   - then `py -3 SKILL_DIR\scripts\craft_mcp.py tools vectorcraft` must list
     VectorCraft's tools.
2. **Reference files:**
   - Port `scripts/gen_reference.sh` to Python or PowerShell.
   - Regenerate `reference\<app>.md` for every installed app from the CLI
     that's actually installed: its `--help`, its MCP tool list and its
     command list.
   - Diff each new file against the old one, and keep any hand-written notes
     that are still true.
3. **SKILL.md:**
   - Change only the commands and paths:
     - the setup check;
     - the installer names;
     - `py -3` instead of `python3`;
     - `blender.exe -b` for headless Blender.
   - Add a short "Windows notes" section.
   - Leave the method, rules and recipes as they are.
4. **Temp folders:** where examples write to `/tmp`, use a folder from
   Python's `tempfile` instead.

**Check:** `craft_mcp.py tools <app>` and `craft_mcp.py commands <app>` work
for every installed app.

## Phase 5: OpenToonz (only if OPENTOONZ = yes)

1. Download `OpenToonzSetup.exe` from the latest release of
   `opentoonz/opentoonz`. Verify its SHA-256 against GitHub's asset digest:
   the `digest` field of that asset in
   `https://api.github.com/repos/opentoonz/opentoonz/releases/latest`.
2. The installer needs admin rights. Ask me, and run it only after I say yes.
3. Find `tcomposer.exe` and OpenToonz's stuff folder (by default
   `C:\OpenToonz stuff`).
4. Make `scripts/toonz.py` work on Windows:
   - choose its BIN folder by `sys.platform`;
   - keep honouring `OPENTOONZ_HOME`;
   - make sure tcomposer finds its stuff folder.

   Read `reference/opentoonz.md`, `recipes/2d-animation-opentoonz.md`,
   `suite/install-opentoonz.sh` and `suite/bin/opentoonz-cli` first (they show
   how macOS does it), then test; don't guess.

**Check:** build a one-second test scene the way the recipe describes, render
it with tcomposer, and look at the frames.

## Phase 6: optional extras

- **CONCAT = yes:**
  - Read `suite/install-concat.sh` and `suite/bin/concat-mcp`.
  - Take the latest `jub0t/Concat` release. Verify its Windows MSI against
    the release's `SHA256SUMS`, then install it.
  - Find `concat-mcp.exe`.
  - **Test:** `craft_mcp.py tools concat`.
- **AUDIO = yes:**
  - Follow `reference/audio.md` and `recipes/audio-sfx-and-music.md`, and
    read `suite/install-audio.sh` and the audio wrappers in `suite/bin/`.
    Use the Windows builds:
    - LMMS;
    - Audacity 3.7 (its scripting pipe is a named pipe on Windows);
    - Surge XT, with surgepy built with MSVC;
    - jfxr, which needs Node;
    - ACE-Step.
  - If this PC has no NVIDIA GPU, tell me at the start that ACE-Step will be
    very slow or won't run.
  - Port the wrapper scripts, test each part, and mark what doesn't work.
- **Blender:** if Blender is installed, note the path to `blender.exe` for
  headless (`-b`) renders. Don't install it unless I ask.

## Phase 7: prove it with real jobs

Make each test in its own folder under `SUITE_DIR\projects\skill-tests\`.
Follow the skill's own method: brief, a generator script, a calls.json, one
app session, native file plus exports, then look at the result.

1. **VectorCraft:**
   - Make a simple two-colour logo mark and a wordmark from generated path
     data.
   - Save a `.vectorcraft` file, an SVG, and PNGs at 1024 and 64 px.
   - Look at both PNGs.
2. **Documents:** make a one-page PDF with PdfCraft or a DOCX with WordCraft.
   Read it back.
3. **FigCraft:** make one frame with a heading and a button. Export a PNG and
   look at it.
4. **AniCraft:** make a two-second logo sting, exported to MP4 or Lottie.
   Check the frames.
5. **OpenToonz:** if it's installed, use the render from Phase 5.

Keep the script, calls.json, native file and exports of each test together.

**Check:** list every output file with its size and what you verified about
it.

## Phase 8: hand over

1. Finish `SKILL_DIR\WINDOWS.md`. It must say:
   - what changed and why;
   - which apps are installed, with their versions;
   - how to update: re-run `install-clis.ps1`;
   - what is untested.
2. Commit everything on the local `windows` branch. Don't push.
3. Report to me:
   - the installed apps and their versions;
   - the verification results;
   - the test outputs you looked at;
   - everything you skipped or couldn't test.
4. Remind me to restart the agent so it loads the skill.
