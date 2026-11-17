# CADCraft: production drawings, CNC files and flat-pack instructions

Tested on the PST-60 pedestal table (`~/craft-suite/projects/pedestal-table/v2`):
10 A3 ISO drawings, CNC/laser/die-cut DXFs with a sheet nest, 7 wordless A4
instruction pages, all from one parametric Python model. Copy that project's
`src/` as a starting point (`cad.py` = sheet/title-block helpers, `iso.py` =
hidden-line pictorials, `verify.py` = independent checks).

## Structure that works

- One `model.py` holds every dimension (dict `P`) and the Z stack; assert the
  fits there (nut inside counterbore, thread engagement >= 1 d, clearances).
  Drawings, CNC files, instructions and documents all import it.
- Generators emit `craft_mcp.py run cadcraft` call lists (JSON), one CADCraft
  session per output file.
- Verify with `ezdxf` (in a venv) and the PDF content stream, never by eye only.

## True-scale PDF sheets (ISO 5457 frame, ISO 7200 title block)

- Draw geometry at true size (1 unit = 1 mm). Draw the paper frame k times
  larger (k = scale denominator) and put views at paper coordinates x k.
- Export: `exportpdf {path, paper:"A3", landscape:true, scale:"1:5", fit:false,
  window:[[0,0],[420*k,297*k]], lineweights:true}`. `fit` defaults to fitting
  the window into the printable area (about 4 % small): always pass
  `fit:false`. Paper names are plain (`"A3"`, `"A4"`).
- The PDF clips to a 6.35 mm margin: keep everything inside it.
- Check scale: decompress with `qpdf --qdf` and look for the frame corners at
  exactly (20, 10) and (410, 287) mm (x 72/25.4 pt).
- Line types: `linetype {load:"*"}` first, then
  `layer.new {name, linetype:"HIDDEN2", lineweight:0.25}`; `ltscale` = k.
- Dimensions: one `dimstyle` with `DIMSCALE = k` and ISO values (DIMTXT 3,
  DIMASZ 2.5, DIMTAD 1, DIMTIH/DIMTOH 0). For detail views drawn at another
  magnification pass `text` with the real value. Ø in text works as Unicode.
- Sections: build each part's profile with shapely (box minus holes/grooves),
  draw it as a closed `pline` with `save_id`, then `hatch {handles:["$ID"]}`.
  `craft_mcp.py` maps CADCraft's `{"handle": ...}` result to the saved id.
  Alternate the hatch `angle` (0 / 90) between neighbouring parts; thin parts
  (felt, gaskets) get `pattern:"SOLID"`; bolts, nuts, washers stay unhatched.
- First-angle projection: plan view goes BELOW the front view / section.
- Balloons: circle 8 mm + leader + `donut` dot; keep them in a column at the
  part's height so leaders do not cross.

## CNC DXFs

- Layer = operation (`CUT_OUTSIDE_THROUGH`, `CUT_INSIDE_THROUGH`,
  `POCKET_4MM`, `POCKET_12MM`, ...); labels and stock on non-machining layers.
- Net geometry, closed polylines/circles with true arcs, `$INSUNITS = 4`.
- Second operations (flipped parts) get their own DXF centred on a locating
  pin; parts too small to hold (strips) go to the saw, DXF only for reference.
- Nest with a fixed gap (>= tool + margin) and verify min gap / edge distance.

## Wordless instruction pages (flat-pack style)

- `iso.py`: vertical-axis prisms (rounded square, cylinders, slat cages) with
  a camera (azimuth, elevation). For a camera above, an object whose Z range
  lies wholly above another hides it where their outlines overlap; subtract
  those silhouettes with shapely. Per-object hidden edges come from the face
  normals. Thick outlines on a 0.6 mm layer, details 0.35 mm.
- Pictograms from primitives: `pline` with `width` + `donut` caps for round
  strokes (person figure, check/cross badges), `arrow_pline` (width tapering
  to 0) for arrows, projected circle arcs for rotation arrows.
- Only numbers on the pages (step no., 1x, 6x, 14); safety as do/don't panels.

## Arabic (right-to-left) editions

Tested on the PST-60 Egyptian Arabic shop pack (`v2/src/i18n_ar.py`, `build_ar.py`, `docs_ar.py`).

- **Translation hook:** route every printed string through one `tr()` and every note block through `block(key)`. Keep exact-match dictionaries whose numbers are computed from the model. Make the build stop on any untranslated English.
- **CADCraft shaping:** it shapes and joins Arabic (Arial works), but its line layout reverses the space-separated pieces of an Arabic line. Mark direction marks and NBSP do not help.
  - Write measurements inside Arabic text without spaces: "10x12", "Ø221.6/Ø242.7", "(2:1)".
  - Write number ranges as words ("من 8 لـ 10"), because "8-10" shows as "10-8".
  - Prefix the line with RLM and right-align notes ('BR') at the frame edge.
- **Mirror tables and title blocks:** reverse the column order and the grid lines, and right-align the cells.
- **CADCraft PDFs** draw Arabic as glyph outlines, with no text layer. Check the Arabic in the DXF instead.
- **WordCraft** follows Unicode bidi.
  - Wrap measurements in LRM (U+200E); isolates (U+2066/2069) render as boxes.
  - HTML → `convert` → `run`: `select.all`, `para.rtl`, `layout.sectionRtl`, `layout.size {"name":"A4"}`, `layout.orientation`.
  - For each table: `edit.findNext` a unique first header cell, then `table.rtl`, then `table.autofit {"mode":"contents"}`.
  - Use `<table border="1">` for grid lines.
- **CSV for Excel:** write UTF-8 with BOM (`utf-8-sig`) so Arabic opens correctly.
- **Never rename CNC layers:** CAM software maps operations by layer name, so only the labels and descriptions get translated.
