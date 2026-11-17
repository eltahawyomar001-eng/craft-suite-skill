# 3D characters and vehicles for a live web scene (Blender headless + three.js)

Tested on the Falke digital twin (Nov 2026): workers that walk, drive and push machines on a
three.js campus, at real speed, on routes that never cross a building. Everything runs headless:
Blender 5.x `-b --factory-startup`, Playwright for checks. Scripts:

- `scripts/blender3d/rocketbox_crew.py`: Rocketbox avatars + mocap clips to glTF (avatars without
  animation, one shared clip library per skeleton, `clips.json` with stride speeds and seat metrics),
  plus derived clips by two-bone IK (driving, pushing).
- `scripts/blender3d/rig_helpers.py`: modelling helpers (moulded shells, rounded boxes, tubes),
  re-pivoting downloads, wheel splitting for fused models, route fillet + speed profile + footprint test.
- `scripts/web3d/actors.js`: the three.js runtime (Path, travelled, Person, Machine).

## 1. What studios do, and what to copy

| Practice (source) | What it means here |
|---|---|
| Mocap + retargeting onto shared skeletons (Naughty Dog, Rockstar, CD Projekt RED talks) | Real motion capture, not hand-keyed blocks. One clip library per skeleton, played on every avatar. |
| Speed-matched locomotion, motion matching (TLOU2) | Play the walk at `speed / clipSpeed` so the feet never slide; idle when the speed drops. |
| Layered / masked animation, IK for contact | Hands on wheels and handlebars come from IK over a body clip, baked into a clip. |
| Vehicle rigs: wheels by distance, steering by curvature, suspension (Uncharted 4 vehicle talk) | `rotation -= ds / r`, `steer = atan(wheelbase * curvature)`, a little pitch on braking and roll in bends. |
| Scripted paths through drivable space | Routes along real aisles, rows and paths, validated against every footprint. |
| Real-time pacing, not scroll-scrubbing | Each scene plays at real speed (sweeper ~8 km/h, mower ~7 km/h, people 1-1.2 m/s); scrolling past finishes it quickly. Scroll-scrubbed actors race. |

Licences: Microsoft Rocketbox (MIT, github.com/microsoft/Microsoft-Rocketbox): 115 rigged avatars
(workers in hi-vis, gardeners, business) and mocap clips, the best free commercial-safe source.
Sketchfab CC-BY/CC0 for machines (search the API without login: `api.sketchfab.com/v3/search?type=models&downloadable=true&license=by`;
downloading needs the person's own login in their browser). Not usable: Mixamo (Adobe login and
terms), AMASS-derived data and LAFAN1 (non-commercial). CMU mocap is free but needs retargeting;
Quaternius UAL is CC0 but a different rig. Ship the MIT notice next to the models; credit CC-BY.

## 2. Characters (rocketbox_crew.py)

1. Import the avatar FBX (`automatic_bone_orientation=False`), wire `<mat>_color.tga` / `_normal.tga`.
2. For each clip FBX: import, then **retarget in world space**: Copy Rotation from the clip armature
   onto every avatar bone (Copy Location on the pelvis), `nla.bake(visual_keying=True,
   clear_constraints=True)`, push the action to an NLA track named after the clip. Assigning the
   clip's action directly gives T-pose arms: the clip was authored against its own bind pose.
3. Export the avatar without animation, and the clip library once (skeleton only, all NLA tracks).
   In three: `SkeletonUtils.clone(avatar)` per worker, `mixer.clipAction(libClip)`. Names match.
4. Stride speed: the `*_xy` clips carry root motion in a `MotionExtractionHelper`; measure it.
5. Derived clips by IK (driving, pushing): the biped's bone tails point sideways, so Blender's IK
   constraint chains are wrong. Solve **analytic two-bone IK** per frame in Python (shoulder, elbow,
   wrist; pole for the elbow), set `pose_bone.matrix`, key the upper arm and forearm only. Drive:
   sit clip + wrists at seat + (0.45 fwd, 0.25 up, ±0.165 side). Push: walk clip + wrists 0.38 m
   ahead of the pelvis, following it.
6. Seat metric: at mid-clip of the sit, the lowest skinned vertex under the pelvis = seat height
   (0.457 m for the male rig). Facing is glTF +Z.

## 3. Machines (rig_helpers.py)

- Downloads arrive at any scale and axis: flatten the glTF hierarchy, turn to +X, put on the ground,
  centre the wheelbase, make each wheel its own node pivoted on its axle (bbox centre), steered
  wheels under a `steer_*` empty. A 1:10 model (the Husqvarna) is scaled by the real height.
- Decimate heavy models per object to a budget (`ratio = budget / total`, min 300 faces).
- Modelling your own (no fitting download, or the download is a wreck): one side profile
  extruded across the width (`profile_shell`), wheel arches booleaned (`cut`), bevelled (`finish`),
  two-tone body, real details (seat, column, wheel at the driver's hands, lights, steady beacon),
  logo as an alpha-clipped plane. Check renders next to a 1.8 m box from three views.
- Fused vehicle (wheels baked into the body): `split_wheels` finds the wheel discs (diameter across
  x and z, thin in y), then takes only parts **centred on the axle** (tyre, rim, hub; arch liners
  sit above it).

## 4. Routes and the effect they drive

- Polylines along aisles, lawn rows (0.95 m apart with tight U-turns for a front mower), paths;
  `fillet` rounds corners (r 2-3 m for vehicles) and resamples every 0.2 m.
- `profile`: wait t0, accelerate over ta, cruise at v, stop by the scene's end. The browser's
  `travelled()` is the same function. Truncate the route to what fits in the scene.
- Validate: drive the footprint (back, front, half width) along the route against building,
  planter, post, trunk and parked-car footprints; fail the build on a touch.
- A clean-time map (when each spot turns clean, 0..1 of the scene) computed from the tool position
  (`lead` ahead of the origin, `half` the working width) gives an exact strip behind the tool.
  Areas the close-up crew has not reached hold until the end; the rest is ticked off area by area.

## 5. Runtime (actors.js)

`Person`: one mixer, cross-fades, walk at speed-matched rate, smooth turning (≤2.5 rad/s), `seat()`
on a machine, `hold()` a tablet placed between both hands each frame (the rig is scaled 0.01, so
props parented to a bone need `1/worldScale`). `Machine`: wheels by distance, rear steering against
the bend, brushes/augers spin while working, pitch on braking, roll in bends (`rotation.order 'YXZ'`).
Pickup-style front steering: `rotation.order 'YZX'` on the wheel (steer, then roll).

## 6. Gotchas (all hit for real)

- Blender writes image rows bottom-up: when you build a data map in numpy, row 0 is the south
  edge if the page samples `v = (zMax - z) / size`. Check with a plan overlay before shipping.
- `obj.matrix_world` of an object created in this run is not evaluated (identity) until the view
  layer updates, and never if its collection is not in the scene: bake transforms yourself.
- Cutting faces out of a mesh renumbers the rest: plan every cut first, cut once per object.
- WebP for data maps: lossless + box filter for maps with hard edges (no ringing); `exact=True`
  keeps RGB under alpha; resize per channel (RGBA resize premultiplies).
- Check every scene from a camera that follows the actor: a still from far away hides a car
  driving through a hedge. Screenshot at t = 2 s, 5 s, 8 s, 14 s of each scene.
- Never let a scroll position drive an actor's position directly: that is how they race.
