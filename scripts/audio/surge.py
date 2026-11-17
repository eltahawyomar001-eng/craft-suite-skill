"""Surge XT from code: render synth sounds offline with Surge's own engine.

The SFX half of the audio pipeline (with jfxr): stylized effects, UI
feedback, impacts and custom synth sounds. surgepy (Surge XT's engine as a
Python module, built by install-audio.sh) runs in Python 3.12 with numpy:

    uv run --no-project --python 3.12 --with numpy python my_sound.py

    from surge import Surge
    s = Surge()                                        # 48 kHz, init patch
    s.load('Slowboat/Mallets/Kalimba')                 # a factory patch, or build from scratch:
    s.set('Osc 1 Type', 'Sine')                        # by display name; value or display text
    s.set('Amp EG Attack', -6.0); s.set('Amp EG Release', -2.0)
    s.set('Filter 1 Cutoff', 2.0, scene='A')
    audio = s.render([(0.0, 0.25, 72, 100)], seconds=1.2,                  # (t, dur, key, velocity)
                     automate=lambda t, s: s.bend(0, 0.2 * t))             # every 32 samples
    s.write('pluck.wav', audio)

Parameters are named as Surge shows them ("Osc 1 Pitch", "Filter 1 Cutoff",
"Amp EG Attack", "LFO 1 Rate", "FX A1 FX Type", "Global Volume"); scene ones
take scene='A'|'B'. `python surge.py params` lists them all with ranges and
current values; `python surge.py patches [filter]` lists the factory patches.
Values are in Surge's native units (as setParamVal takes them: envelope times
in log2 seconds, cutoff in semitones from 440 Hz, pitch in semitones …); pass a
display string to pick an enum ('Sine', 'Lowpass') — see `info(name)`.
"""
from __future__ import annotations

import os
import struct
import sys

HERE = os.path.expanduser('~/craft-suite/apps/surge')
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import surgepy  # noqa: E402

DATA = os.path.join(HERE, 'data')
PATCH_DIRS = [os.path.join(DATA, 'patches_factory'), os.path.join(DATA, 'patches_3rdparty')]
C = surgepy.constants
GROUPS = ['cg_GLOBAL', 'cg_OSC', 'cg_MIX', 'cg_FILTER', 'cg_ENV', 'cg_LFO', 'cg_FX']


def patches(filt: str = '') -> list[str]:
    out = []
    for root in PATCH_DIRS:
        for d, _, files in os.walk(root):
            for f in files:
                if f.endswith('.fxp'):
                    rel = os.path.relpath(os.path.join(d, f), root)[:-4]
                    if filt.lower() in rel.lower():
                        out.append(rel)
    return sorted(out)


def patch_path(name: str) -> str:
    if os.path.isfile(name):
        return name
    for root in PATCH_DIRS:
        p = os.path.join(root, name if name.endswith('.fxp') else name + '.fxp')
        if os.path.isfile(p):
            return p
    hits = patches(name)
    if len(hits) == 1:
        return patch_path(hits[0])
    raise FileNotFoundError(f'no Surge patch {name!r}' + (f' (did you mean {hits[:8]})' if hits else ''))


class Surge:
    def __init__(self, sr: int = 48000, patch: str | None = None):
        self.sr = sr
        self.s = surgepy.createSurge(sr)
        self.block = self.s.getBlockSize()
        self._index()
        if patch:
            self.load(patch)

    def _index(self):
        self.params: dict[str, object] = {}
        for g in GROUPS:
            for e in self.s.getControlGroup(getattr(C, g)).getEntries():
                scene = e.getScene()           # 0 global, 1 = A, 2 = B
                for p in e.getParams():
                    key = p.getName() if scene == 0 else f"{'AB'[scene - 1]}:{p.getName()}"
                    self.params.setdefault(key, p)

    def _p(self, name: str, scene: str = 'A'):
        p = self.params.get(f'{scene}:{name}') or self.params.get(name)
        if p is None:
            close = [k for k in self.params if name.lower() in k.lower()][:10]
            raise KeyError(f'no Surge parameter {name!r}' + (f' (close: {close})' if close else ''))
        return p

    def load(self, patch: str) -> 'Surge':
        if not self.s.loadPatch(patch_path(patch)):
            raise RuntimeError(f'Surge could not load {patch}')
        return self

    def save(self, path: str) -> str:
        self.s.savePatch(os.path.abspath(path))
        return path

    def set(self, name: str, value, scene: str = 'A') -> 'Surge':
        p = self._p(name, scene)
        if isinstance(value, str):
            lo, hi = int(self.s.getParamMin(p)), int(self.s.getParamMax(p))
            for v in range(lo, hi + 1):
                self.s.setParamVal(p, v)
                if self.s.getParamDisplay(p).lower() == value.lower():
                    return self
            raise ValueError(f'{name}: no option {value!r}')
        self.s.setParamVal(p, float(value))
        return self

    def options(self, name: str, scene: str = 'A') -> list[str]:
        """The display names an enum parameter can take (filter types, LFO shapes, FX …)."""
        p = self._p(name, scene)
        keep = self.s.getParamVal(p)
        lo, hi = int(self.s.getParamMin(p)), int(self.s.getParamMax(p))
        out = []
        for v in range(lo, hi + 1):
            self.s.setParamVal(p, v)
            out.append(self.s.getParamDisplay(p))
        self.s.setParamVal(p, keep)
        return out

    def get(self, name: str, scene: str = 'A') -> float:
        return self.s.getParamVal(self._p(name, scene))

    def display(self, name: str, scene: str = 'A') -> str:
        return self.s.getParamDisplay(self._p(name, scene))

    def info(self, name: str, scene: str = 'A') -> str:
        return self.s.getParamInfo(self._p(name, scene))

    def mod(self, target: str, source: str, depth: float, scene: str = 'A', index: int = 0) -> 'Surge':
        """Route a modulator to a parameter: source is a Surge mod source name
        without 'ms_' — 'lfo1'..'lfo6' (voice), 'slfo1'..'slfo6' (scene),
        'ampeg', 'filtereg', 'velocity', 'keytrack', 'random_bipolar',
        'random_unipolar', 'modwheel', 'pitchbend', 'timbre', 'alternate_bipolar'.
        depth is 0..1 of the target's range (negative inverts)."""
        ms = getattr(C, f'ms_{source}')
        p = self._p(target, scene)
        src = self.s.getModSource(ms)
        if not self.s.isValidModulation(p, src):
            raise ValueError(f'{source} cannot modulate {target}')
        self.s.setModDepth01(p, src, float(depth), 'AB'.index(scene), index)
        return self

    def bend(self, channel: int, semis: float, range_semis: float = 2.0) -> None:
        """Pitch bend in semitones (within the patch's bend range, default ±2)."""
        v = int(max(-8192, min(8191, semis / range_semis * 8192)))
        self.s.pitchBend(channel, v)

    def render(self, notes, seconds: float, automate=None, channel: int = 0) -> np.ndarray:
        """notes: (start s, length s, midi key, velocity[, detune cents]). Returns float32 (2, n)."""
        n_blocks = int(np.ceil(seconds * self.sr / self.block))
        out = np.zeros((2, n_blocks * self.block), np.float32)
        ev = []
        for n in notes:
            t, d, k, v = n[:4]
            det = int(n[4]) if len(n) > 4 else 0
            ev.append((t, 1, k, v, det))
            ev.append((t + d, 0, k, v, det))
        ev.sort(key=lambda e: (e[0], e[1]))
        i = 0
        for b in range(n_blocks):
            t = b * self.block / self.sr
            while i < len(ev) and ev[i][0] <= t:
                _, on, k, v, det = ev[i]
                if on:
                    self.s.playNote(channel, int(k), int(v), det)
                else:
                    self.s.releaseNote(channel, int(k), 0)
                i += 1
            if automate:
                automate(t, self)
            self.s.process()
            out[:, b * self.block:(b + 1) * self.block] = self.s.getOutput()
        self.s.allNotesOff()
        return out[:, :int(seconds * self.sr)]

    def write(self, path: str, audio: np.ndarray, mono: bool = False) -> str:
        return write_wav(path, audio, self.sr, mono=mono)


def write_wav(path: str, audio: np.ndarray, sr: int, mono: bool = False) -> str:
    """32-bit float WAV (no clipping on the way to Audacity)."""
    a = np.asarray(audio, np.float32)
    if a.ndim == 1:
        a = a[None, :]
    if mono:
        a = a.mean(axis=0, keepdims=True)
    ch, n = a.shape
    data = a.T.astype('<f4').tobytes()
    with open(path, 'wb') as f:
        f.write(b'RIFF' + struct.pack('<I', 36 + len(data)) + b'WAVE')
        f.write(b'fmt ' + struct.pack('<IHHIIHH', 16, 3, ch, sr, sr * ch * 4, ch * 4, 32))
        f.write(b'data' + struct.pack('<I', len(data)) + data)
    return os.path.abspath(path)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'patches':
        print('\n'.join(patches(sys.argv[2] if len(sys.argv) > 2 else '')))
    elif len(sys.argv) > 1 and sys.argv[1] == 'params':
        s = Surge(patch=sys.argv[2] if len(sys.argv) > 2 else None)
        for k, p in s.params.items():
            print(f'{k:42s} {s.s.getParamMin(p):>9.3f} .. {s.s.getParamMax(p):<9.3f} = {s.s.getParamDisplay(p)}')
    elif len(sys.argv) > 3 and sys.argv[1] == 'note':
        # surge.py note PATCH OUT.wav [key=60] [seconds=1.5] [hold=0.5]
        s = Surge(patch=sys.argv[2])
        key = int(sys.argv[4]) if len(sys.argv) > 4 else 60
        secs = float(sys.argv[5]) if len(sys.argv) > 5 else 1.5
        hold = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
        print(s.write(sys.argv[3], s.render([(0, hold, key, 100)], secs)))
    else:
        print(__doc__)
