#!/usr/bin/env python3
"""Real instruments from MIDI: a small sampler for recorded sample libraries.

General MIDI soundfonts (fluidsynth + MuseScore_General) sound like a 1990s keyboard. Real
scores are played by recorded instruments: every note a recording of that instrument at
that pitch and loudness, the next louder layer blended in as the player digs in, the next
round-robin take on a repeated note, the string's own release, the hall around it. This
module does that from plain WAV folders (no SFZ needed): it measures each sample's pitch
from the audio and sorts its loudness layers by level, so any folder of single notes works
(VSCO 2 Community Edition, VCSL, ... CC0 libraries under ~/craft-suite/samples).

    from sampler import Instrument, Section, render_midi, room_ir, write
    piano = Instrument('~/craft-suite/samples/VSCO-2-CE/Keys/Upright Piano', release=0.35, pedal=1.6)
    mix = render_midi('tune.mid', {'piano': piano}, sr=48000)      # instrument name -> sound
    write('tune.wav', mix, 48000)

Instrument(folder, *, release, sustain=False, pedal=0, attack=0, gain=1, pan=0, glob='*.wav',
           detune_cents=0, swell=0)
  release   seconds of the release tail after note-off (damper, bow lift)
  sustain   True for bowed/blown notes: notes longer than the recording loop it smoothly
  pedal     piano only: hold each note this many times its length longer (a sustain pedal
            that changes with the harmony), up to 2.5 s
  swell     0..1: a bowed note's breath (grows, then eases) for slow strings
  keymap    name -> MIDI key, for libraries that number their files (else measured / named)
Section([(lo, hi, Instrument), ...]) plays each note on the instrument whose range holds it
(string section: basses, cellos, violas, violins).

The pitch of every sample is measured (autocorrelation over the steady part) and cached in
<folder>/.sampler.json, so files may be named anything. Nothing is sent anywhere.
"""
from __future__ import annotations

import glob as _glob
import json
import math
import os

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000


# ---------------------------------------------------------------- io

def read(path, sr=SR):
    rate, x = wavfile.read(path)
    if x.dtype == np.int16:
        x = x.astype(np.float32) / 32768.0
    elif x.dtype == np.int32:
        x = x.astype(np.float32) / 2147483648.0
    elif x.dtype == np.uint8:
        x = (x.astype(np.float32) - 128) / 128.0
    else:
        x = x.astype(np.float32)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    elif x.shape[1] > 2:
        x = x[:, :2]
    if rate != sr:
        g = math.gcd(rate, sr)
        x = signal.resample_poly(x, sr // g, rate // g, axis=0).astype(np.float32)
    return x


def write(path, x, sr=SR, peak=0.89):
    x = np.asarray(x, np.float32)
    m = np.abs(x).max() + 1e-9
    if peak:
        x = x * (peak / m)
    wavfile.write(path, sr, (np.clip(x, -1, 1) * 32767).astype(np.int16))


# ---------------------------------------------------------------- analysis

def f0(x, sr):
    """fundamental of a single note, from its steady part (YIN-style difference function)"""
    m = x.mean(1)
    n = len(m)
    a = int(min(n * 0.25, sr * 0.12))
    seg = m[a:a + int(sr * 0.5)]
    if len(seg) < sr * 0.08:
        seg = m[:int(sr * 0.5)]
    seg = seg - seg.mean()
    lo, hi = int(sr / 4200), int(sr / 25)
    w = len(seg) - hi
    if w < 512:
        return None
    seg = seg[:w + hi]
    d = np.array([np.sum((seg[:w] - seg[t:t + w]) ** 2) for t in range(lo, hi)])
    cm = d * np.arange(1, len(d) + 1) / (np.cumsum(d) + 1e-12)       # cumulative mean normalised
    idx = np.nonzero(cm < 0.15)[0]
    i = int(idx[0]) if len(idx) else int(np.argmin(cm))
    while i + 1 < len(cm) and cm[i + 1] < cm[i]:
        i += 1
    if 0 < i < len(cm) - 1:                                            # parabolic refinement
        y0, y1, y2 = cm[i - 1], cm[i], cm[i + 1]
        i = i + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
    return sr / (lo + i)


def _note_hint(name):
    """'A#2', 'C4', 'Bb3' inside a file name -> MIDI number (C4 = 60), else None"""
    import re
    for tok in re.split(r'[_\s\-.]', name):
        mm = re.fullmatch(r'([A-Ga-g])([#b]?)(-?\d)', tok)
        if mm:
            pc = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}[mm.group(1).lower()]
            pc += {'#': 1, 'b': -1, '': 0}[mm.group(2)]
            return (int(mm.group(3)) + 1) * 12 + pc
    return None


def _rr(name):
    import re
    mm = re.search(r'rr(\d+)', name, re.I) or re.search(r'_(\d)(?:_sum)?\.wav$', name, re.I)
    return int(mm.group(1)) if mm else 1


# ---------------------------------------------------------------- instruments

class Instrument:
    def __init__(self, folder, *, release=0.3, sustain=False, pedal=0.0, attack=0.0, gain=1.0, pan=0.0,
                 glob='*.wav', detune_cents=0.0, swell=0.0, sr=SR, max_len=12.0, keymap=None):
        self.folder = os.path.expanduser(folder)
        self.release, self.sustain, self.pedal, self.attack = release, sustain, pedal, attack
        self.gain, self.pan, self.detune, self.swell, self.sr, self.max_len = gain, pan, detune_cents, swell, sr, max_len
        self.keymap = keymap            # optional name -> MIDI key, when a library numbers its files
        files = sorted(_glob.glob(os.path.join(self.folder, glob)))
        if not files:
            raise SystemExit('no samples in ' + self.folder)
        self.regions = self._analyse(files)
        self.keys = sorted({r['key'] for r in self.regions})
        self._cache = {}
        self._rr = {}

    def _analyse(self, files):
        cpath = os.path.join(self.folder, '.sampler.json')
        cache = json.load(open(cpath)) if os.path.exists(cpath) else {}
        out = []
        changed = False
        for p in files:
            name = os.path.basename(p)
            if name not in cache:
                x = read(p, self.sr)
                f = f0(x, self.sr)
                key = 69 + 12 * math.log2(f / 440.0) if f else None      # measured, raw
                peak = float(np.abs(x).max())
                rms = float(np.sqrt(np.mean(x[: int(self.sr * 0.4)] ** 2)))
                cache[name] = {'key': key, 'peak': peak, 'rms': rms, 'len': len(x) / self.sr}
                changed = True
            c = dict(cache[name])
            # a note named in the file name wins (bells and bars fool any pitch detector);
            # the measurement only adds the fine tuning when it agrees
            hint = _note_hint(name)
            if hint is not None:
                c['key'] = hint + (c['key'] - round(c['key']) if c['key'] is not None and abs(c['key'] - hint) < 0.5 else 0.0)
            if self.keymap is not None:
                km = self.keymap(name)
                if km is not None:
                    # keep the measured fine tuning only when it agrees with the map
                    c['key'] = km + (c['key'] - round(c['key']) if c['key'] and abs(c['key'] - km) < 0.5 else 0.0)
            if c['key'] is None:
                continue
            out.append({'path': p, 'key': int(round(c['key'])), 'cents': (c['key'] - round(c['key'])) * 100,
                        'rms': c['rms'], 'rr': _rr(name), 'len': c['len']})
        if changed:
            json.dump(cache, open(cpath, 'w'), indent=0)
        # loudness layers per key, softest first
        by = {}
        for r in out:
            by.setdefault(r['key'], []).append(r)
        for k, rs in by.items():
            levels = sorted({round(math.log10(r['rms'] + 1e-9), 1) for r in rs})
            for r in rs:
                lv = round(math.log10(r['rms'] + 1e-9), 1)
                r['layer'] = levels.index(lv)
                r['nlayers'] = len(levels)
        return out

    def _load(self, path, shift):
        key = (path, round(shift, 3))
        if key not in self._cache:
            x = self._cache.get((path, 0.0))
            if x is None:
                x = read(path, self.sr)
                self._cache[(path, 0.0)] = x
            if abs(shift) > 1e-4:
                x = _repitch(x, 2 ** (shift / 12.0))
            self._cache[key] = x
        return self._cache[key]

    def _pick(self, pitch, vel):
        k = min(self.keys, key=lambda kk: (abs(kk - pitch), kk > pitch))
        rs = [r for r in self.regions if r['key'] == k]
        n = max(r['nlayers'] for r in rs)
        pos = (vel / 127.0) ** 0.85 * (n - 1)
        l0, l1 = int(math.floor(pos)), int(math.ceil(pos))
        w = pos - l0

        def take(layer):
            cands = [r for r in rs if r['layer'] == layer] or rs
            i = self._rr.get((k, layer), 0)
            self._rr[(k, layer)] = i + 1
            return cands[i % len(cands)]
        return k, take(l0), take(l1), w

    def note(self, pitch, vel, dur, rng=None):
        """one note as a stereo array (starts at its onset)"""
        k, a, b, w = self._pick(pitch, vel)
        hold = dur * (1.0 + self.pedal) if self.pedal else dur
        hold = min(hold, dur + 2.5) if self.pedal else hold
        total = min(hold + self.release * 3.0, self.max_len if not self.sustain else hold + self.release * 3.0)

        def voice(r):
            shift = pitch - r['key'] - r['cents'] / 100.0 + self.detune / 100.0
            x = self._load(r['path'], shift)
            need = int(total * self.sr)
            if len(x) < need:
                x = _loop(x, need, self.sr) if self.sustain else np.pad(x, ((0, need - len(x)), (0, 0)))
            return x[:need]
        x = voice(a) if w < 0.02 or a is b else voice(a) * math.cos(w * math.pi / 2) + voice(b) * math.sin(w * math.pi / 2)
        n = len(x)
        t = np.arange(n) / self.sr
        env = np.ones(n, np.float32)
        if self.attack > 0:
            env *= np.clip(t / self.attack, 0, 1) ** 1.5
        else:
            env[: int(0.002 * self.sr)] *= np.linspace(0, 1, int(0.002 * self.sr))
        if self.swell:
            u = np.clip(t / max(hold, 0.05), 0, 1)
            env *= (1 - self.swell * 0.35) + self.swell * 0.35 * np.sin(np.pi * np.minimum(u * 1.15, 1.0))
        rel = np.clip((t - hold) / max(self.release, 0.01), 0, None)
        env *= np.where(t > hold, np.exp(-4.6 * rel), 1.0)          # -40 dB over one release time
        env[-int(0.01 * self.sr):] *= np.linspace(1, 0, int(0.01 * self.sr))
        g = self.gain * (0.25 + 0.75 * (vel / 127.0) ** 1.1)
        L = math.cos((self.pan + 1) * math.pi / 4) * math.sqrt(2)
        R = math.sin((self.pan + 1) * math.pi / 4) * math.sqrt(2)
        return (x * env[:, None] * g * np.array([L, R], np.float32)).astype(np.float32)


class Section:
    """several instruments sharing one part, each taking the notes in its range"""
    def __init__(self, members):
        self.members = members          # [(lo, hi, Instrument)]

    def note(self, pitch, vel, dur, rng=None):
        for lo, hi, ins in self.members:
            if lo <= pitch <= hi:
                return ins.note(pitch, vel, dur, rng)
        lo, hi, ins = min(self.members, key=lambda m: min(abs(pitch - m[0]), abs(pitch - m[1])))
        return ins.note(pitch, vel, dur, rng)


def _repitch(x, ratio):
    """play the recording `ratio` times faster (4-point Hermite interpolation)"""
    n = int(len(x) / ratio) - 3
    if n <= 4:
        return x[:4]
    pos = np.arange(n) * ratio
    i = pos.astype(np.int64)
    f = (pos - i)[:, None].astype(np.float32)
    xm1 = x[np.maximum(i - 1, 0)]
    x0, x1, x2 = x[i], x[i + 1], x[np.minimum(i + 2, len(x) - 1)]
    c1 = 0.5 * (x1 - xm1)
    c2 = xm1 - 2.5 * x0 + 2 * x1 - 0.5 * x2
    c3 = 0.5 * (x2 - xm1) + 1.5 * (x0 - x1)
    return (((c3 * f + c2) * f + c1) * f + x0).astype(np.float32)


def _loop(x, need, sr):
    """extend a sustained note: repeat its steady middle with equal-power crossfades"""
    a, b = int(len(x) * 0.3), int(len(x) * 0.85)
    seg = x[a:b]
    xf = min(int(0.25 * sr), len(seg) // 3)
    out = x[:b].copy()
    fade = np.linspace(0, math.pi / 2, xf)[:, None]
    while len(out) < need:
        head = seg[:xf] * np.sin(fade) + out[-xf:] * np.cos(fade)
        out = np.concatenate([out[:-xf], head, seg[xf:]])
    return out


# ---------------------------------------------------------------- performance

def render_notes(notes, inst, seconds, sr=SR, humanize=0.0, seed=1):
    """notes: [(start_s, pitch, velocity, dur_s)]"""
    rng = np.random.default_rng(seed)
    out = np.zeros((int((seconds + 4) * sr), 2), np.float32)
    for st, p, v, d in sorted(notes):
        if humanize:
            st = max(0.0, st + rng.normal(0, 0.006 * humanize))
            v = int(np.clip(v + rng.normal(0, 4 * humanize), 1, 127))
        y = inst.note(p, v, d, rng)
        i = int(st * sr)
        j = min(len(out), i + len(y))
        out[i:j] += y[: j - i]
    return out


def render_midi(path, mapping, sr=SR, humanize=0.6, seed=1, tail=4.0):
    """every track of a MIDI file through the instrument named like the track (or its
    program name); tracks with no instrument are skipped and reported"""
    import pretty_midi
    pm = pretty_midi.PrettyMIDI(path)
    seconds = pm.get_end_time() + tail
    mix = np.zeros((int((seconds + 4) * sr), 2), np.float32)
    for k, tr in enumerate(pm.instruments):
        ins = mapping.get(tr.name) or mapping.get(pretty_midi.program_to_instrument_name(tr.program))
        if ins is None:
            print('  no instrument for track', tr.name)
            continue
        notes = [(n.start, n.pitch, n.velocity, n.end - n.start) for n in tr.notes]
        y = render_notes(notes, ins, seconds, sr, humanize, seed + k)
        mix[: len(y)] += y[: len(mix)]
    return mix[: int(seconds * sr)]


# ---------------------------------------------------------------- the room

def room_ir(rt60=1.3, sr=SR, predelay=0.014, size=1.0, seed=3, brightness=0.55):
    """a hall's impulse response: early reflections, then a stereo tail whose highs die
    sooner than its lows (as air and plaster absorb them)"""
    rng = np.random.default_rng(seed)
    n = int(sr * (predelay + rt60 * 1.4))
    t = np.arange(n) / sr
    ir = np.zeros((n, 2), np.float32)
    bands = [(None, 350, 1.25), (350, 2800, 1.0), (2800, None, brightness)]
    tail_t = np.clip(t - predelay, 0, None)
    for lo, hi, k in bands:
        nz = rng.standard_normal((n, 2)).astype(np.float32)
        if lo and hi:
            sos = signal.butter(2, [lo, hi], 'bandpass', fs=sr, output='sos')
        elif hi:
            sos = signal.butter(2, hi, 'lowpass', fs=sr, output='sos')
        else:
            sos = signal.butter(2, lo, 'highpass', fs=sr, output='sos')
        nz = signal.sosfilt(sos, nz, axis=0)
        ir += nz * (10 ** (-3 * tail_t / (rt60 * k)))[:, None]
    ir[t < predelay] = 0
    onset = (t >= predelay) & (t < predelay + 0.02)
    ir[onset] *= np.linspace(0.2, 1, onset.sum())[:, None]
    for _ in range(14):                                     # early reflections off walls and seats
        d = predelay * 0.4 + rng.uniform(0.003, 0.045) * size
        i = int(d * sr)
        ir[i, rng.integers(0, 2)] += rng.uniform(0.25, 0.7) * (1 - d * 8)
    return ir / (np.sqrt((ir ** 2).sum(0)).max() + 1e-9)


def reverb(x, ir, wet=0.25, dry=1.0):
    y = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], 1)
    return (x * dry + y * wet * (np.abs(x).max() / (np.abs(y).max() + 1e-9))).astype(np.float32)


if __name__ == '__main__':
    print(__doc__)
