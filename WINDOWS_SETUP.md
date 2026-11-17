# Craft Suite on Windows: setup instructions for the agent

You are an AI agent on a Windows PC. The person you work for sent you a short
prompt that points here. Carry out this whole file, start to finish, on your
own. They are not technical: don't ask them to choose, configure or type
anything, and don't wait for them between phases.

## What you are setting up

The `craft-suite` skill lets an agent make real logos, icons, UI screens,
PDFs, documents, animations and video with the ArtCraft "Crafting Apps":
free, open-source rewrites of the classic creative tools (VectorCraft is
Illustrator, FigCraft is Figma, PhotoCraft is Photoshop, PdfCraft is
Acrobat, AniCraft is Animate, and more). It drives each app through its
command-line tool `<app>-cli` and that tool's built-in MCP server
(`<app>-cli mcp`), and never opens an app window. The apps are Apache-2.0,
published by `storytold` on GitHub.

The skill was built on macOS. **Windows support is already in it:**

- `windows/install_clis.py` installs or updates the apps' Windows CLIs and
  checks every one;
- `scripts/craft_mcp.py` finds `.exe` CLIs;
- `scripts/toonz.py` knows where OpenToonz installs on Windows;
- `scripts/gen_reference.py` refreshes the reference files.

Your job is to run these, check every result, and fix only what fails on
this PC.

## Settings

```
SKILL_REPO = https://github.com/eltahawyomar001-eng/craft-suite-skill.git   # public: no account
SKILL_DIR  = %USERPROFILE%\.claude\skills\craft-suite    # Claude Code.
                                                         # Codex: %USERPROFILE%\.codex\skills\craft-suite
SUITE_DIR  = %USERPROFILE%\craft-suite                   # apps, venv, test projects
OPENTOONZ  = yes   # hand-drawn 2D animation; its installer shows one Windows admin prompt
CONCAT     = no    # short-form vertical video
AUDIO      = no    # music and sound pipeline: very large, slow, untested on Windows
```

## What is already approved

The person approved all of this when they sent you here. Don't ask again:

- installing Git and Python 3.12 with winget, if they are missing;
- downloading and installing the 16 Crafting Apps' CLIs (about 1.4 GB of
  downloads; the zips are deleted after they are checked);
- installing OpenToonz, plus Python packages in a venv inside SUITE_DIR;
- adding `%USERPROFILE%\.local\bin` to their user PATH;
- creating folders and test files under SUITE_DIR and SKILL_DIR, and making
  local git commits there.

## When to stop and talk to the person

Only in these cases:

1. **A download fails its SHA-256 or signature check.** Stop. Don't retry
   from another source, and don't weaken, skip or edit the check. Tell them
   in plain words that a download didn't match its published checksum, so
   you didn't install it.
2. **Windows shows an admin (UAC) prompt.** Tell them just before it
   appears: "Windows will ask for permission to install OpenToonz. Please
   click Yes."
3. **Something would cost money, create an account, or publish anything.**
   Don't do it. None of the steps below needs that.

For everything else, decide and carry on. Choose the safer option, write the
decision down in `WINDOWS.md`, and keep going.

## Rules

1. **Verify every download before running it.**
2. **Leave system security alone.**
   - Don't touch Defender, SmartScreen or the machine-wide execution policy.
   - Use `-ExecutionPolicy Bypass` only on a single command that needs it.
   - Never change the machine PATH.
3. **Never print, copy or log tokens or credential files.** Don't push
   anything. Don't fork anything.
4. **Learn the real interface; don't guess.** Read `--help`, the MCP tool
   list and the command list before you write calls. The apps change weekly.
5. **Change as little as possible.**
   - If a script fails because of a bug, fix the bug, never a check.
   - Log every change in `SKILL_DIR\WINDOWS.md`.
6. **Look at every result.** View the PNG, or read the file back, before
   you call a step done.
7. **Report honestly.** Say what you verified and how. Mark everything else
   untested.
8. **Respect licences.**
   - Never reuse or adapt ArtCraft's logos or the apps' icons.
   - Use only fonts that allow it, for example SIL OFL fonts.

## Phase 1: the machine

1. Note the architecture (`$env:PROCESSOR_ARCHITECTURE`: AMD64 is x64,
   ARM64 is arm64), the Windows version, free disk space and RAM. The setup
   needs about 3 GB free while it installs and about 1.5 GB afterwards. If
   there is less than 3 GB free, stop and tell the person how much space to
   free up.
2. Make sure `git --version` and `py -3 --version` (3.11 or newer) work.
   Install whichever is missing:
   - `winget install --id Git.Git -e --source winget --accept-package-agreements --accept-source-agreements`
   - `winget install --id Python.Python.3.12 -e --source winget --accept-package-agreements --accept-source-agreements`

   A new install isn't on your shell's PATH yet. Either call it by its full
   path (`C:\Program Files\Git\cmd\git.exe`, `C:\Windows\py.exe`) or start a
   new shell.
3. Know your shell. Claude Code on Windows runs commands in Git Bash: there,
   `~` is `%USERPROFILE%`, and you run PowerShell with
   `powershell -NoProfile -Command "..."`.
4. Create SUITE_DIR with a `projects` folder. Then create the venv
   `SUITE_DIR\.venv` and install
   `numpy pillow opencv-python-headless ezdxf pypdf shapely` into it.

**Check:** git and Python print their versions, and the venv imports numpy,
PIL, cv2, ezdxf, pypdf and shapely.

## Phase 2: the skill

1. The prompt that sent you here had you clone SKILL_REPO into SKILL_DIR.
   If SKILL_DIR doesn't exist yet, clone it now:
   `git clone <SKILL_REPO> "<SKILL_DIR>"`.
2. In SKILL_DIR, create a local branch called `windows`:
   `git switch -c windows`. Keep `origin`, so updates can be pulled later.
3. Read these files fully before running anything:
   - `SKILL.md`, including its "On Windows" block in section 0;
   - `windows/install_clis.py`;
   - `scripts/craft_mcp.py`;
   - `scripts/gen_reference.py`.
4. Start `SKILL_DIR\WINDOWS.md` with the machine facts from Phase 1.

**Check:** SKILL.md is in SKILL_DIR, you are on the `windows` branch, and
WINDOWS.md exists.

## Phase 3: install the apps' CLIs

Run `py -3 "<SKILL_DIR>\windows\install_clis.py"`. It handles all 16 apps.
For each one it:

1. reads the latest release from GitHub's public API;
2. checks the Windows zip against both the release's `SHA256SUMS.txt` and
   GitHub's own digest;
3. extracts only `<app>-cli.exe`;
4. checks its Authenticode signature;
5. links it into `%USERPROFILE%\.local\bin` and adds that folder to the
   user PATH;
6. confirms `--help` lists `mcp`.

It prints a table and writes `SUITE_DIR\installed-clis.json`.

What to do with each exit code:

- **0:** everything is installed.
- **1:** some apps were skipped. Read the notes, fix what you can, re-run
  once, and record what is still skipped.
- **2:** a verification failed. Stop and tell the person, as described
  above.
- **3:** GitHub's hourly limit for users without an account was reached.
  Wait the number of minutes it prints, then re-run. Finished apps are kept.

On signatures: "Valid" is recorded together with the signer.
"NotSigned (SHA-256 verified)" means the publisher doesn't sign its Windows
builds. That is acceptable, because the file matches the published
checksums. Anything else has already been refused by the script.

Your current shell won't see the PATH change. That's fine: `craft_mcp.py`
also looks in `%USERPROFILE%\.local\bin` directly.

**Check:** the table shows SHA-256 OK and `mcp` yes for every app. Copy the
table into WINDOWS.md.

## Phase 4: make the skill run here

1. For every installed app, run `py -3 "<SKILL_DIR>\scripts\craft_mcp.py" tools <app>`.
   Each must list that app's tools.
2. Run `py -3 "<SKILL_DIR>\scripts\craft_mcp.py" commands vectorcraft --grep export`.
3. Refresh the reference files from the versions you just installed:
   `py -3 "<SKILL_DIR>\scripts\gen_reference.py"`.
   - The old files describe the older macOS versions, so read
     `git diff --stat reference/` and skim what changed.
   - If a recipe calls a command or tool that no longer exists, note it in
     WINDOWS.md. Don't rewrite the recipes.

**Check:** `tools` works for every installed app, and `reference/` was
regenerated.

## Phase 5: OpenToonz (only if OPENTOONZ = yes)

1. Read the latest release of `opentoonz/opentoonz` from
   `https://api.github.com/repos/opentoonz/opentoonz/releases/latest`.
   Download its `OpenToonzSetup.exe` into `SUITE_DIR\downloads\opentoonz\`.
2. Check its SHA-256 against that asset's `digest` field (`sha256:...`).
   On a mismatch, stop, as described above.
3. Tell the person that Windows will ask for permission and they should
   click Yes. Then run the installer silently:
   `OpenToonzSetup.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART`.
   If it ignores those switches and opens a window, ask them to click
   through it with the default choices.
4. Find `tcomposer.exe`. `scripts/toonz.py` looks for it in
   `%ProgramFiles%\OpenToonz`. If it's somewhere else, set the user
   environment variable `OPENTOONZ_BIN` to that folder.
5. Read `recipes/2d-animation-opentoonz.md` and `reference/opentoonz.md`.
   Then build a one-second test scene the way the recipe shows and render it
   with `toonz.py`. If tcomposer can't find OpenToonz's "stuff" folder
   (usually `C:\OpenToonz stuff`), adjust only the minimum and log it.

**Check:** the rendered frames exist, and you looked at at least two of
them.

## Phase 6: extras

- **CONCAT = yes:**
  - Read `reference/concat.md` and `suite/install-concat.sh`.
  - Take the Windows MSI from the latest `jub0t/Concat` release and verify
    it against that release's checksums before installing it.
  - Then run `craft_mcp.py tools concat`.
- **AUDIO = yes:**
  - Follow `reference/audio.md` with the Windows builds.
  - Tell the person up front that it's a very large download, and that
    without an NVIDIA GPU the music model will be very slow.
- **Blender:** if it's installed, note the path to `blender.exe` for
  headless (`-b`) renders. Don't install it.

## Phase 7: prove it with real jobs

Put each test in its own folder under `SUITE_DIR\projects\skill-tests\`, and
follow the skill's own method:

1. a short brief;
2. a script or calls.json;
3. one app session;
4. the native file plus its exports;
5. then look at the result.

The tests:

1. **VectorCraft:** a simple two-colour logo mark and a wordmark, from
   generated path data. Save a `.vectorcraft` file, an SVG, and PNGs at
   1024 and 64 px. Look at both PNGs.
2. **Documents:** a one-page PDF with PdfCraft, or a DOCX with WordCraft.
   Read it back.
3. **FigCraft:** one frame with a heading and a button. Export a PNG and
   look at it.
4. **AniCraft:** a two-second logo sting, exported to MP4 or Lottie. Check
   its frames.
5. **OpenToonz:** use the render from Phase 5.

**Check:** list every output file with its size and what you verified about
it.

## Phase 8: hand over

1. Finish `WINDOWS.md`. It must cover:
   - what changed and why;
   - the installed apps and their versions;
   - how to update: re-run `install_clis.py`, then `gen_reference.py`;
   - what is untested.
2. Commit everything on the `windows` branch. Don't push.
3. Tell the person, in plain, non-technical words:
   - what's installed;
   - that every download was checked;
   - what the test jobs made (show them the PNGs);
   - anything that didn't work.
4. Tell them to restart you, so you load the skill. After that they can ask
   for real work, for example: "use the craft suite to make an app icon for
   my app".
