#!/usr/bin/env python3
"""Regenerate reference/<app>.md from the installed CLIs (help text + live MCP
tool list). Cross-platform version of gen_reference.sh, for Windows too.
Run after the installer updates anything:
  py -3 scripts/gen_reference.py        (Windows)
  python3 scripts/gen_reference.py      (macOS)
Options: --out DIR writes somewhere else (default: the skill's reference/);
APP ... limits it to some apps. reference/concat.md, opentoonz.md, audio.md and
opencut.md are hand-written and never touched.
"""
import argparse
import datetime
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser('~')
LINK_DIR = os.path.join(HOME, '.local', 'bin')
EXE = '.exe' if sys.platform == 'win32' else ''


def run(cmd, cwd=None, timeout=90):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=timeout)
        return r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        return (e.stdout or '') + f'\n(timed out after {timeout}s)'


def head(text, n):
    return '\n'.join(text.rstrip('\n').splitlines()[:n])


def mcp_tools(app, tmp):
    cmd = [sys.executable, '-I', os.path.join(SK, 'scripts', 'craft_mcp.py'), 'tools', app]
    if app != 'concat':
        cmd += ['--root', tmp]
    return head(run(cmd, cwd=tmp), 120)


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('apps', nargs='*')
    p.add_argument('--out', default=os.path.join(SK, 'reference'))
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    today = datetime.date.today().isoformat()
    tmp = tempfile.mkdtemp()
    try:
        clis = sorted(glob.glob(os.path.join(LINK_DIR, '*craft-cli' + EXE)))
        for cli in clis:
            app = re.sub(r'-cli(\.exe)?$', '', os.path.basename(cli))
            if a.apps and app not in a.apps:
                continue
            version = head(run([cli, '--version']), 1)
            text = '\n'.join([
                f'# {app} — {version}', '',
                f'Generated {today} from the installed CLI. Regenerate: `scripts/gen_reference.py`.', '',
                f'## Command line (`{app}-cli --help`)', '',
                '```', head(run([cli, '--help']), 150), '```', '',
                f'## MCP tools (`craft_mcp.py tools {app}`)', '',
                mcp_tools(app, tmp), '',
                f'Find engine commands: `craft_mcp.py commands {app} --grep <word>` (ids + parameter docs).', ''])
            out = os.path.join(a.out, f'{app}.md')
            with open(out, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            print(f"{app}: {sum(1 for ln in text.splitlines() if ln.startswith('- '))} MCP tools -> {out}")
        # Concat (headless MCP server, no *-cli): live tool list into concat-tools.md.
        concat = shutil.which('concat-mcp') or os.path.join(HOME, 'craft-suite', 'bin', 'concat-mcp' + EXE)
        if os.path.exists(concat) and (not a.apps or 'concat' in a.apps):
            text = '\n'.join([
                f"# concat: MCP tools ({head(run([concat, 'version']), 1)})", '',
                f'Generated {today} from the installed Concat. Regenerate: `scripts/gen_reference.py`. '
                'Tested usage and gotchas: `reference/concat.md`.', '',
                mcp_tools('concat', tmp), '',
                'Edit ops for `edit_apply` (`command.op`): see the tool\'s input schema (`craft_mcp.py` can dump it) '
                'or reference/concat.md.', ''])
            out = os.path.join(a.out, 'concat-tools.md')
            with open(out, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            print(f"concat: {sum(1 for ln in text.splitlines() if ln.startswith('- '))} MCP tools -> {out}")
        if not clis:
            print(f'no *craft-cli{EXE} found in {LINK_DIR}; run the installer first', file=sys.stderr)
            sys.exit(1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
