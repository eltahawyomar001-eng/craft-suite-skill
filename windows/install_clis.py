#!/usr/bin/env python3
"""Install or update the Crafting Apps' command-line tools on Windows, verified.

The Windows counterpart of suite/install-clis.sh. No GitHub account is needed.
For each app it:
  1. reads the latest release of storytold/<app> from GitHub's public API;
  2. downloads <app>-<ver>-windows-<arch>-portable.zip and checks its SHA-256
     against the release's SHA256SUMS.txt and against GitHub's own asset
     digest; any mismatch stops the whole run;
  3. extracts only <app>-cli.exe (plus the licence files) into
     <suite>\\bin\\<app>\\<ver>\\;
  4. checks the exe's Authenticode signature: Valid is recorded with its
     signer, NotSigned is recorded (the SHA-256 check above still holds),
     anything else (HashMismatch, NotTrusted ...) is refused;
  5. links it as %USERPROFILE%\\.local\\bin\\<app>-cli.exe and puts that folder
     on the user PATH (never the machine PATH);
  6. runs --version and --help; the help must list an `mcp` command.

Safe to re-run: every run updates each app to its latest release and
re-verifies apps that are already current. Old versions are removed after a
successful update.

Usage, from any shell:
  py -3 install_clis.py                      all 16 apps
  py -3 install_clis.py vectorcraft figcraft
Options: --suite-dir DIR (default %USERPROFILE%\\craft-suite),
         --link-dir DIR  (default %USERPROFILE%\\.local\\bin),
         --arch x64|arm64 (default: this PC), --keep-downloads.
Exit codes: 0 all installed, 1 some apps skipped, 2 a verification failed
(stopped), 3 GitHub's hourly API limit was reached.
Off Windows (for testing) the signature, PATH and run steps are skipped and
the table says so.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

APPS = ('vectorcraft figcraft photocraft lightcraft pdfcraft wordcraft gridcraft deckcraft '
        'designcraft cadcraft effectcraft filmcraft soundcraft anicraft texturecraft materialcraft').split()
API = 'https://api.github.com/repos/storytold/{app}/releases/latest'
UA = 'craft-suite-installer'
IS_WIN = sys.platform == 'win32'
LICENCE_FILES = ('LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE')


class Stop(Exception):
    """A verification failed: stop the whole run."""


class RateLimited(Exception):
    """GitHub's unauthenticated API limit (60 requests an hour) was reached."""


def default_arch():
    m = (os.environ.get('PROCESSOR_ARCHITECTURE') or platform.machine()).upper()
    return 'arm64' if m in ('ARM64', 'AARCH64') else 'x64'


def api_json(url, cache, max_age=1800):
    """GET a GitHub API URL, cached on disk so re-runs don't spend the hourly limit."""
    if os.path.exists(cache) and time.time() - os.path.getmtime(cache) < max_age:
        with open(cache, encoding='utf-8') as f:
            return json.load(f)
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) and e.headers.get('X-RateLimit-Remaining') == '0':
            wait = max(0, int(e.headers.get('X-RateLimit-Reset', '0')) - int(time.time()))
            raise RateLimited(f'GitHub allows 60 API requests an hour without an account. '
                              f'Wait {wait // 60 + 1} minutes, then re-run; finished apps are kept.')
        raise
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, 'wb') as f:
        f.write(data)
    return json.loads(data)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest):
    """Stream url to dest and return its SHA-256."""
    tmp = dest + '.part'
    h = hashlib.sha256()
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=300) as r, open(tmp, 'wb') as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            h.update(chunk)
    os.replace(tmp, dest)
    return h.hexdigest()


def parse_sums(text):
    sums = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and re.fullmatch(r'[0-9a-fA-F]{64}', parts[0]):
            sums[parts[-1].lstrip('*')] = parts[0].lower()
    return sums


def extract_cli(zip_path, app, exe_dir):
    """Copy <app>-cli.exe and the licence files out of the zip, by name only."""
    want = f'{app}-cli.exe'
    os.makedirs(exe_dir, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        members = [i for i in z.infolist() if not i.is_dir()]
        exes = [i for i in members if i.filename.rsplit('/', 1)[-1] == want]
        if len(exes) != 1:
            return None
        top = exes[0].filename.rsplit('/', 1)[0] if '/' in exes[0].filename else ''
        picks = [exes[0]] + [i for i in members
                             if i.filename.rsplit('/', 1)[-1] in LICENCE_FILES
                             and (i.filename.rsplit('/', 1)[0] if '/' in i.filename else '') == top]
        for i in picks:
            dest = os.path.join(exe_dir, i.filename.rsplit('/', 1)[-1])
            with z.open(i) as src, open(dest, 'wb') as out:
                shutil.copyfileobj(src, out, 1 << 20)
    return os.path.join(exe_dir, want)


def signature(path):
    if not IS_WIN:
        return 'not checked (not Windows)'
    ps = ('$s = Get-AuthenticodeSignature -LiteralPath $env:CRAFT_EXE; '
          '$signer = ""; if ($s.SignerCertificate) { $signer = $s.SignerCertificate.Subject }; '
          '[pscustomobject]@{Status = [string]$s.Status; Signer = $signer} | ConvertTo-Json -Compress')
    r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps],
                       capture_output=True, text=True, encoding='utf-8', errors='replace',
                       env=dict(os.environ, CRAFT_EXE=path), timeout=120)
    if r.returncode != 0 or not r.stdout.strip():
        raise Stop(f'could not read the signature of {path}: {r.stderr.strip()[:300]}')
    d = json.loads(r.stdout)
    if d['Status'] == 'Valid':
        return f"Valid: {d['Signer']}"
    if d['Status'] == 'NotSigned':
        return 'NotSigned (SHA-256 verified)'
    raise Stop(f"{path}: Authenticode status {d['Status']}, refused")


def link(exe, link_dir, app):
    os.makedirs(link_dir, exist_ok=True)
    dst = os.path.join(link_dir, f'{app}-cli.exe')
    if os.path.lexists(dst):
        if os.path.exists(dst) and os.path.samefile(dst, exe):
            return dst
        os.remove(dst)  # PermissionError if the old CLI is still running
    try:
        os.link(exe, dst)
    except OSError:
        shutil.copy2(exe, dst)
    return dst


def add_to_user_path(folder):
    if not IS_WIN:
        return 'not changed (not Windows)'
    import ctypes
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment', 0,
                        winreg.KEY_READ | winreg.KEY_WRITE) as k:
        try:
            cur, typ = winreg.QueryValueEx(k, 'Path')
        except FileNotFoundError:
            cur, typ = '', winreg.REG_EXPAND_SZ
        parts = [p for p in cur.split(';') if p]
        norm = lambda p: os.path.normcase(os.path.expandvars(p).rstrip('\\/'))
        if any(norm(p) == norm(folder) for p in parts):
            return 'already on the user PATH'
        parts.append(folder)
        if typ not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
            typ = winreg.REG_EXPAND_SZ
        winreg.SetValueEx(k, 'Path', 0, typ, ';'.join(parts))
    # Tell Explorer and new terminals that the environment changed.
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, 'Environment', 0x2, 5000,
                                             ctypes.byref(ctypes.c_ulong()))
    return 'added to the user PATH (new terminals see it)'


def run_checks(exe):
    """--version and --help; True when the help lists an `mcp` command."""
    if not IS_WIN:
        return 'not run (not Windows)', None
    kw = dict(capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
    v = subprocess.run([exe, '--version'], **kw)
    h = subprocess.run([exe, '--help'], **kw)
    version = ((v.stdout or v.stderr).strip().splitlines() or ['?'])[0]
    has_mcp = any(re.match(r'\s*(\S*-cli(\.exe)?\s+)?mcp\b', line) for line in (h.stdout + h.stderr).splitlines())
    return version, has_mcp


def prune(parent, keep):
    """Remove older version folders under parent, keeping `keep`."""
    if not os.path.isdir(parent):
        return
    for name in os.listdir(parent):
        p = os.path.join(parent, name)
        if name != keep and os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)


def install(app, a):
    row = {'app': app, 'version': '', 'sha256': '', 'signature': '', 'mcp': '', 'note': ''}
    rel = api_json(API.format(app=app), os.path.join(a.suite_dir, 'downloads', app, 'release.json'))
    ver = rel['tag_name'].lstrip('v')
    row['version'] = ver
    want = f'{app}-{ver}-windows-{a.arch}-portable.zip'
    assets = {x['name']: x for x in rel.get('assets', [])}
    if want not in assets:
        row['note'] = f'no {want} in this release: skipped'
        return row
    if 'SHA256SUMS.txt' not in assets:
        raise Stop(f"{app} {rel['tag_name']} has no SHA256SUMS.txt, so it can't be verified")

    dl_dir = os.path.join(a.suite_dir, 'downloads', app, ver)
    exe_dir = os.path.join(a.suite_dir, 'bin', app, ver)
    os.makedirs(dl_dir, exist_ok=True)
    sums_path = os.path.join(dl_dir, 'SHA256SUMS.txt')
    if not os.path.exists(sums_path):
        download(assets['SHA256SUMS.txt']['browser_download_url'], sums_path)
    with open(sums_path, encoding='utf-8') as f:
        expected = parse_sums(f.read()).get(want)
    if not expected:
        raise Stop(f'{want} is not listed in its SHA256SUMS.txt')
    digest = assets[want].get('digest') or ''
    if digest.startswith('sha256:') and digest[7:].lower() != expected:
        raise Stop(f"{want}: SHA256SUMS.txt and GitHub's asset digest disagree")

    state_path = os.path.join(exe_dir, 'installed.json')
    exe = os.path.join(exe_dir, f'{app}-cli.exe')
    state = None
    if os.path.exists(state_path) and os.path.exists(exe):
        with open(state_path, encoding='utf-8') as f:
            state = json.load(f)
        if state.get('zip_sha256') != expected or sha256_file(exe) != state.get('exe_sha256'):
            state = None  # stale or changed on disk: reinstall from a verified zip
    if state is None:
        zip_path = os.path.join(dl_dir, want)
        got = sha256_file(zip_path) if os.path.exists(zip_path) else None
        if got != expected:
            print(f'  downloading {want} ({assets[want]["size"] / 1e6:.0f} MB)', flush=True)
            got = download(assets[want]['browser_download_url'], zip_path)
        if got != expected:
            os.remove(zip_path)
            raise Stop(f'{want}: SHA-256 mismatch (SHA256SUMS.txt says {expected}, the download is {got})')
        exe = extract_cli(zip_path, app, exe_dir)
        if not exe:
            row['note'] = f'{app}-cli.exe not found in {want}: skipped'
            return row
        state = {'app': app, 'version': ver, 'zip': want, 'zip_sha256': expected,
                 'exe_sha256': sha256_file(exe), 'installed_at': time.strftime('%Y-%m-%dT%H:%M:%S')}
        if not a.keep_downloads:
            os.remove(zip_path)
    else:
        row['note'] = 'already current, re-verified'
    row['sha256'] = 'OK'

    try:
        row['signature'] = signature(exe)
    except Stop:
        shutil.rmtree(exe_dir, ignore_errors=True)
        raise
    state['signature'] = row['signature']
    with open(state_path, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=2)

    try:
        dst = link(exe, a.link_dir, app)
    except PermissionError:
        row['note'] = f'{app}-cli.exe is in use: close whatever runs it and re-run'
        return row
    version, has_mcp = run_checks(dst)
    row['mcp'] = 'n/a' if has_mcp is None else ('yes' if has_mcp else 'NO')
    if has_mcp is False:
        row['note'] = (row['note'] + '; ' if row['note'] else '') + f'--help lists no mcp command ({version})'
    prune(os.path.join(a.suite_dir, 'bin', app), ver)
    prune(os.path.join(a.suite_dir, 'downloads', app), ver)
    return row


def print_table(rows):
    cols = ('app', 'version', 'sha256', 'signature', 'mcp', 'note')
    w = {c: max([len(c)] + [len(str(r[c])) for r in rows]) for c in cols}
    print('  '.join(c.ljust(w[c]) for c in cols))
    for r in rows:
        print('  '.join(str(r[c]).ljust(w[c]) for c in cols))


def main():
    home = os.path.expanduser('~')
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('apps', nargs='*', help='apps to install (default: all 16)')
    p.add_argument('--suite-dir', default=os.path.join(home, 'craft-suite'))
    p.add_argument('--link-dir', default=os.path.join(home, '.local', 'bin'))
    p.add_argument('--arch', choices=('x64', 'arm64'), default=default_arch())
    p.add_argument('--keep-downloads', action='store_true', help='keep the verified zips')
    a = p.parse_args()
    apps = a.apps or APPS
    unknown = [x for x in apps if x not in APPS]
    if unknown:
        p.error(f'unknown app(s): {" ".join(unknown)}; choose from: {" ".join(APPS)}')

    os.makedirs(a.suite_dir, exist_ok=True)
    print(f'Crafting Apps CLIs for windows-{a.arch} into {a.suite_dir}', flush=True)
    rows, code = [], 0
    try:
        print(f'PATH: {add_to_user_path(a.link_dir)}')
        for app in apps:
            print(f'{app}:', flush=True)
            r = install(app, a)
            rows.append(r)
            print(f"  {r['version']}  sha256 {r['sha256'] or '-'}  {r['signature'] or '-'}  mcp {r['mcp'] or '-'}  {r['note']}",
                  flush=True)
    except Stop as e:
        print(f'\nSTOPPED, verification failed: {e}', file=sys.stderr)
        code = 2
    except RateLimited as e:
        print(f'\nPAUSED: {e}', file=sys.stderr)
        code = 3
    print()
    print_table(rows)
    with open(os.path.join(a.suite_dir, 'installed-clis.json'), 'w', encoding='utf-8') as f:
        json.dump(rows, f, indent=2)
    if code == 0 and any(r['mcp'] == 'NO' or 'skipped' in r['note'] or 'in use' in r['note'] for r in rows):
        code = 1
    sys.exit(code)


if __name__ == '__main__':
    main()
