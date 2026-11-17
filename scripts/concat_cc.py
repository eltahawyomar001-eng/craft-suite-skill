"""Tiny Concat MCP helper for scripts: cc = Concat(); cc('tool', **args) -> structured result."""
import json
import os
import sys

sys.path.insert(0, os.path.expanduser('~/.claude/skills/craft-suite/scripts'))
from craft_mcp import Session, find_cli, server_cmd  # noqa: E402


class Concat:
    def __init__(self):
        self.s = Session(server_cmd(find_cli('concat'), os.getcwd()))

    def __call__(self, _tool, **args):
        r = self.s.req('tools/call', {"name": _tool, "arguments": args})
        if 'error' in r:
            raise RuntimeError(f"{_tool}: {r['error']}")
        res = r['result']
        if res.get('isError'):
            raise RuntimeError(f"{_tool}: " + ' | '.join(c.get('text', '') for c in res.get('content', []))[:1500])
        if 'structuredContent' in res:
            return res['structuredContent']
        for c in res.get('content', []):
            if c.get('type') == 'text':
                try:
                    return json.loads(c['text'])
                except Exception:
                    return c['text']
        return res

    def close(self):
        self.s.close()
