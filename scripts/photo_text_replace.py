#!/usr/bin/env python3
"""photo_text_replace.py: replace handwritten text in a photo so it matches the original writing.

Not for official, identity, medical, financial or legal documents (IDs,
prescriptions, certificates, receipts, contracts, permits, tickets): changing
those is forgery whatever the stated purpose. Use it on your own everyday
images: notes, labels, whiteboards, mock-ups, test fixtures.

  ~/craft-suite/.venv/bin/python photo_text_replace.py IN OUT \
      --quad x0,y0,x1,y1,x2,y2,x3,y3 --text "30.06.2026" --font Hand.ttf \
      [--old-text "14.03.2025"] [--erase auto|photocraft|opencv] [--debug DIR]
  ... IN check.png --quad ... --check-quad      draw the quad first and look at it

--quad   the region holding the old text, corners clockwise from top-left,
         following the paper's perspective (the text line runs along the top
         and bottom edges). Only ink inside it is removed.
--font   a handwriting font close to the writer's hand (OFL fonts: Reenie
         Beanie, Caveat, Kalam, Nanum Pen Script, Shadows Into Light).
--old-text  what the old text says; calibrates the per-character advance.

Pipeline (all measured from the pixels, nothing assumed):
  1. rectify the quad; paper = morphological closing (removes thin strokes)
  2. ink colour = the chromatic dark cluster, as a transmittance T; per-pixel
     ink alpha by projecting (1 - pixel/paper) onto (1 - T); printed neutral
     marks (rules, dotted lines) are left alone
  3. measure the old writing: x-start, baseline line (slope), glyph height,
     stroke width, pen pressure, camera blur (fit), sensor noise
  4. erase (auto): on a printed rule (dotted/ruled line, found by autocorrelation)
     copy paper/ink-free pixels whole line periods along, so the rule continues;
     else PhotoCraft content-aware fill on the expanded ink selection
  5. write: size and advance calibrated by rendering --old-text and measuring it
     like the photo; per-glyph jitter (rotation, baseline, scale, advance),
     stroke matched by morphology at 4x, pressure field, fitted blur, alpha
     quantiles matched, multiply blend with the measured ink, warped back
     through the quad; then re-measured and corrected (stroke, blur, height)
  6. save with the source JPEG's own quantisation tables; re-measure the new
     text and print old vs new metrics; --debug writes a before/after sheet
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------- geometry ----------

def rectifier(quad, pad=(0.12, 0.45)):
    """Homography photo -> rectified frame with margins around the quad."""
    q = np.float32(quad).reshape(4, 2)
    w = int(round(max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3]))))
    h = int(round(max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1]))))
    mx, my = int(pad[0] * w), int(pad[1] * h)
    dst = np.float32([[mx, my], [mx + w, my], [mx + w, my + h], [mx, my + h]])
    Hm = cv2.getPerspectiveTransform(q, dst)
    return Hm, (w + 2 * mx, h + 2 * my), (mx, my, w, h)


def to_rect(img, Hm, size, interp=cv2.INTER_CUBIC):
    return cv2.warpPerspective(img, Hm, size, flags=interp, borderMode=cv2.BORDER_REPLICATE)


def to_photo(img, Hm, shape, interp=cv2.INTER_LINEAR):
    return cv2.warpPerspective(img, np.linalg.inv(Hm), (shape[1], shape[0]), flags=interp,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=0)


# ---------- analysis ----------

def paper_estimate(R, k):
    """Remove strokes thinner than k px (closing = max then min), smooth."""
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    bg = cv2.morphologyEx(R, cv2.MORPH_CLOSE, ker)
    bg = cv2.medianBlur((bg * 255).astype(np.uint8), 9).astype(np.float32) / 255
    return cv2.GaussianBlur(bg, (0, 0), k / 3)


def ink_alpha(ratio, T):
    """Alpha of a pen of transmittance T, and whether the pixel looks like that pen."""
    d = 1 - ratio
    v = (1 - T).astype(np.float32)
    a = (d @ v) / float(v @ v)
    res_ink = np.linalg.norm(d - a[..., None] * v, axis=-1)
    an = d.mean(-1)
    res_neu = np.linalg.norm(d - an[..., None], axis=-1)
    is_ink = (res_ink < 0.8 * res_neu) | (a > 0.55)
    return np.clip(a, 0, 1.2), is_ink


def is_rtl(text):
    return any('\u0590' <= c <= '\u08ff' or '\ufb1d' <= c <= '\ufefc' for c in text or '')


def baseline_fit(core, rtl):
    """Baseline as y = slope*x + icpt. Latin/digits: line through the bottoms of
    the tall components. Arabic: letters join along the baseline, so it is the
    sheared row with the most ink (skew found by maximising that peak)."""
    core = core.astype(np.uint8)
    if rtl:
        yy, xx = np.nonzero(core)
        best = (-1.0, 0.0, 0.0)
        for sl in np.linspace(-0.15, 0.15, 61):
            r = yy - sl * xx
            lo = int(np.floor(r.min()))
            hist = np.bincount((r - lo).astype(int))
            hist = np.convolve(hist, np.ones(3) / 3, 'same')
            k = int(np.argmax(hist))
            if hist[k] > best[0]:
                best = (float(hist[k]), float(sl), float(lo + k))
        return best[1], best[2]
    n, _, st, _ = cv2.connectedComponentsWithStats(core, 8)
    st = st[1:]
    st = st[st[:, cv2.CC_STAT_AREA] >= 6]
    hs = st[:, cv2.CC_STAT_HEIGHT]
    tall = st[hs >= 0.5 * hs.max()]
    xs = tall[:, 0] + tall[:, 2] / 2
    ys = tall[:, 1] + tall[:, 3]
    if len(tall) >= 3:
        sl, ic = np.polyfit(xs.astype(np.float32), ys.astype(np.float32), 1)
        return float(sl), float(ic)
    return 0.0, float(np.median(ys))


def analyze(R, inner, ink_hex=None, T=None, rtl=False):
    mx, my, w, h = inner
    bg = paper_estimate(R, max(9, (h // 6) | 1))
    ratio = np.clip(R / np.maximum(bg, 1e-3), 0, 1.5)
    dark = 1 - ratio.mean(-1)
    roi = np.zeros(dark.shape, bool)
    roi[my:my + h, mx:mx + w] = True
    if T is not None:
        T = np.asarray(T, np.float32)
    elif ink_hex:
        c = np.array([int(ink_hex[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
        paper = np.median(bg[roi], 0)
        T = np.clip(c / paper, 0.02, 0.98)
    else:
        cand = roi & (dark > 0.25)
        X = (ratio - ratio.mean(-1, keepdims=True))[cand].astype(np.float32)
        if len(X) < 30:
            raise SystemExit('no ink found in the quad: check --quad')
        _, lab, cen = cv2.kmeans(X, 2, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 1e-4), 4, cv2.KMEANS_PP_CENTERS)
        k = int(np.argmax(np.linalg.norm(cen, axis=1)))
        if np.linalg.norm(cen[k]) < 0.04:
            print('warning: ink looks neutral (black/grey pen); printed marks may be picked up too', file=sys.stderr)
        sel = ratio[cand][lab.ravel() == k]
        dk = 1 - sel.mean(-1)
        core = sel[dk >= np.quantile(dk, 0.6)]
        T = np.clip(np.median(core, 0), 0.02, 0.98)
    a, is_ink = ink_alpha(ratio, T)
    # a stroke group belongs to the old text when its centroid is inside the quad:
    # its ascenders/descenders may leave the quad, the next line's may enter it
    core = is_ink & (a > 0.3)
    n, lab, st, cen = cv2.connectedComponentsWithStats(core.astype(np.uint8), 8)
    cx, cy = cen[:, 0], cen[:, 1]
    keep = (st[:, cv2.CC_STAT_AREA] >= max(6, h * h // 2500)) & (cx >= mx) & (cx < mx + w) & (cy >= my) & (cy < my + h)
    keep[0] = False
    core = keep[lab]
    if core.sum() < 20:
        raise SystemExit('no ink strokes found in the quad')
    comps = [st[i] for i in range(1, n) if keep[i]]
    hs = np.array([c[cv2.CC_STAT_HEIGHT] for c in comps])
    tall = [c for c in comps if c[cv2.CC_STAT_HEIGHT] >= 0.5 * hs.max()]
    gh = float(np.median([c[cv2.CC_STAT_HEIGHT] for c in tall]))
    slope, icpt = baseline_fit(core, rtl)
    yy, xx = np.nonzero(core)
    # stroke width from the distance-transform ridge
    solid = (a > 0.5) & core
    dist = cv2.distanceTransform(solid.astype(np.uint8), cv2.DIST_L2, 5)
    ridge = (dist > 0.5) & (dist >= cv2.dilate(dist, np.ones((3, 3), np.uint8)))
    sw = float(2 * np.median(dist[ridge]) - 1) if ridge.any() else 2.0
    amax = float(np.median(a[ridge])) if ridge.any() else 0.9
    apress = float(np.std(a[ridge])) if ridge.any() else 0.08
    # camera blur: which Gaussian turns the thresholded strokes into the observed alpha
    near = cv2.dilate(core.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    B = (a > 0.5).astype(np.float32) * near
    best = (1e9, 0.0)
    for s in np.arange(0.0, 3.01, 0.1):
        m = cv2.GaussianBlur(B, (0, 0), s) * amax if s > 0 else B * amax
        e = float(np.mean((np.clip(a, 0, 1)[near] - m[near]) ** 2))
        best = min(best, (e, float(s)))
    paper_px = roi & (dark < 0.04) & ~near
    resid = (R - bg)[paper_px]
    noise = (1.4826 * np.median(np.abs(resid - np.median(resid, 0)), 0)).tolist() if len(resid) else [0.0] * 3
    a_q = np.quantile(a[core], [0.5, 0.9]).tolist()
    return dict(bg=bg, ratio=ratio, alpha=a, core=core, a_q=a_q, T=T.tolist(), glyph_h=gh, slope=float(slope),
                intercept=float(icpt), x0=int(xx.min()), x1=int(xx.max()), stroke=sw, amax=amax,
                apress=apress, blur=best[1], noise=noise, n_glyphs=len(tall))


def metrics(m):
    m = dict(m, base_c=m['slope'] * (m['x0'] + m['x1']) / 2 + m['intercept'])
    keys = ['T', 'glyph_h', 'slope', 'base_c', 'stroke', 'amax', 'apress', 'blur', 'noise', 'x0', 'x1', 'n_glyphs']
    return {k: (np.round(m[k], 3).tolist() if isinstance(m[k], (list, np.ndarray)) else round(m[k], 3)) for k in keys}


# ---------- erase ----------

def erase_photocraft(photo_path, mask_photo, grow, work):
    """Content-aware fill in PhotoCraft on the ink selection (mask doc loaded as selection)."""
    sys.path.insert(0, HERE)
    import craft_mcp
    mask_path = os.path.join(work, 'ink_mask.png')
    out_path = os.path.join(work, 'erased.png')
    src_path = os.path.join(work, 'source.png')
    cv2.imwrite(mask_path, mask_photo)
    cv2.imwrite(src_path, cv2.imread(photo_path, cv2.IMREAD_COLOR))
    s = craft_mcp.Session(craft_mcp.server_cmd(craft_mcp.find_cli('photocraft'), work))
    try:
        calls = [
            ('doc_open', {'path': src_path}),
            ('doc_open', {'path': mask_path}),
            ('doc_select', {'index': 0}),
            ('command_run', {'id': 'select.loadSelection', 'params': {'channel': 'composite', 'document': 1}}),
            ('command_run', {'id': 'select.modify.expand', 'params': {'radius': int(grow)}}),
            ('command_run', {'id': 'edit.contentAwareFill', 'params': {'sampling': 'auto', 'colorAdaptation': 'high',
                                                                      'rotationAdaptation': 'none', 'output': 'current', 'seed': 7},
                             'wait': True}),
            ('command_run', {'id': 'select.deselect', 'params': {}}),
            ('doc_save', {'path': out_path, 'index': 0}),
        ]
        for name, args in calls:
            r = s.req('tools/call', {'name': name, 'arguments': args})
            res = r.get('result', {})
            if 'error' in r or res.get('isError'):
                raise RuntimeError(f'{name}: {r.get("error") or craft_mcp.texts(res)}')
    finally:
        s.close()
    img = cv2.imread(out_path, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError('PhotoCraft wrote no file')
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255


def line_period(ratio, mask, inner):
    """Period of printed marks along the text line (dotted rules), from autocorrelation."""
    mx, my, w, h = inner
    band = (1 - ratio.mean(-1))[my:my + h]
    band = np.where(mask[my:my + h], np.nan, band)
    prof = np.nanmean(band, 0)
    prof = np.nan_to_num(prof - np.nanmean(prof))
    ac = np.correlate(prof, prof, 'full')[len(prof) - 1:]
    if len(ac) < 12 or ac[0] <= 0:
        return None
    ac /= ac[0]
    for p in range(4, min(len(ac) - 1, 200)):
        if ac[p] > 0.3 and ac[p] >= ac[p - 1] and ac[p] >= ac[p + 1]:
            return float(p)
    return None


def erase_opencv(R, m, mask):
    """Fill ink pixels with paper ratio copied one or more line periods away."""
    ratio, bg = m['ratio'], m['bg']
    P = line_period(ratio, mask, m['inner']) or 7.0
    out = ratio.copy()
    todo = mask.copy()
    for k in range(1, 400):
        if not todo.any():
            break
        for sgn in (1, -1):
            M = np.float32([[1, 0, sgn * k * P], [0, 1, 0]])
            src = cv2.warpAffine(ratio, M, (ratio.shape[1], ratio.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            ok = cv2.warpAffine((~mask).astype(np.uint8), M, (mask.shape[1], mask.shape[0]), flags=cv2.INTER_NEAREST) > 0
            take = todo & ok
            out[take] = src[take]
            todo &= ~take
    return bg * out


# ---------- write ----------

def layout(text, font, size, adv, m, S, rng=None, rtl=False, boff=0.0):
    """Hi-res coverage of text on the old baseline; rng adds jitter. Latin is laid
    out per glyph from the old start; Arabic per word (shaped whole, so letters
    join) from the old right edge."""
    Hh, Ww = m['shape']
    hi = Image.new('L', (Ww * S, Hh * S), 0)
    tilt = -np.degrees(np.arctan(m['slope']))
    units = text.split(' ') if rtl else list(text)
    space = font.getlength(' ')
    x = (m['x1'] if rtl else m['x0']) * S
    for u in units:
        ul = font.getlength(u, direction='rtl') if rtl else font.getlength(u)
        ox, oy = (int(ul) + size, int(size * 1.6)) if rtl else (size, int(size * 1.5))
        g = Image.new('L', (ox + size, size * 3), 0) if rtl else Image.new('L', (size * 3, size * 3), 0)
        if rtl:
            ImageDraw.Draw(g).text((ox, oy), u, font=font, fill=255, anchor='rs', direction='rtl')
        else:
            ImageDraw.Draw(g).text((ox, oy), u, font=font, fill=255, anchor='ls')
        sc, rot, jit = 1.0, tilt, 0.0
        if rng is not None:
            rot += rng.uniform(-2.5, 2.5) if rtl else rng.uniform(-3, 3)
            sc = rng.uniform(0.97, 1.03)
            jit = rng.uniform(-0.03, 0.03) * m['glyph_h'] * S
        g = g.rotate(rot, resample=Image.BICUBIC, center=(ox, oy))
        if sc != 1.0:
            g = g.resize((int(g.width * sc), int(g.height * sc)), Image.BICUBIC)
        base = (m['slope'] * x / S + m['intercept'] + boff) * S + jit
        hi.paste(255, (int(x - ox * sc), int(base - oy * sc)), g)
        step = ((ul + space) if rtl else font.getlength(u)) * adv * (rng.uniform(0.96, 1.05) if rng is not None else 1.0)
        x += -step if rtl else step
    return np.asarray(hi).astype(np.float32) / 255


def stroke_match(cov, sw, S):
    """Grow or thin hi-res strokes to the old pen width."""
    solid = (cov > 0.5).astype(np.uint8)
    dist = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
    ridge = (dist > 0.5) & (dist >= cv2.dilate(dist, np.ones((3, 3), np.uint8)))
    have = 2 * np.median(dist[ridge]) - 1 if ridge.any() else sw * S
    delta = (sw * S - have) / 2
    r = int(round(abs(delta)))
    if r >= 1:
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        cov = (cv2.dilate if delta > 0 else cv2.erode)(cov, ker)
    return cov


def glyph_stats(alpha):
    """Same measure analyze() uses: median tall-component height, x extent."""
    core = (alpha > 0.3).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(core, 8)
    st = st[1:][st[1:, cv2.CC_STAT_AREA] >= 6]
    if not len(st):
        return 1.0, 1.0
    hs = st[:, cv2.CC_STAT_HEIGHT]
    gh = float(np.median(hs[hs >= 0.5 * hs.max()]))
    ext = float((st[:, 0] + st[:, 2]).max() - st[:, 0].min())
    return gh, ext


def render_text(text, font_path, m, old_text, rng, S=4, sw=None, hscale=1.0, rtl=False):
    """Coverage of the new text in the rectified frame, matched to the old writing.
    Size, baseline position and (with old_text) advance are calibrated by rendering
    the old text and measuring it exactly as the photo was measured."""
    Hh, Ww = m['shape']
    sw = m['stroke'] if sw is None else sw
    calib = old_text or text
    probe = ImageFont.truetype(font_path, 200)
    if rtl:
        b = probe.getbbox(calib, direction='rtl')
        ref = b[3] - b[1]
    else:
        ref = np.median([probe.getbbox(c)[3] - probe.getbbox(c)[1] for c in '0123456789'])
    size = max(8, int(round(200 * m['glyph_h'] * S / ref)))
    adv, boff = 1.0, 0.0
    xc = (m['x0'] + m['x1']) / 2
    for _ in range(3):
        font = ImageFont.truetype(font_path, size)
        cov = cv2.resize(stroke_match(layout(calib, font, size, adv, m, S, rtl=rtl, boff=boff), sw, S), (Ww, Hh), interpolation=cv2.INTER_AREA)
        a = cv2.GaussianBlur(cov, (0, 0), m['blur']) if m['blur'] > 0 else cov
        gh, ext = glyph_stats(a)
        sl, ic = baseline_fit(a > 0.3, rtl)
        boff += (m['slope'] * xc + m['intercept']) - (sl * xc + ic)
        size = max(8, int(round(size * m['glyph_h'] * hscale / gh)))
        if old_text:
            adv *= (m['x1'] - m['x0']) / ext
    font = ImageFont.truetype(font_path, size)
    cov = stroke_match(layout(text, font, size, adv, m, S, rng, rtl=rtl, boff=boff), sw, S)
    return cv2.resize(cov, (Ww, Hh), interpolation=cv2.INTER_AREA)


def ink_layer(cov, m, rng, blur=None):
    """Alpha of the new ink: pen pressure field, ballpoint skips, camera blur,
    then matched to the old strokes' alpha distribution (median and 90th pct)."""
    h, w = cov.shape
    press = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), max(2.0, m['glyph_h'] / 10))
    press /= max(1e-6, press.std())
    a = cov * (1 + (m['apress'] / max(m['amax'], 1e-3)) * press)
    a *= 1 - 0.12 * (rng.random((h, w)).astype(np.float32) - 0.5)
    blur = m['blur'] if blur is None else blur
    if blur > 0.05:
        a = cv2.GaussianBlur(a, (0, 0), blur)
    a = np.clip(a, 0, None)
    stroke = a > 0.3
    if stroke.sum() > 20:
        # a' = g * a^gamma maps the new median and 90th pct onto the old ones; 0 stays 0
        q50, q90 = np.quantile(a[stroke], [0.5, 0.9])
        t50, t90 = m['a_q']
        gam = float(np.clip(np.log(t90 / t50) / max(np.log(q90 / q50), 1e-3), 0.5, 2.0))
        a = (t50 / q50 ** gam) * a ** gam
    return np.clip(a, 0, 1)


# ---------- io ----------

def save_like(src_path, out_path, rgb):
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8))
    ext = os.path.splitext(out_path)[1].lower()
    if ext in ('.jpg', '.jpeg'):
        try:
            srcim = Image.open(src_path)
            if srcim.format == 'JPEG' and getattr(srcim, 'quantization', None):
                im.save(out_path, 'JPEG', qtables=srcim.quantization, subsampling=2,
                        exif=srcim.info.get('exif', b''), icc_profile=srcim.info.get('icc_profile'))
                return
        except Exception as e:
            print('note: could not reuse JPEG tables:', e, file=sys.stderr)
        im.save(out_path, 'JPEG', quality=90)
    else:
        im.save(out_path)


def sheet(before, after, quad, path):
    q = np.float32(quad).reshape(4, 2)
    x0, y0 = np.maximum(q.min(0) - 60, 0).astype(int)
    x1, y1 = (q.max(0) + 60).astype(int)
    a = before[y0:y1, x0:x1]
    b = after[y0:y1, x0:x1]
    s = min(2.0, 1400 / a.shape[1])
    a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
    b = cv2.resize(b, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
    gap = np.ones((12, a.shape[1], 3), np.float32)
    cv2.imwrite(path, cv2.cvtColor((np.vstack([a, gap, b]) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('inp')
    ap.add_argument('out')
    ap.add_argument('--quad', required=True)
    ap.add_argument('--text')
    ap.add_argument('--font')
    ap.add_argument('--check-quad', action='store_true', help='draw the quad onto OUT and stop (check the region first)')
    ap.add_argument('--old-text')
    ap.add_argument('--ink', help='#rrggbb pen colour as photographed (default: detect)')
    ap.add_argument('--erase', choices=['auto', 'photocraft', 'opencv'], default='auto',
                    help='auto: line-period copy when the text sits on a printed rule (dots, lines), else PhotoCraft content-aware fill')
    ap.add_argument('--seed', type=int, default=3)
    ap.add_argument('--debug')
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    quad = [float(v) for v in a.quad.split(',')]
    bgr = cv2.imread(a.inp, cv2.IMREAD_COLOR)
    if bgr is None:
        raise SystemExit(f'cannot read {a.inp}')
    if a.check_quad:
        cv2.polylines(bgr, [np.int32(np.reshape(quad, (4, 2)))], True, (0, 0, 255), 2)
        cv2.imwrite(a.out, bgr)
        return
    if not (a.text and a.font):
        ap.error('--text and --font are required')
    photo = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    Hm, size, inner = rectifier(quad)
    R = to_rect(photo, Hm, size)
    rtl = is_rtl(a.text) or is_rtl(a.old_text)
    m = analyze(R, inner, a.ink, rtl=rtl)
    m['inner'] = inner
    m['shape'] = R.shape[:2]
    before = metrics(m)
    # erase mask: core ink + its blur halo
    grow = max(2, int(np.ceil(2 * m['blur'] + 1)))
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
    mask_r = cv2.dilate(m['core'].astype(np.uint8), ker).astype(bool)
    mask_p = (to_photo(mask_r.astype(np.float32), Hm, photo.shape, cv2.INTER_LINEAR) > 0.1)
    work = a.debug or tempfile.mkdtemp(prefix='ptr-')
    os.makedirs(work, exist_ok=True)
    filled = None
    erase = a.erase
    if erase == 'auto':
        P = line_period(m['ratio'], mask_r, inner)
        erase = 'opencv' if P else 'photocraft'
        print(f'erase: {erase}' + (f' (printed rule, period {P:.0f}px)' if P else ''), file=sys.stderr)
    if erase == 'photocraft':
        try:
            filled = erase_photocraft(a.inp, (mask_p * 255).astype(np.uint8), 1, os.path.abspath(work))
        except Exception as e:
            print('PhotoCraft erase failed, using OpenCV:', e, file=sys.stderr)
    if filled is None:
        FR = erase_opencv(R, m, mask_r)
        fp = to_photo(FR, Hm, photo.shape, cv2.INTER_CUBIC)
        feather = cv2.GaussianBlur(mask_p.astype(np.float32), (0, 0), 1.0)[..., None]
        filled = photo * (1 - feather) + fp * feather
    # new ink, drawn in the rectified frame, composited in photo space; then
    # measured like the original and corrected (stroke, blur, height), 4 passes max
    T = np.array(m['T'], np.float32)
    sw_t, blur_t, hs_t = m['stroke'], m['blur'], 1.0

    def compose(sw_t, blur_t, hs_t):
        r = np.random.default_rng(a.seed)
        cov = render_text(a.text, a.font, m, a.old_text, r, sw=sw_t, hscale=hs_t, rtl=rtl)
        alpha_p = to_photo(ink_layer(cov, m, r, blur=blur_t), Hm, photo.shape, cv2.INTER_LINEAR)
        out = filled * (1 - alpha_p[..., None] * (1 - T))
        nz = r.normal(0, 1, out.shape).astype(np.float32) * np.array(m['noise'], np.float32)
        return np.clip(out + nz * np.clip(alpha_p, 0, 1)[..., None] * 0.6, 0, 1)

    for it in range(4):
        out = compose(sw_t, blur_t, hs_t)
        m2 = analyze(to_rect(out, Hm, size), inner, T=m['T'], rtl=rtl)
        d_sw, d_bl, d_h = m['stroke'] - m2['stroke'], m['blur'] - m2['blur'], m['glyph_h'] / m2['glyph_h']
        print(f'pass {it + 1}: stroke {m2["stroke"]:.2f}/{m["stroke"]:.2f}  blur {m2["blur"]:.1f}/{m["blur"]:.1f}  '
              f'height {m2["glyph_h"]:.1f}/{m["glyph_h"]:.1f}', file=sys.stderr)
        if abs(d_sw) < 0.5 and abs(d_bl) < 0.15 and abs(d_h - 1) < 0.03:
            break
        sw_t = max(1.0, sw_t + d_sw)
        blur_t = float(np.sqrt(max(0.0, blur_t ** 2 + np.sign(d_bl) * abs(m['blur'] ** 2 - m2['blur'] ** 2))))
        hs_t *= d_h
    save_like(a.inp, a.out, out)
    # re-measure the saved file (after JPEG)
    res = cv2.cvtColor(cv2.imread(a.out, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    m2 = analyze(to_rect(res, Hm, size), inner, T=m['T'], rtl=rtl)
    after = metrics(m2)
    print(json.dumps({'old': before, 'new': after}, indent=1))
    if a.debug:
        cv2.imwrite(os.path.join(a.debug, 'rect_before.png'), cv2.cvtColor((R * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
        cv2.imwrite(os.path.join(a.debug, 'rect_mask.png'), (mask_r * 255).astype(np.uint8))
        cv2.imwrite(os.path.join(a.debug, 'filled.png'), cv2.cvtColor((np.clip(filled, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
        sheet(photo, res, quad, os.path.join(a.debug, 'before_after.png'))
        json.dump({'old': before, 'new': after}, open(os.path.join(a.debug, 'metrics.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
