#!/usr/bin/env python3
"""craft_mcp.py — drive any Craft app CLI through its MCP server (stdio).

Usage
  craft_mcp.py tools   <app> [--root DIR]            list the app's MCP tools
  craft_mcp.py commands <app> [--root DIR] [--grep X] list run_command ids (+params)
  craft_mcp.py run     <app> <calls.json> [--root DIR]
  craft_mcp.py call    <app> <tool> '<json-args>' [--root DIR]

<app> is a Craft app name (vectorcraft, lightcraft, photocraft, …, concat) or
a path to a *-cli binary or a *-mcp server. --root is the folder the server may read and write for
apps that confine file access (VectorCraft-style roots; default: the current
directory). Other apps open files by absolute path. --mcp-args '…' replaces
the default server arguments (e.g. --mcp-args '--demo' for LightCraft).

calls.json is a list of steps, run in order in ONE session:
  {"name": tool, "arguments": {...}}              a tools/call
  {"name": ..., "save_id": "PIN"}                 remember the created id as $PIN
  {"name": ..., "save_image": "/abs/out.png"}     write an image result to disk
  {"name": ..., "print": 2000}                    print up to N chars of the result
  {"sleep": 2}                                     pause (e.g. while a search runs)
Any string "$NAME" in arguments is replaced by a saved id (also inside lists).
Exit status is 1 if any call errored.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser('~')
BIN_DIRS = [os.path.join(HOME, '.local', 'bin'), os.path.join(HOME, 'craft-suite', 'bin')]
# Apps whose MCP server is its own executable (stdio, no `mcp` subcommand).
MCP_SERVERS = {'concat': 'concat-mcp'}
WINDOWS = sys.platform == 'win32'
EXE = '.exe' if WINDOWS else ''


def find_cli(app):
    if (os.path.sep in app or '/' in app) and os.path.exists(app):
        return app
    if app in MCP_SERVERS:
        p = shutil.which(MCP_SERVERS[app]) or os.path.join(HOME, 'craft-suite', 'bin', MCP_SERVERS[app] + EXE)
        if os.path.exists(p):
            return p
        sys.exit(f'{MCP_SERVERS[app]} not found — ' + ('see WINDOWS.md in the skill folder' if WINDOWS
                                                       else f'run ~/craft-suite/install-{app}.sh'))
    name = app if app.endswith('-cli') else f'{app}-cli'
    p = shutil.which(name)
    if p:
        return p
    for d in BIN_DIRS:
        for c in (os.path.join(d, name + EXE), os.path.join(d, app, 'current', name + EXE)):
            if os.path.exists(c):
                return c
    sys.exit(f'{name} not found — run ' + ('py -3 <skill folder>\\windows\\install_clis.py ' if WINDOWS
                                           else '~/craft-suite/install-clis.sh ') + app)


def server_cmd(cli, root, extra=None):
    """Each app's MCP entry point, read from its own --help: apps that confine
    file access take --automation-read-root/--automation-write-root (headless);
    the others start a headless in-process session and open files by path.
    A dedicated server executable (*-mcp, e.g. concat-mcp) is run as is."""
    if os.path.splitext(cli)[0].endswith('-mcp'):
        return [cli] + (extra or [])
    if extra:
        return [cli, 'mcp'] + extra
    h = subprocess.run([cli, '--help'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    help_txt = h.stdout + h.stderr
    mcp_line = next((ln for ln in help_txt.splitlines() if ' mcp' in ln and 'cli' in ln), '')
    if '--automation-read-root' in help_txt:
        return [cli, 'mcp', '--automation-read-root', root, '--automation-write-root', root]
    if '--root' in mcp_line:
        return [cli, 'mcp', '--root', root]
    return [cli, 'mcp']


class Session:
    def __init__(self, cmd):
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                  encoding='utf-8', errors='replace', bufsize=1)
        self.n = 0
        init = self.req('initialize', {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "craft-suite-skill", "version": "1"}})
        self.info = init.get('result', {}).get('serverInfo')
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + '\n')
        self.p.stdin.flush()

    def req(self, method, params=None):
        self.n += 1
        msg = {"jsonrpc": "2.0", "id": self.n, "method": method}
        if params is not None:
            msg['params'] = params
        self.p.stdin.write(json.dumps(msg) + '\n')
        self.p.stdin.flush()
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise SystemExit('server closed: ' + self.p.stderr.read()[-2000:])
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get('id') == self.n:
                return r

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=30)
        except Exception:
            self.p.kill()


def texts(res):
    return [c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text']


def run_calls(s, calls):
    ids, failures = {}, 0

    def subst(v):
        if isinstance(v, str) and v.startswith('$') and v[1:] in ids:
            return ids[v[1:]]
        if isinstance(v, list):
            return [subst(x) for x in v]
        if isinstance(v, dict):
            return {k: subst(x) for k, x in v.items()}
        return v

    for i, call in enumerate(calls):
        if not call:
            continue
        if 'sleep' in call:
            time.sleep(float(call['sleep']))
            continue
        r = s.req('tools/call', {"name": call['name'], "arguments": subst(call.get('arguments', {}))})
        if 'error' in r:
            failures += 1
            print(f'[{i}] {call["name"]} ERROR {r["error"]}')
            continue
        res = r['result']
        tx = texts(res)
        bad = res.get('isError')
        failures += 1 if bad else 0
        print(f'[{i}] {call["name"]} {"ISERROR " if bad else ""}{" | ".join(tx)[:call.get("print", 300)]}')
        if call.get('save_id'):
            for t in tx:
                try:
                    o = json.loads(t)
                except Exception:
                    continue
                found = o.get('id') if isinstance(o, dict) else None
                if found is None and isinstance(o, dict) and o.get('handle'):
                    found = o['handle']          # CADCraft: {"handle": "1A2"}
                if found is None and isinstance(o, dict):
                    found = (o.get('created') or o.get('ids') or [None])[0]
                    if found is None and isinstance(o.get('result'), dict):
                        found = o['result'].get('id')
                if found is not None:
                    ids[call['save_id']] = found
                    print(f'     {call["save_id"]} = {found}')
                    break
        if call.get('save_image'):
            for c in res.get('content', []):
                if c.get('type') == 'image':
                    open(call['save_image'], 'wb').write(base64.b64decode(c['data']))
                    print(f'     saved {call["save_image"]}')
                    break
    return failures


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ('tools', 'commands', 'run', 'call'):
        print(__doc__)
        sys.exit(2)
    root = os.getcwd()
    grep = None
    extra = None
    if '--mcp-args' in a:  # e.g. --mcp-args '--demo' (lightcraft) — overrides the defaults
        i = a.index('--mcp-args'); extra = a[i + 1].split(); del a[i:i + 2]
    if '--root' in a:
        i = a.index('--root'); root = os.path.abspath(a[i + 1]); del a[i:i + 2]
    if '--grep' in a:
        i = a.index('--grep'); grep = a[i + 1].lower(); del a[i:i + 2]
    cli = find_cli(a[1])
    s = Session(server_cmd(cli, root, extra))
    try:
        if a[0] == 'tools':
            r = s.req('tools/list', {})
            for t in r['result']['tools']:
                props = ', '.join(t.get('inputSchema', {}).get('properties', {}).keys())
                print(f"- {t['name']}({props}): {(t.get('description') or '').strip().splitlines()[0][:160] if t.get('description') else ''}")
        elif a[0] == 'commands':
            names = [t['name'] for t in s.req('tools/list', {})['result']['tools']]
            tool = 'list_commands' if 'list_commands' in names else ('command_list' if 'command_list' in names else None)
            if not tool:
                sys.exit('this app has no command listing tool; use `tools`')
            r = s.req('tools/call', {"name": tool, "arguments": {}})
            body = '\n'.join(texts(r['result']))
            try:
                data = json.loads(body)
                cmds = data.get('commands', data) if isinstance(data, dict) else data
                for c in cmds:
                    line = f"{c.get('id')}: {c.get('label', '')} — {c.get('params', '')}"
                    if not grep or grep in line.lower():
                        print(line[:400])
            except Exception:
                print(body[:20000])
        elif a[0] == 'run':
            calls = json.load(open(a[2]))
            sys.exit(1 if run_calls(s, calls) else 0)
        elif a[0] == 'call':
            sys.exit(1 if run_calls(s, [{"name": a[2], "arguments": json.loads(a[3] if len(a) > 3 else '{}'), "print": 20000}]) else 0)
    finally:
        s.close()


if __name__ == '__main__':
    main()
