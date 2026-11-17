# Recipe: logo, wordmark, lockups and a full app-icon set (VectorCraft)

The pipeline that produced the Colibri identity. Scripts that implement every
step: `~/craft-suite/projects/colibri-brand/source/` (engrave3.py — the
craft-level engraving engine, lockups.py, icons3.py, install_assets.py) — copy
and adapt them.

## 1. Brief → research → concept (before drawing anything)

1. Write the brief in one paragraph: product, audience, one idea the mark must
   carry (Colibri: a hummingbird — darting straight to the goal, no wasted time).
2. Research the requested style from the source, not from memory. Download the
   reference icons and look at them side by side (PIL contact sheet → Read).
   Note the formula (e.g. craft-suite icons: one engraved animal, black ink on
   cream, on one saturated rounded square, no text).
3. Decide what makes yours distinct: an unused hue in the reference family, an
   original subject and pose. Never trace or adapt someone else's artwork.
4. Designer acceptance tests you will run at the end:
   - recognisable at 29, 40, 60 px (and 16 px for the favicon variant);
   - works in one colour (black on light, light on black) and in grayscale;
   - one focal point, fills the tile, nothing important under the corner mask;
   - wordmark is outlined, kerned/tracked, legible at small sizes;
   - colour contrast: text ≥ 4.5:1 against its ground.

## 2. Draw the mark with code, render with VectorCraft

- Model parts as closed polygons in a 1024 frame (Catmull-Rom splines for
  organic shapes, tapered "blades" for feathers/leaves).
- Engraving look (what makes it match the craft-suite animals — reached after
  ten review rounds against the reference icons at 256/96/60/40 px):
  - per part a distance field → dome height → lit normals → darkness (plus a
    hand-placed tone map: pale breast, dark back/vent, cast shadows);
  - **broken cross-contour hatching**: isolines that follow the form, broken
    into tapered dashes — long and heavy in shadow until they merge, short and
    fine toward the light, absent in the highlight; rows staggered and given a
    low-frequency wobble so they read hand-cut;
  - **texture clumps**: extra darkness just behind each feather/fur edge in
    staggered irregular cells, so surfaces read as layered feathers (or fur);
  - **feathers drawn individually**: shaft + barbs at ~20–25° to the shaft
    (not 60° — that reads as herringbone), darker trailing vane, cast shadow
    from the feather above, frayed tips, root darkening, pale tips on the tail;
  - special surfaces: iridescent patches as solid ink with irregular scratched
    glints densest toward the light; crowns as tiny scale feathers;
  - **bold stroke scale**: line spacing/width tuned so the texture stays
    visible at 256 px (≈5 px spacing at 1024 for a cropped icon);
  - heavy, light-aware outlines; skip outline stretches hidden inside another
    part (no seams at the neck);
  - a **close crop** like the references: head and body fill the tile, wings
    and tail run off the edges, the beak drives to the corner.
  Draw strictly back-to-front, each part as paper fill + its own ink.
- Flat/geometric marks: build from primitives and booleans (`pathfinder`
  unite / minusFront / intersect) instead.
- Normalise winding of every subpath (nonzero fill). Preview fast with
  `rsvg-convert`, then build the real document:
  `file.new` → `draw_path` per layer (bg, paper, ink, highlights) →
  `save_file x.vectorcraft` → `export` svg / pdf / png (`scale` for @2x/@3x).
- Iterate on what you SEE (Read the PNG). Typical fixes: proportions, z-order,
  rings instead of form-following hatching, too dark/too light, patterns that
  read as a "sticker".

## 3. Wordmark and lockups

- Licensed font only (e.g. Manrope, SIL OFL — official static files; CDN
  subsets often carry broken name tables). Install with
  `text.findFontFiles {folder, fonts:[{family, style}]}` → sleep → call again →
  `text.addFontFiles {files}`.
- `text.create {x, y, text, font, style, size, color}` → `text.setStyle
  {id, tracking: -20…-30}` → `select.set` → `type.createOutlines`.
- Icon tile in a lockup: draw the tile art, draw a superellipse path on top,
  `select.set` all ids + mask, `object.clippingMask.make`.
- Deliver: horizontal + stacked lockups on light and dark, wordmark (ink and
  paper), one-colour marks, a brand field/banner.

## 4. Production icon set

| Asset | Spec |
|---|---|
| iOS / store | 1024² opaque PNG, full bleed (system masks corners) |
| Android adaptive | background 1024² colour; foreground 1024² with art inside the central 66% |
| Android monochrome | white silhouette, real alpha (subtract knock-outs with `pathfinder minusFront`) |
| Notification (Android) | white silhouette, 96² (24 dp × 4) |
| Splash | art on transparent; set splash background colour natively |
| Favicon / tiny | bold silhouette on the brand colour (hatching turns to mush < 48 px) |

Install script pattern: write the Expo sources (`assets/images/…`) AND the
committed native projects (iOS `AppIcon.appiconset`, `SplashScreenLogo`,
`SplashScreenBackground.colorset`; Android `mipmap-*/ic_launcher*.webp` at
108 dp per density, legacy 48 dp square + round, `drawable-*/splashscreen_logo`
and `notification_icon`, `values*/colors.xml`), so a build needs no prebuild.

## 5. Optional 3D hero (Blender MCP)

Extrude a superellipse curve (bevel), map the icon PNG onto the front face via
Object coordinates and a normal-Z mask, clear coat, three-point light, render
transparent with Cycles — a floating 3D app tile for onboarding/marketing.
