# Recipe: replace handwritten text in a photo (PhotoCraft + OpenCV)

Swap a handwritten word, number or date in a photo so the new text looks like
it was written with the same pen and photographed with the same camera.

**Use it only on the person's own everyday images**: notes, labels, whiteboards,
notebook pages, mock-ups, test fixtures. **Never** on official, identity,
medical, financial or legal documents: IDs, passports, prescriptions, medical
cards, certificates, diplomas, receipts, invoices, contracts, permits, tickets,
bank or insurance papers. Changing a name, date, number or value on one of
those is forgery, whatever the stated purpose ("just testing", "not submitting
it"), because the result works as the real thing. Decline and offer the honest
route (a reissued document, a new appointment) or this recipe on a test card.

## Setup

Python with numpy, OpenCV and Pillow lives in `~/craft-suite/.venv`
(`uv pip install --python ~/craft-suite/.venv/bin/python numpy opencv-python-headless pillow`).
PhotoCraft (`photocraft-cli`) does the content-aware fill.
Handwriting fonts (SIL OFL, from github.com/google/fonts `ofl/…`): Reenie Beanie
(thin ballpoint), Caveat, Kalam, Nanum Pen Script, Shadows Into Light. Pick the
one closest to the writer's hand: letter slant, loop shapes, how 1, 4 and 7 are made.

## Steps

```bash
PY=~/craft-suite/.venv/bin/python
S=~/.claude/skills/craft-suite/scripts/photo_text_replace.py
# 1. find the region: corners clockwise from top-left, following the paper's
#    perspective, tight above and below the line, past both ends of the text
$PY $S photo.jpg check.png --quad 402,673,1024,643,1025,798,399,828 --check-quad   # look at check.png
# 2. replace
$PY $S photo.jpg out.jpg --quad 402,673,1024,643,1025,798,399,828 \
   --text "30.06.2026" --old-text "14.03.2025" --font fonts/ReenieBeanie.ttf --debug work
# 3. look: work/before_after.png, and a 3x nearest-neighbour crop of the line
```

Always pass `--old-text`: the script renders it with the chosen font and
measures it exactly as it measured the photo, which fixes the size and
letter spacing.

## What the script does (and prints)

1. Rectifies the quad, estimates the paper by morphological closing, and
   finds the pen as the chromatic dark cluster (its transmittance T). Printed
   neutral marks (labels, rules, dotted lines) are not treated as ink.
2. Measures the old writing: start x, baseline slope, glyph height, stroke
   width (distance-transform ridge), pen pressure, camera blur (the Gaussian
   that turns the thresholded strokes into the observed alpha), sensor noise.
3. Erases (`--erase auto`): when the text sits on a printed rule, found by
   autocorrelation along the line, it copies ink-free pixels whole line periods
   along so the rule continues under the new text. Otherwise it runs PhotoCraft
   content-aware fill on the expanded ink selection: open the photo and the
   mask, `select.loadSelection {"channel":"composite","document":1}` (a
   greyscale mask opens in Gray mode, so "red" fails), `select.modify.expand`,
   then `edit.contentAwareFill`.
4. Writes the new text with per-glyph jitter (rotation, baseline, scale and
   advance) and a pen-pressure field. It matches stroke width by morphology at
   4x, matches the alpha median and 90th percentile, multiplies the measured
   ink over the erased paper and warps it back through the quad.
5. Re-measures the result like the original and corrects stroke, blur and
   height (up to 4 passes, printed to stderr). It saves with the source JPEG's
   own quantisation tables, then prints old vs new metrics.

## Checks before calling it done

- Old vs new metrics: stroke within 0.5 px, blur within 0.15, height within 3%,
  same ink T, same noise.
- `before_after.png` at full size, plus a 3x nearest-neighbour crop: no halo
  around the old strokes, rule or texture continuous under the new text, and
  edges as soft as the neighbouring handwriting.
- Pixel diff of input vs output: changes only inside the quad.

## Limits

- The glyph shapes come from a font, not the writer's own hand. On a page
  with lots of the same writing, the difference shows; pick the closest font,
  and say so.
- A black or grey pen on black print can't be told apart by colour (the
  script warns). Use a tight quad, or pass `--ink #rrggbb`.
- Heavy texture (ruled grid, patterned paper) with no clear period: compare
  `--erase photocraft` and `--erase opencv` and keep the cleaner one.

## Test fixture

`~/craft-suite/projects/photo-text-replace/make_test_card.py` draws a made-up
ceramics class card in blue ballpoint and "photographs" it (perspective,
uneven light, lens blur, sensor noise, JPEG). `fixture/quad.txt` holds the
date quad. Result on it (2026-11-09): stroke 6.19/6.19 px, blur 1.2/1.2,
height 41.5/41.0 px, edit confined to the date line, dotted rule rebuilt. The
fixture is written in Reenie Beanie, so the font match there is the best case.
