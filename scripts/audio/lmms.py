"""LMMS from code: build a song (.mmp) and render it headless.

The soundtrack half of the audio pipeline: ACE-Step sketches a musical idea,
LMMS arranges, refines and loops it (and plays the instruments it has:
TripleOscillator, MalletsSTK, Organic, Kicker, sfxr, AudioFileProcessor as a
sampler, ZynAddSubFX, SF2), then Audacity finishes the export.

    from lmms import Song
    s = Song(bpm=84)
    keys = s.track('marimba', preset='MalletsSTK') or s.track('pad', instrument='tripleoscillator')
    keys.notes([(0, 1, 72, 90), (1, 1, 76, 80), (2, 2, 79, 80)])   # (beat, beats, midi key, volume)
    s.sample('idea', '/abs/acestep_take.wav', at_beat=0)           # audio on the timeline
    s.save('song.mmp'); s.render('song.wav', loop=True)

Positions are in beats (a quarter note in 4/4); LMMS stores ticks, 48 per beat.
Tracks can come from any LMMS preset (.xpf, see PRESETS) or from an
instrument plugin with attributes; `effects` take LADSPA (`('caps', 'Plate2x2',
{2: 0.005, 3: 0.75})`) or native plugin effects (`('reverbsc', {...})`).
The project is written in the 1.2 file format, which LMMS 1.3 upgrades on load.
"""
from __future__ import annotations

import os
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

APP = os.path.expanduser('~/craft-suite/apps/lmms/LMMS.app')
BIN = os.path.join(APP, 'Contents/MacOS/lmms')
SHARE = os.path.join(APP, 'Contents/share/lmms')
PRESETS = os.path.join(SHARE, 'presets')   # <Plugin>/<name>.xpf
SAMPLES = os.path.join(SHARE, 'samples')
TPB = 48                                      # ticks per beat


def preset_path(name: str) -> str:
    """'TripleOscillator/Square' / 'AudioFileProcessor/SString' / a path."""
    if os.path.isfile(name):
        return name
    p = os.path.join(PRESETS, name if name.endswith('.xpf') else name + '.xpf')
    if not os.path.isfile(p):
        raise FileNotFoundError(f'no LMMS preset {name!r} (see {PRESETS})')
    return p


def _effect(spec) -> ET.Element:
    """('caps', 'Plate2x2', {port: value}) for LADSPA, (name, {attr: value}) native."""
    if len(spec) == 3:
        lib, plugin, ports = spec
        e = ET.Element('effect', name='ladspaeffect', wet='1', on='1', autoquit='8000',
                       autoquit_numerator='4', autoquit_denominator='4', syncmode='0')
        c = ET.SubElement(e, 'ladspacontrols', ports=str(len(ports)))
        for k, v in ports.items():
            ET.SubElement(c, f'port{int(k):02d}', data=str(v))
        key = ET.SubElement(e, 'key')
        ET.SubElement(key, 'attribute', name='file', value=lib)
        ET.SubElement(key, 'attribute', name='plugin', value=plugin)
        return e
    name, attrs = spec
    e = ET.Element('effect', name=name, wet='1', on='1', autoquit='8000',
                   autoquit_numerator='4', autoquit_denominator='4', syncmode='0')
    ET.SubElement(e, f'{name}controls', {k: str(v) for k, v in attrs.items()})
    return e


def _fxchain(effects) -> ET.Element:
    fx = ET.Element('fxchain', numofeffects=str(len(effects or [])), enabled='1' if effects else '0')
    for spec in effects or []:
        fx.append(_effect(spec))
    return fx


@dataclass
class Track:
    el: ET.Element
    song: 'Song'
    patterns: int = 0

    def notes(self, notes, at_beat: float = 0, name: str | None = None):
        """notes: (beat, length in beats, midi key, volume 0-100[, pan -100..100])."""
        end = max((n[0] + n[1] for n in notes), default=1)
        bars = max(1, -(-end // self.song.num))
        p = ET.SubElement(self.el, 'pattern', type='1', muted='0', steps='16', name=name or f'p{self.patterns}',
                          pos=str(round(at_beat * TPB)), len=str(int(bars * self.song.num * TPB)))
        for n in notes:
            beat, length, key, vol = n[:4]
            pan = n[4] if len(n) > 4 else 0
            ET.SubElement(p, 'note', key=str(int(key)), vol=str(int(vol)), pos=str(round(beat * TPB)),
                          len=str(max(1, round(length * TPB))), pan=str(int(pan)))
        self.patterns += 1
        self.song.length = max(self.song.length, at_beat + bars * self.song.num)
        return self


@dataclass
class Song:
    bpm: float = 90
    num: int = 4
    den: int = 4
    master_vol: int = 100
    length: float = 0                       # in beats, grows as clips are added
    tracks: list = field(default_factory=list)

    def track(self, name: str, instrument: str = 'tripleoscillator', attrs: dict | None = None,
              preset: str | None = None, vol: int = 80, pan: int = 0, basenote: int = 57,
              effects=None, mixch: int = 0) -> Track:
        t = ET.Element('track', type='0', muted='0', solo='0', name=name)
        if preset:
            src = ET.parse(preset_path(preset)).getroot().find('.//instrumenttrack')
            it = src
            it.set('vol', str(vol))
            it.set('pan', str(pan))
            if effects is not None:
                old = it.find('fxchain')
                if old is not None:
                    it.remove(old)
                it.append(_fxchain(effects))
        else:
            it = ET.Element('instrumenttrack', pitch='0', vol=str(vol), mixch=str(mixch), pan=str(pan),
                            basenote=str(basenote), usemasterpitch='1', pitchrange='1')
            ins = ET.SubElement(it, 'instrument', name=instrument)
            ET.SubElement(ins, instrument, {k: str(v) for k, v in (attrs or {}).items()})
            it.append(_fxchain(effects))
        t.append(it)
        self.tracks.append(t)
        return Track(t, self)

    def sample(self, name: str, wav: str, at_beat: float = 0, vol: int = 100, pan: int = 0, effects=None):
        """An audio clip on its own sample track (an ACE-Step take, a Surge render…)."""
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                    wav], capture_output=True, text=True, check=True).stdout)
        beats = dur * self.bpm / 60
        t = ET.Element('track', type='2', muted='0', solo='0', name=name)
        st = ET.SubElement(t, 'sampletrack', vol=str(vol), pan=str(pan), mixch='0')
        st.append(_fxchain(effects))
        ET.SubElement(t, 'sampletco', muted='0', src=os.path.abspath(wav), pos=str(round(at_beat * TPB)),
                      len=str(round(beats * TPB)), off='0')
        self.tracks.append(t)
        self.length = max(self.length, at_beat + beats)
        return t

    def xml(self) -> ET.ElementTree:
        root = ET.Element('lmms-project', type='song', version='1.0', creator='LMMS', creatorversion='1.2.2')
        ET.SubElement(root, 'head', bpm=str(self.bpm), timesig_numerator=str(self.num),
                      timesig_denominator=str(self.den), mastervol=str(self.master_vol), masterpitch='0')
        song = ET.SubElement(root, 'song')
        tc = ET.SubElement(song, 'trackcontainer', type='song')
        for t in self.tracks:
            tc.append(t)
        mixer = ET.SubElement(song, 'fxmixer')
        ch = ET.SubElement(mixer, 'fxchannel', num='0', muted='0', volume='1', name='Master', soloed='0')
        ch.append(_fxchain([]))
        return ET.ElementTree(root)

    def save(self, path: str) -> str:
        tree = self.xml()
        ET.indent(tree)
        with open(path, 'wb') as f:
            f.write(b'<?xml version="1.0"?>\n<!DOCTYPE lmms-project>\n')
            tree.write(f, encoding='utf-8', xml_declaration=False)
        self.path = os.path.abspath(path)
        return self.path

    def render(self, out: str, fmt: str = 'wav', rate: int = 48000, loop: bool = False, float32: bool = True) -> str:
        """Render headless. `loop` renders exactly the song length so it tiles."""
        if not getattr(self, 'path', None):
            raise RuntimeError('save() first')
        return render(self.path, out, fmt=fmt, rate=rate, loop=loop, float32=float32)


def render(project: str, out: str, fmt: str = 'wav', rate: int = 48000, loop: bool = False, float32: bool = True) -> str:
    cmd = [BIN, 'render', os.path.abspath(project), '-o', os.path.abspath(out), '-f', fmt, '-s', str(rate)]
    if loop:
        cmd.append('-l')
    if float32:
        cmd.append('-a')
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(out):
        raise RuntimeError(f'lmms render failed ({r.returncode}): {r.stderr[-800:] or r.stdout[-800:]}')
    return os.path.abspath(out)


if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == 'render':
        print(render(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.splitext(sys.argv[2])[0] + '.wav',
                     loop='--loop' in sys.argv))
    elif len(sys.argv) >= 2 and sys.argv[1] == 'presets':
        for root, _, files in sorted(os.walk(PRESETS)):
            for f in sorted(files):
                if f.endswith('.xpf'):
                    print(os.path.relpath(os.path.join(root, f), PRESETS)[:-4])
    else:
        print(__doc__)
