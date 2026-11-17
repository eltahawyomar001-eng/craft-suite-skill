#!/usr/bin/env python3
"""OpenToonz from code: build real .tnz scenes and render them headless.

OpenToonz (the open-source Toonz used by Studio Ghibli) is the craft suite's
2D animation app. This module writes genuine OpenToonz 1.8 scenes — levels,
an xsheet with exposure timing, a pegbar hierarchy with keyframed pivots
(cut-out rigs), FX nodes — and renders them with OpenToonz's own renderer
(`tcomposer`), so every frame is composited by OpenToonz, not by us.

    import sys; sys.path.insert(0, os.path.expanduser('~/.claude/skills/craft-suite/scripts'))
    from toonz import Project, Scene

    prj = Project('~/work/anim')                  # created if missing
    sc = Scene(prj, 'hop', 1080, 1080, fps=24)    # camera in pixels
    body = sc.level('body', ['body_a.png', 'body_b.png'])     # raster frames
    rig = sc.pegbar('bird', pivot=(540, 600))     # pivot in camera px
    col = sc.column(body, at=(300, 300), pivot=(240, 260), parent=rig)
    col.expose([1, 1, 2, 2] * 6)                  # drawing per frame ("on twos")
    rig.key(0, x=0, y=0).key(12, x=200, y=-80, rot=-15, interp='E')
    col.fx('spin_blur', center=(120, 80), blur=40)   # center in level px
    sc.save()
    frames = sc.render('/tmp/out')                # PNGs, rendered by OpenToonz
    sc.encode('/tmp/out', '/tmp/hop.mp4')

Conventions (everything in pixels, y down, like an image):
- camera px: origin top-left of the camera frame;
- `at`: where a level's top-left sits in camera px at rest;
- `pivot`: rotation/scale centre — camera px for pegbars, level px (from the
  level's top-left) for columns; FX positions are level px too (an FX runs in
  its column's own space, so it follows the column wherever it moves);
- rot: degrees clockwise (converted to OpenToonz's counter-clockwise);
- frames are 0-based here; OpenToonz/tcomposer number them from 1.

Env: OPENTOONZ_HOME (default ~/craft-suite/apps/opentoonz) holds
OpenToonz.app and its `portablestuff` folder. OPENTOONZ_BIN overrides the
folder that holds tcomposer; on Windows it defaults to the installer's
%ProgramFiles%\\OpenToonz.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Iterable, Sequence

HOME = os.path.expanduser(os.environ.get('OPENTOONZ_HOME', '~/craft-suite/apps/opentoonz'))
if sys.platform == 'win32':
    BIN = os.environ.get('OPENTOONZ_BIN') or os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'OpenToonz')
    TCOMPOSER = 'tcomposer.exe'
else:
    BIN = os.environ.get('OPENTOONZ_BIN') or os.path.join(HOME, 'OpenToonz.app', 'Contents', 'MacOS')
    TCOMPOSER = 'tcomposer'
STAGE_INCH = 53.33333  # OpenToonz stage units per inch (Stage::inch)
DPI = 120.0            # camera and level dpi: 1 level px == 1 camera px


def _q(s: str) -> str:
    return '"' + s.replace('\\', '/').replace('"', '') + '"'


# ---------------------------------------------------------------- project

class Project:
    """An OpenToonz project folder (`<name>_otprj.xml` + scenes/ drawings/ …)."""

    def __init__(self, folder: str):
        self.folder = os.path.abspath(os.path.expanduser(folder))
        self.name = os.path.basename(self.folder.rstrip('/'))
        for sub in ('scenes', 'drawings', 'extras', 'inputs', 'outputs'):
            os.makedirs(os.path.join(self.folder, sub), exist_ok=True)
        prj = os.path.join(self.folder, f'{self.name}_otprj.xml')
        if not os.path.exists(prj):
            with open(prj, 'w') as f:
                f.write('<project>\n  <version>70 1</version>\n  <folders>\n'
                        + ''.join(f'    <folder name="+{s}" path="{s}"/>\n' for s in ('drawings', 'extras', 'inputs', 'outputs', 'scenes'))
                        + '  </folders>\n</project>\n')
        # scenes.xml tells OpenToonz which project a scene folder belongs to
        sx = os.path.join(self.folder, 'scenes', 'scenes.xml')
        if not os.path.exists(sx):
            with open(sx, 'w') as f:
                f.write('<parentProject type="projectFolder">".."</parentProject>\n')

    def path(self, *parts: str) -> str:
        return os.path.join(self.folder, *parts)


# ---------------------------------------------------------------- channels

INTERP = {'L': 'L', 'C': 'C', 'E': 'E', 'linear': 'L', 'constant': 'C', 'ease': 'E', 'hold': 'C'}


@dataclass
class Channel:
    default: float
    keys: dict = field(default_factory=dict)  # frame -> (value, interp, ease%)

    def set(self, frame: int, value: float, interp: str = 'L', ease: float = 33.0):
        self.keys[int(frame)] = (float(value), INTERP[interp], float(ease))

    def xml(self, tag: str) -> str:
        """`interp` on a key says how the motion ARRIVES at it (animator's
        view). OpenToonz types a key by the segment that LEAVES it, so each
        key is written with the next key's interpolation; an ease writes the
        ease-out on the leaving key and the ease-in (`prev`) on the arriving
        one, as a percentage of the segment (EaseInOutPercentage)."""
        out = [f'<{tag}><default>{self.default:.6g}</default>']
        if self.keys:
            fr = sorted(self.keys)
            out.append('<keyframes>')
            for i, f in enumerate(fr):
                v, _, _ = self.keys[f]
                nxt = self.keys[fr[i + 1]] if i + 1 < len(fr) else None
                seg = nxt[1] if nxt else 'C'
                prev_seg = self.keys[f][1] if i > 0 else None
                prev = f'<prev>{v:.6g} {self.keys[f][2]:.6g}</prev>' if prev_seg == 'E' else ''
                if seg == 'E':
                    out.append(f'<Ep>{prev}{f} {v:.6g} {nxt[2]:.6g}</Ep>')
                else:
                    out.append(f'<{seg}>{prev}{f} {v:.6g}</{seg}>')
            out.append('</keyframes>')
        out.append(f'</{tag}>')
        return ''.join(out)


class StageObject:
    """A pegbar or a column's stage object: position, rotation and scale about
    a pivot, keyframed per frame, parented to another stage object."""

    def __init__(self, scene: 'Scene', sid: str, pivot_in: tuple, parent: 'StageObject | None', name: str | None):
        self.scene = scene
        self.sid = sid  # "Col3", "Peg1", "Table", "Camera1"
        self.pivot_in = pivot_in  # OpenToonz inches, y up, local
        self.parent = parent
        self.name = name
        self.ch = {k: Channel(1.0 if k in ('sx', 'sy', 'sc') else 0.0) for k in ('x', 'y', 'rot', 'sx', 'sy', 'sc', 'shx')}
        self.rest = (0.0, 0.0)  # inches added to x/y at every key (columns: their `at`)

    def key(self, frame: int, x: float | None = None, y: float | None = None, rot: float | None = None,
            sx: float | None = None, sy: float | None = None, sc: float | None = None, interp: str = 'L', ease: float = 33.0):
        """Keyframe at `frame`. x/y: px of travel from rest (y down); rot: deg
        clockwise. `interp` = how the motion arrives here: 'L' linear, 'E'
        ease in/out (`ease` = % of the segment spent easing at each end),
        'C' hold the previous value until this frame (a pop)."""
        if x is not None:
            self.ch['x'].set(frame, self.rest[0] + x / DPI, interp, ease)
        if y is not None:
            self.ch['y'].set(frame, self.rest[1] - y / DPI, interp, ease)
        if rot is not None:
            self.ch['rot'].set(frame, -rot, interp, ease)
        for k, v in (('sx', sx), ('sy', sy), ('sc', sc)):
            if v is not None:
                self.ch[k].set(frame, v, interp, ease)
        return self

    def xml(self) -> str:
        par = self.parent.sid if self.parent else ('None' if self.sid in ('Table', 'Camera1') else 'Table')
        cx, cy = self.pivot_in
        parts = [f'<pegbar id="{self.sid}"' + (' activeboth="yes"' if self.sid == 'Camera1' else '') + '>',
                 f'<parent handle="B" id="{par}" parentHandle="B"></parent>']
        if self.name:
            parts.append(f'<name>{_q(self.name)}</name>')
        parts.append('<isOpened>0</isOpened>')
        # offset == centre: the pivot is where the drawing already is
        parts.append(f'<center>{cx:.6g} {cy:.6g} {-cx:.6g} {-cy:.6g}</center>')
        parts.append('<status>0</status>')
        for k in ('x', 'y', 'rot', 'sx', 'sy', 'sc', 'shx'):
            c = self.ch[k]
            base = 1.0 if k in ('sx', 'sy', 'sc') else 0.0
            if k in ('x', 'y'):
                base = self.rest[0] if k == 'x' else self.rest[1]
                if not c.keys:
                    c.default = base
            if c.keys or abs(c.default - (1.0 if k in ('sx', 'sy', 'sc') else 0.0)) > 1e-12:
                parts.append(c.xml(k))
        parts.append('<nodePos>1.234e+09 5.678e+09</nodePos>')
        if self.sid == 'Camera1':
            parts.append(self.scene._camera_xml())
        parts.append('</pegbar>')
        return '\n'.join(parts)


# ---------------------------------------------------------------- levels, fx

class Level:
    def __init__(self, lid: int, name: str, pattern: str, size: tuple, count: int):
        self.lid, self.name, self.pattern, self.size, self.count = lid, name, pattern, size, count


FX_TYPES = {
    # name: (tag, input port, {param: kind})
    # kind: d=double, l=length(px), p=point(level px), b=bool, i=int (TIntParam), e=enum (TIntEnumParam: one value)
    'spin_blur': ('STD_inoSpinBlurFx', 'Source', {'center': 'p', 'blur': 'd', 'radius': 'l', 'type': 'e', 'alpha_rendering': 'b', 'anti_alias': 'b'}),
    'radial_blur': ('STD_inoRadialBlurFx', 'Source', {'center': 'p', 'blur': 'd', 'radius': 'l', 'twist': 'd', 'alpha_rendering': 'b'}),
    'blur': ('STD_blurFx', 'Source', {'value': 'l'}),
    'directional_blur': ('STD_directionalBlurFx', 'Source', {'angle': 'd', 'intensity': 'd', 'bidirectional': 'b', 'spread': 'd'}),
    # follows the column's real movement between frames (a camera shutter)
    'motion_blur': ('STD_iwa_MotionBlurCompFx', 'Source', {'hardness': 'd', 'shutterStart': 'd', 'shutterEnd': 'd', 'traceResolution': 'i', 'motionObjectType': 'e', 'motionObjectIndex': 'i'}),
    # the column feeds the glow's Light port: it glows over itself
    'glow': ('STD_glowFx', 'Light', {'value': 'l', 'brightness': 'd', 'fade': 'd'}),
}


class Fx:
    def __init__(self, scene: 'Scene', kind: str, params: dict, keys: dict | None, col: 'Column'):
        if kind not in FX_TYPES:
            raise ValueError(f'unknown fx {kind}; known: {", ".join(FX_TYPES)}')
        self.scene, self.kind, self.params, self.keys, self.col = scene, kind, params, keys or {}, col
        self.oid = scene._new_id()
        scene._fx_count[kind] = scene._fx_count.get(kind, 0) + 1
        self.number = scene._fx_count[kind]
        self.input = None  # an Fx or the column fx

    def _level_px_to_units(self, x: float, y: float) -> tuple:
        # FX run in the column's own space: origin at the level's centre, y up,
        # in stage units (inch * 53.333)
        w, h = self.col.level.size
        return ((x - w / 2) / DPI * STAGE_INCH, (h / 2 - y) / DPI * STAGE_INCH)

    def _double(self, name: str, kind: str, value) -> str:
        frames = self.keys.get(name)
        def conv(v):
            return v / DPI * STAGE_INCH if kind == 'l' else v
        if frames:
            ks = ''.join(f'<L>{fr} {conv(v):.6g}</L>' for fr, v in sorted(frames.items()))
            return f'<{name}><default>{conv(value):.6g}</default><keyframes>{ks}</keyframes></{name}>'
        return f'<{name}><default>{conv(value):.6g}</default></{name}>'

    def xml(self) -> str:
        tag, port, spec = FX_TYPES[self.kind]
        ps = []
        for k, v in self.params.items():
            kind = spec.get(k)
            if kind is None:
                raise ValueError(f'{self.kind}: unknown param {k}; known: {", ".join(spec)}')
            if kind == 'p':
                ux, uy = self._level_px_to_units(*v)
                ps.append(f'<{k}><x><default>{ux:.6g}</default></x><y><default>{uy:.6g}</default></y></{k}>')
            elif kind in ('d', 'l'):
                ps.append(self._double(k, kind, v))
            elif kind == 'b':
                ps.append(f'<{k}>{int(bool(v))} {int(bool(v))}</{k}>')
            elif kind == 'i':
                ps.append(f'<{k}>{int(v)} {int(v)}</{k}>')
            elif kind == 'e':
                ps.append(f'<{k}>{int(v)}</{k}>')
        src = self.input.ref() if self.input else ''
        name = f'{self.kind.replace("_", " ").title()}{self.number}'
        return (f"<{tag} id='{self.oid}'><params>{''.join(ps)}</params>"
                f'<ports><{port}>{src}</{port}></ports>'
                f'<numberId>{self.number}</numberId><name>{_q(name)}</name><fxId>""</fxId><opened>0</opened></{tag}>')

    def ref(self) -> str:
        return f"<{FX_TYPES[self.kind][0]} id='{self.oid}'/>"


class Column:
    def __init__(self, scene: 'Scene', index: int, level: Level, stage: StageObject):
        self.scene, self.index, self.level, self.stage = scene, index, level, stage
        self.cells: list = []  # per frame: drawing number (1-based) or None
        self.col_id = scene._new_id()
        self.fx_id = scene._new_id()
        self.fxs: list[Fx] = []

    def expose(self, cells: Iterable, start: int = 0):
        """Drawing number per frame (1-based; None/0 = empty) from `start`."""
        cells = list(cells)
        need = start + len(cells)
        if len(self.cells) < need:
            self.cells += [None] * (need - len(self.cells))
        for i, c in enumerate(cells):
            self.cells[start + i] = c or None
        return self

    def key(self, frame: int, **kw):
        self.stage.key(frame, **kw)
        return self

    def fx(self, kind: str, keys: dict | None = None, **params) -> Fx:
        """Chain an FX after this column (or after its last FX). `keys` animates
        doubles: {'blur': {0: 10, 12: 40}}."""
        f = Fx(self.scene, kind, params, keys, self)
        f.input = self.fxs[-1] if self.fxs else self
        self.fxs.append(f)
        return f

    def ref(self) -> str:
        return f"<Toonz_columnFx id='{self.fx_id}'/>"

    def terminal(self) -> str:
        return self.fxs[-1].ref() if self.fxs else self.ref()

    def xml(self) -> str:
        runs, r = [], 0
        cells = self.cells
        while r < len(cells):
            c = cells[r]
            if c is None:
                r += 1
                continue
            n = 1
            while r + n < len(cells) and cells[r + n] == c:
                n += 1
            runs.append(f"<cell>{r} {n} <level id='{self.level.lid}'/>{int(c):04d} 0</cell>")
            r += n
        return (f"<levelColumn id='{self.col_id}'><status>0</status><cells>{''.join(runs)}</cells>"
                f"<fx><Toonz_columnFx id='{self.fx_id}'><params></params><ports></ports><numberId>0</numberId>"
                f'<name>LevelColumn</name><fxId>""</fxId><opened>0</opened></Toonz_columnFx></fx></levelColumn>')


# ---------------------------------------------------------------- scene

class Scene:
    def __init__(self, project: Project, name: str, width: int, height: int, fps: float = 24, bg=(0, 0, 0, 0)):
        self.project, self.name = project, name
        self.width, self.height, self.fps, self.bg = int(width), int(height), fps, bg
        self._ids = 100
        self._fx_count: dict = {}
        self.levels: list[Level] = []
        self.columns: list[Column] = []
        self.pegbars: list[StageObject] = []
        self.table = StageObject(self, 'Table', (0.0, 0.0), None, None)
        self.camera = StageObject(self, 'Camera1', (0.0, 0.0), None, None)

    def _new_id(self) -> int:
        self._ids += 1
        return self._ids

    # camera px (y down, top-left origin) -> OpenToonz inches (y up, centred)
    def _cam(self, x: float, y: float) -> tuple:
        return ((x - self.width / 2) / DPI, (self.height / 2 - y) / DPI)

    def level(self, name: str, frames: Sequence[str]) -> Level:
        """A raster level from image files (any format Pillow reads). Frames are
        copied into the project as <name>.0001.png … stamped at the camera dpi,
        so one image pixel renders as one camera pixel."""
        from PIL import Image
        folder = self.project.path('drawings', self.name, name)
        if os.path.isdir(folder):
            shutil.rmtree(folder)
        os.makedirs(folder)
        size = None
        for i, src in enumerate(frames, 1):
            im = Image.open(os.path.expanduser(src))
            im = im.convert('RGBA')
            if size is None:
                size = im.size
            elif im.size != size:
                raise ValueError(f'{name}: frame {src} is {im.size}, expected {size} (one canvas per level)')
            im.save(os.path.join(folder, f'{name}.{i:04d}.png'), dpi=(DPI, DPI))
        lv = Level(len(self.levels) + 1, name, os.path.join(folder, f'{name}..png'), size, len(frames))
        self.levels.append(lv)
        return lv

    def pegbar(self, name: str, pivot=(0.0, 0.0), parent: StageObject | None = None) -> StageObject:
        """An invisible parent (a rig bone) turning about `pivot` (camera px)."""
        peg = StageObject(self, f'Peg{len(self.pegbars) + 1}', self._cam(*pivot), parent or self.table, name)
        self.pegbars.append(peg)
        return peg

    def column(self, level: Level, at=(0.0, 0.0), pivot=None, parent: StageObject | None = None) -> Column:
        """Expose `level` in a new xsheet column; its top-left at `at` (camera px)."""
        w, h = level.size
        if pivot is None:
            pivot = (w / 2, h / 2)
        piv_in = ((pivot[0] - w / 2) / DPI, (h / 2 - pivot[1]) / DPI)
        st = StageObject(self, f'Col{len(self.columns) + 1}', piv_in, parent or self.table, None)
        # rest position: the level's centre goes to `at` + size/2
        st.rest = self._cam(at[0] + w / 2, at[1] + h / 2)
        col = Column(self, len(self.columns), level, st)
        self.columns.append(col)
        return col

    @property
    def frame_count(self) -> int:
        return max((len(c.cells) for c in self.columns), default=0)

    def _camera_xml(self) -> str:
        return (f'<camera><cameraSize>{self.width / DPI:.6g} {self.height / DPI:.6g}</cameraSize>'
                f'<cameraRes>{self.width} {self.height}</cameraRes><cameraXPrevalence>1</cameraXPrevalence>'
                f'<interestRect>0 0 -1 -1</interestRect></camera>')

    def _output_xml(self, name: str) -> str:
        return (f'<output name="{name}"><range>0 -1</range><step>1</step><shrink>1</shrink>'
                f'<applyShrinkToViewer>0</applyShrinkToViewer><fps>{self.fps:g}</fps>'
                f'<path>"+outputs/.png"</path><bpp>32</bpp><multimedia>0</multimedia>'
                f'<threadsIndex>2</threadsIndex><maxTileSizeIndex>0</maxTileSizeIndex><subcameraPrev>0</subcameraPrev>'
                f'<stereoscopic>0 0.05</stereoscopic><resquality>0</resquality><fieldprevalence>0</fieldprevalence>'
                f'<gamma>1</gamma><timestretch>25 25</timestretch><formatsProperties></formatsProperties></output>')

    def xml(self) -> str:
        r, g, b, a = self.bg
        lv = ''.join(f"<level id='{l.lid}'>{l.name}<info dpiType=\"image\"/><path>{_q(l.pattern)}</path></level>" for l in self.levels)
        cast = ''.join(f"<level id='{l.lid}'/>" for l in self.levels)
        cols = ''.join(c.xml() for c in self.columns)
        stage = [self.camera, self.table] + self.pegbars + [c.stage for c in self.columns]
        internal = ''.join(f'<fxnode>{f.xml()}</fxnode>' for c in self.columns for f in c.fxs)
        terminal = ''.join(f'<fxnode>{c.terminal()}</fxnode>' for c in self.columns)
        xsh, out = self._new_id(), self._new_id()
        return '\n'.join([
            f'<tnz framecount="{self.frame_count}" version="71.1">',
            '<generator>"OpenToonz 1.8"</generator>',
            '<properties>',
            f'<cameras>{self._camera_xml()}</cameras>',
            f'<outputs>{self._output_xml("main")}{self._output_xml("preview")}</outputs>',
            f'<bgColor>{r} {g} {b} {a}</bgColor>',
            '<markers>6 0</markers><subsampling>1 1</subsampling><fieldguide>16 1.77778</fieldguide>',
            '</properties>',
            f'<levelSet><levels>{lv}</levels><folder name="Cast" type="default"><levels>{cast}</levels></folder><folder name="Audio"></folder></levelSet>',
            '<xsheet>',
            f'<columns>{cols}</columns>',
            '<pegbars>' + '\n'.join(s.xml() for s in stage) + '<grid_dimension>1</grid_dimension></pegbars>',
            '<fxnodes>'
            + (f'<internal>{internal}</internal>' if internal else '')
            + f'<terminal>{terminal}</terminal>'
            + f"<xsheet><Toonz_xsheetFx id='{xsh}'><params></params><ports></ports><numberId>0</numberId><name>Xsheet</name><fxId>\"\"</fxId><opened>0</opened></Toonz_xsheetFx></xsheet>"
            + f"<output><Toonz_outputFx id='{out}'><params></params><ports><source><Toonz_xsheetFx id='{xsh}'/></source></ports><numberId>0</numberId><name>Output</name><fxId>\"\"</fxId><opened>0</opened></Toonz_outputFx></output>"
            + '<grid_dimension>1</grid_dimension></fxnodes>',
            '</xsheet>',
            '</tnz>',
        ])

    def save(self) -> str:
        path = self.project.path('scenes', f'{self.name}.tnz')
        with open(path, 'w') as f:
            f.write(self.xml())
        return path

    # ------------------------------------------------------------ render

    def render(self, out_dir: str, start: int = 0, end: int | None = None, threads: int = 4, quiet: bool = True) -> list:
        """Render with OpenToonz's tcomposer into out_dir/<scene>.0001.png …
        (frames 0-based here). Returns the frame paths in order."""
        path = self.save()
        return render(path, out_dir, self.name, start + 1, (end if end is not None else self.frame_count - 1) + 1, threads, quiet)

    def encode(self, frames_dir: str, out: str, bg: str | None = None, crf: int = 18) -> str:
        return encode(os.path.join(frames_dir, f'{self.name}.%04d.png'), out, self.fps, bg, crf)


def render(tnz: str, out_dir: str, name: str, first: int, last: int, threads: int = 4, quiet: bool = True) -> list:
    """tcomposer <scene.tnz> -o <out_dir>/<name>..png -range first last (1-based)."""
    os.makedirs(out_dir, exist_ok=True)
    cmd = [os.path.join(BIN, TCOMPOSER), os.path.abspath(tnz), '-o', os.path.join(os.path.abspath(out_dir), f'{name}..png'),
           '-range', str(first), str(last), '-nthreads', str(threads)]
    # portable mode: OpenToonz finds its `portablestuff` next to the cwd
    res = subprocess.run(cmd, cwd=HOME if os.path.isdir(HOME) else BIN, capture_output=True, text=True,
                         encoding='utf-8', errors='replace')
    if res.returncode != 0 and 'computed' not in res.stdout:
        raise RuntimeError(f'tcomposer failed ({res.returncode}):\n{res.stdout[-2000:]}\n{res.stderr[-2000:]}')
    frames = [os.path.join(out_dir, f'{name}.{i:04d}.png') for i in range(first, last + 1)]
    missing = [f for f in frames if not os.path.exists(f)]
    if missing:
        raise RuntimeError(f'tcomposer did not write {len(missing)} frames, e.g. {missing[0]}\n{res.stdout[-1500:]}')
    if not quiet:
        print(res.stdout[-400:])
    return frames


def encode(pattern: str, out: str, fps: float, bg: str | None = None, crf: int = 18) -> str:
    """PNG sequence -> H.264 MP4 (bg='#RRGGBB' flattens transparency)."""
    vf = []
    if bg:
        # the colour source must run at the film's rate or it drags the output to 25 fps
        vf = ['-filter_complex', f'color=c={bg}:s=16x16:r={fps:g}[b];[b][0:v]scale2ref[b2][v];[b2][v]overlay=shortest=1,format=yuv420p,pad=ceil(iw/2)*2:ceil(ih/2)*2']
    else:
        vf = ['-vf', 'format=yuv420p,pad=ceil(iw/2)*2:ceil(ih/2)*2']
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', f'{fps:g}', '-i', pattern, *vf, '-r', f'{fps:g}',
                    '-c:v', 'libx264', '-crf', str(crf), '-movflags', '+faststart', out], check=True)
    return out


if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == 'render':
        tnz, out = sys.argv[2], sys.argv[3]
        a, b = int(sys.argv[4]), int(sys.argv[5])
        print('\n'.join(render(tnz, out, os.path.splitext(os.path.basename(tnz))[0], a, b, quiet=False)))
    else:
        print(__doc__)
