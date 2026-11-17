#!/usr/bin/env python3
"""Real recordings from Wikimedia Commons, with their licences kept.

Synthesised effects never sound real. Real game sound starts from recordings: layered, cut,
levelled, placed in a room. Wikimedia Commons holds thousands of freely licensed field
recordings, among them the Work With Sounds archive (642 CC BY 4.0 recordings of machines,
workshops, cinemas, harbours, clocks and trains, made by European museums) and
PDsounds.org (public domain). Its API is open to scripts that identify themselves.

usage:
  commons_sounds.py search "<words>" [--n 20]          files whose text matches (audio only)
  commons_sounds.py cat "<Category name>" [--grep re]  files in a category (no 'Category:')
  commons_sounds.py info "File:A.ogg" ...              licence, author, length, description
  commons_sounds.py get <out_dir> "File:A.ogg" ...     download originals + credits.json

Every download is checked against ALLOWED (public domain, CC0, CC BY); CC BY-SA and others
are refused unless --allow-sa is given. out_dir/credits.json gathers title, author,
licence, source URL and description for each file: copy it into the project's CREDITS.
Downloads go through upload.wikimedia.org with an identifying User-Agent, as Wikimedia's
policy asks; nothing here works around any site's access rules.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.error
import urllib.request

UA = 'craft-suite-audio/1.0 (game sound research; https://commons.wikimedia.org/wiki/Commons:API)'
API = 'https://commons.wikimedia.org/w/api.php'
ALLOWED = re.compile(r'^(public domain|pd|cc0|cc[- ]zero|cc by \d|cc-by-\d|cc by$|attribution)', re.I)
SA = re.compile(r'(by-sa|by sa)', re.I)


def _get(params):
    url = API + '?' + urllib.parse.urlencode(dict(params, format='json'))
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception:
            time.sleep(2 + attempt * 3)
    raise SystemExit('Commons API unreachable')


def _clean(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', html or '')).strip()


def search(words, n=20):
    d = _get(dict(action='query', list='search', srnamespace=6, srlimit=n, srsearch=words + ' filetype:audio'))
    return [r['title'] for r in d.get('query', {}).get('search', [])]


def category(cat, pattern=None):
    out, cont = [], {}
    while True:
        d = _get(dict(action='query', list='categorymembers', cmtitle='Category:' + cat, cmlimit=500, cmtype='file', **cont))
        out += [m['title'] for m in d['query']['categorymembers']]
        if 'continue' not in d:
            break
        cont = d['continue']
    if pattern:
        rx = re.compile(pattern, re.I)
        out = [t for t in out if rx.search(t)]
    return out


def info(titles):
    res = []
    for i in range(0, len(titles), 40):
        d = _get(dict(action='query', prop='imageinfo', iiprop='url|size|mime|extmetadata', titles='|'.join(titles[i:i + 40])))
        for p in d['query']['pages'].values():
            if 'imageinfo' not in p:
                continue
            ii = p['imageinfo'][0]
            m = ii.get('extmetadata', {})
            res.append({
                'title': p['title'],
                'url': ii['url'].split('?')[0],
                'page': 'https://commons.wikimedia.org/wiki/' + urllib.parse.quote(p['title'].replace(' ', '_')),
                'mime': ii.get('mime'),
                'seconds': round(float(ii.get('duration', 0) or 0), 2),
                'bytes': ii.get('size'),
                'license': _clean(m.get('LicenseShortName', {}).get('value')),
                'author': _clean(m.get('Artist', {}).get('value')),
                'credit': _clean(m.get('Credit', {}).get('value'))[:300],
                'description': _clean(m.get('ImageDescription', {}).get('value'))[:600],
            })
    return res


PACE = float(os.environ.get("COMMONS_PACE", 15))   # seconds between downloads: Wikimedia rate-limits busy clients (HTTP 429)


def _download(url, dst):
    """one file, politely: on 429 wait as long as the server asks (Retry-After), then retry"""
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            with open(dst + '.part', 'wb') as f:
                f.write(data)
            os.replace(dst + '.part', dst)
            return
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 7:
                raise
            # Retry-After is the minimum; a throttled client that comes straight back stays throttled
            wait = max(int(e.headers.get('Retry-After') or 0), 45 * (attempt + 1))
            print(f'  rate limited; waiting {wait}s', flush=True)
            time.sleep(wait)


def licence_ok(lic, allow_sa=False):
    if SA.search(lic or ''):
        return allow_sa
    return bool(ALLOWED.search((lic or '').strip()))


def get(out_dir, titles, allow_sa=False):
    os.makedirs(out_dir, exist_ok=True)
    cpath = os.path.join(out_dir, 'credits.json')
    credits = json.load(open(cpath)) if os.path.exists(cpath) else {}
    for it in info(titles):
        if not licence_ok(it['license'], allow_sa):
            print('refused (licence):', it['title'], '|', it['license'])
            continue
        name = re.sub(r'[^A-Za-z0-9._-]+', '_', it['title'][5:])
        dst = os.path.join(out_dir, name)
        if not os.path.exists(dst):
            _download(it['url'], dst)
            time.sleep(PACE)
        credits[name] = it
        print('got', name, it['seconds'], 's', it['license'], '|', it['author'][:60])
    json.dump(credits, open(cpath, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    cmd = a[0]
    n = int(a[a.index('--n') + 1]) if '--n' in a else 20
    if cmd == 'search':
        for t in search(a[1], n):
            print(t)
    elif cmd == 'cat':
        pat = a[a.index('--grep') + 1] if '--grep' in a else None
        for t in category(a[1], pat):
            print(t)
    elif cmd == 'info':
        for it in info([t for t in a[1:] if not t.startswith('--')]):
            print(json.dumps(it, ensure_ascii=False))
    elif cmd == 'get':
        get(a[1], [t for t in a[2:] if not t.startswith('--')], '--allow-sa' in a)
    else:
        raise SystemExit(__doc__)
