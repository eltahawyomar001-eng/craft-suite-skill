# OpenToonz (2D animation) — interface notes

OpenToonz 1.8.0 (BSD-3; the open-source Toonz used by Studio Ghibli).
Source clone: `~/craft-suite/repos/opentoonz` (upstream `opentoonz/opentoonz`).
App: `~/craft-suite/apps/opentoonz/OpenToonz.app` + `portablestuff/` (portable
mode, no /Applications, no sudo). Install/update: `~/craft-suite/install-opentoonz.sh [vX.Y.Z]`.
The macOS build is x86_64 (runs under Rosetta) and not code-signed upstream;
the installer checks the pkg's SHA-256 against GitHub's release digest.

## Headless tools (in `OpenToonz.app/Contents/MacOS/`, run with cwd = the app folder)

| Tool | Does |
|---|---|
| `tcomposer scene.tnz -o out/name..png -range A B [-step n] [-shrink n] [-nthreads n]` | renders a scene with every FX (the real renderer). Frames are 1-based. `name..png` = sequence `name.0001.png…`; `.mp4/.gif/.webm/.tif/.exr` also work via the output path |
| `tconverter` | converts levels/images (tlv, pli, raster sequences) |
| `tcleanup` | scan cleanup of paper drawings |
| `OpenToonz <file.toonzscript>` | runs a QtScript file inside OpenToonz (the script must sit in a project folder). Classes: `Scene` (load/save/setCell/insertColumn/newLevel/loadLevel), `Level`, `Image`, `ImageBuilder`, `OutlineVectorizer`, `CenterlineVectorizer`, `Rasterizer`, `ToonzRasterConverter`, `FilePath`. `Renderer` hangs headless — render with tcomposer instead |

Wrapper: `opentoonz-cli render <scene.tnz> <out_dir> [first last] | script <f> | gui [scene] | tool <name> … | version`.
Scene builder for code: `scripts/toonz.py` (next to SKILL.md) — use it rather than hand-writing XML.

## Scene facts (verified by reading the 1.8 serializers and rendering)

- A scene must live in a **project**: a folder with `<name>_otprj.xml` and
  `scenes/scenes.xml` = `<parentProject type="projectFolder">".."</parentProject>`
  (the path must be quoted). `toonz.Project(folder)` creates both.
- Units: stage positions and pivots in **inches**, y **up**, origin = camera
  centre; rotation in degrees **counter-clockwise**. Stage::inch = 53.333 stage
  units; FX lengths/points are stored in stage units (px@120dpi ÷ 2.25).
- Camera: `cameraSize` (inches) and `cameraRes` (px) → camera dpi. toonz.py
  uses 120 dpi and stamps every level frame at 120 dpi → 1 image px = 1 camera px.
  (Raster levels use the image's own dpi: VectorCraft PNGs carry 43.2 dpi.)
- Stage object placement = `T(offset + pos) · R(rot) · shear · S(sx·sc, sy·sc) · T(−center)`;
  `<center>cx cy −ox −oy</center>`. With offset = center the object turns about
  its pivot and `pos` is pure travel — what a cut-out rig wants.
- Parenting: `<parent id="Peg1" handle="B" parentHandle="B">`; columns are
  stage objects `Col<n>`, pegbars `Peg<n>`, plus `Table` and `Camera1`.
- Keyframes per channel (`x y z so rot sx sy sc shx shy`):
  `<x><default>v</default><keyframes><L>frame value</L><C>…</C><E>frame value ease</E><S>frame value sx sy</S></keyframes></x>`
  — the type is the interpolation of the segment that *starts* at that key.
  Frames 0-based in the file.
- Xsheet cells: `<cell>row count <level id='1'/>0003 inc</cell>` (inc 0 = hold,
  1 = count up). Levels, columns and FX share one `id` namespace.
- FX graph: column fx inside each `<levelColumn>`; extra FX in
  `<fxnodes><internal><fxnode>…full fx…</fxnode>`; `<terminal>` lists what feeds
  the xsheet node. An FX runs in its **first input column's own space** (the
  column placement is applied after it), so FX centres are level coordinates
  and follow the column.
- FX ids are `STD_<identifier>` (from `FX_PLUGIN_IDENTIFIER` in `toonz/sources/stdfx`);
  unspecified params keep their defaults. Verified in toonz.py:
  - `STD_inoSpinBlurFx` (Source): `center` point, `blur` deg (0–180), `radius`, `type` 0 accelerating / 1 uniform — rotational blur about a joint (wings, swinging limbs, wheels);
  - `STD_inoRadialBlurFx` (Source): `center`, `blur`, `radius`, `twist` — zoom/explosion blur;
  - `STD_blurFx` (Source): `value` — gaussian;
  - `STD_directionalBlurFx` (Source): `angle`, `intensity`, `bidirectional`, `spread`;
  - `STD_iwa_MotionBlurCompFx` (Source, Back): `shutterStart`/`shutterEnd` (fraction of a frame), `traceResolution`, `hardness`, `motionObjectType` 0 own/1 column/2 pegbar/3 table/4 camera — real camera-shutter blur that follows the column's actual movement between frames;
  - `STD_glowFx` (Light, Source): `value`, `brightness`, `fade`.
  Find more: `grep -n "FX_PLUGIN_IDENTIFIER\|bindParam\|addInputPort" ~/craft-suite/repos/opentoonz/toonz/sources/stdfx/<fx>.cpp`;
  the FX browser list is `portablestuff/profiles/layouts/fxs/fxs.lst`.
- Plastic (mesh deformation, `plasticSD`), motion paths (`splinep`, status PATH/PATH_AIM),
  IK and particles exist in the format but are not wrapped by toonz.py yet —
  read `tstageobject.cpp` / `plasticdeformerstorage` before writing them.
