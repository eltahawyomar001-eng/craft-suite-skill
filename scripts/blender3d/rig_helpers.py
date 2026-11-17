"""Craft Suite: rigging and checking vehicles for a game-like web scene, headless in Blender.
From the Falke project (art/blender/fleet.py, web_export.py, wear.py). Import it from a Blender
script:  sys.path.insert(0, "<skill>/scripts/blender3d"); from rig_helpers import *

Convention every machine is exported with (one runtime drives them all, see ../web3d/actors.js):
forward +X, up +Z (glTF: +X forward, +Y up), origin on the ground in the middle of the wheelbase,
moving parts as their own nodes pivoted on their axle:
    wheel_fl/fr/rl/rr   spin about the axle (glTF local Z)      steer_rl/rr  parent of a steered wheel
    brush_l/brush_r     spin about glTF Y                        auger        spins about glTF Z
    seat, grip          empties: the driver's seat point, where the hands go

Modelling: profile_shell() + cut() + finish() give one moulded body (a side profile extruded across
the width, booleaned wheel arches, bevelled) instead of stacked boxes; rbox() for rounded parts.
Fused downloads: split_wheels(coll, name, diameter) cuts the wheels out (concentric loose parts only;
collect every wheel's faces before cutting, indices go stale; bake matrix_world yourself, new objects
are not evaluated outside the view layer).
Routes: fillet() rounds corners and resamples, profile() is the trapezoid speed profile the browser
uses too (Path/travelled in actors.js), inside() for footprint checks against obstacles.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"


def mat(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=0.0, alpha=None, image=None):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*color, 1)
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if image:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(image)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
        m.blend_method = "CLIP" if hasattr(m, "blend_method") else None
    if alpha is not None:
        b.inputs["Alpha"].default_value = alpha
    return m


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    e = link(bpy.data.objects.new(name, None))
    e.empty_display_size = 0.1
    e.location = loc
    if parent:
        e.parent = parent
    return e


def apply_mods(o):
    bpy.context.view_layer.objects.active = o
    for o2 in bpy.context.view_layer.objects:
        o2.select_set(o2 == o)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def smooth(o, angle=40):
    for p in o.data.polygons:
        p.use_smooth = True
    try:
        o.data.set_sharp_from_angle(angle=math.radians(angle))
    except AttributeError:
        pass


def rbox(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, seg=3, sub=0):
    """A rounded box: real bevels catch the light the way pressed sheet metal and moulded plastic do."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0)
        v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
        v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = seg
        b.limit_method = "ANGLE"
    if sub:
        s = o.modifiers.new("sub", "SUBSURF")
        s.levels = sub
    apply_mods(o)
    smooth(o)
    return o


def cyl(name, r, depth, m, loc=(0, 0, 0), rot=(0, 0, 0), verts=24, bevel=0.0, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
        b.limit_method = "ANGLE"
        apply_mods(o)
    smooth(o, 35)
    return o


def tube(name, a, b, r, m, verts=10):
    """A cylinder from point a to point b (rails, posts, columns)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    o = cyl(name, r, d.length, m, loc=(a + b) / 2, verts=verts)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o


def join(objs, name):
    objs = [o for o in objs if o and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


def set_origin(o, p):
    """Move the pivot to world point p without moving the geometry."""
    p = Vector(p)
    o.data.transform(Matrix.Translation(-(p - o.matrix_world.translation)))
    o.location = p


def bounds(objs):
    ws = [o.matrix_world @ v.co for o in objs if o.type == "MESH" for v in o.data.vertices]
    lo = Vector([min(v[i] for v in ws) for i in range(3)])
    hi = Vector([max(v[i] for v in ws) for i in range(3)])
    return lo, hi


def flatten(objs):
    """Bake the glTF node transforms into the meshes and drop the empties."""
    meshes = [o for o in objs if o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in objs:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def transform_all(meshes, M):
    for o in meshes:
        o.data.transform(M)
        o.data.update()


def decimate(o, ratio):
    if ratio >= 1:
        return
    d = o.modifiers.new("dec", "DECIMATE")
    d.ratio = max(0.01, ratio)
    apply_mods(o)


def wheel(name, r, w, tyre, rim):
    t = cyl(name, r, w, tyre, rot=(math.pi / 2, 0, 0), verts=32, bevel=0.03)
    hub = cyl(name + "_rim", r * 0.6, w + 0.012, rim, rot=(math.pi / 2, 0, 0), verts=20, bevel=0.01)
    cap = cyl(name + "_cap", r * 0.22, w + 0.03, rim, rot=(math.pi / 2, 0, 0), verts=12)
    return join([t, hub, cap], name)


def side_brush(name, bristle, hub_m):
    """A disc brush: hub plus a shallow cone of bristles with a ragged rim."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = 180
    inner = [bm.verts.new((math.cos(i / n * 2 * math.pi) * 0.08, math.sin(i / n * 2 * math.pi) * 0.08, 0.05)) for i in range(n)]
    outer = []
    for i in range(n):
        a = i / n * 2 * math.pi + 0.05
        r = 0.32 + 0.022 * math.sin(i * 2.7) * math.sin(i * 1.3) + (0.012 if i % 3 == 0 else 0.0)
        outer.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0.004)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((inner[i], outer[i], outer[j], inner[j]))
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    disc = link(bpy.data.objects.new(name + "_disc", me))
    disc.data.materials.append(bristle)
    so = disc.modifiers.new("thick", "SOLIDIFY")
    so.thickness = 0.012
    apply_mods(disc)
    smooth(disc, 60)
    hub = cyl(name + "_hub", 0.10, 0.07, hub_m, loc=(0, 0, 0.075), verts=24, bevel=0.012)
    return join([disc, hub], name)


def profile_shell(name, pts, y0, y1, m, bevel=0.035, seg=4):
    """Extrude a side profile (x, z) across the width: one moulded shell, not a stack of boxes."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(m)
    return o


def cut(o, cutter):
    bo = o.modifiers.new("cut", "BOOLEAN")
    bo.operation = "DIFFERENCE"
    bo.object = cutter
    bo.solver = "EXACT"
    apply_mods(o)
    bpy.data.objects.remove(cutter, do_unlink=True)


def finish(o, bevel=0.035, seg=4):
    b = o.modifiers.new("bevel", "BEVEL")
    b.width = bevel
    b.segments = seg
    b.limit_method = "ANGLE"
    b.angle_limit = math.radians(30)
    b.harden_normals = False
    apply_mods(o)
    smooth(o, 35)


def split_wheels(coll, name, diameter):
    """Cut the four wheels out of a fused vehicle model so the browser can roll them: every loose part
    that lies inside a wheel's cylinder becomes one object per wheel, pivot on the axle."""
    import bmesh
    meshes = [o for o in coll.all_objects if o.type == "MESH"]
    r = diameter / 2
    parts = []                                  # (object, face indices, bbox lo, hi)
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        W = o.matrix_world
        seen = set()
        for f in bm.faces:
            if f.index in seen:
                continue
            stack, comp = [f], []
            seen.add(f.index)
            while stack:
                a = stack.pop()
                comp.append(a.index)
                for e in a.edges:
                    for b in e.link_faces:
                        if b.index not in seen:
                            seen.add(b.index)
                            stack.append(b)
            ps = [W @ v.co for i in comp for v in bm.faces[i].verts]
            lo = Vector([min(p[k] for p in ps) for k in range(3)])
            hi = Vector([max(p[k] for p in ps) for k in range(3)])
            parts.append((o, comp, lo, hi))
        bm.free()
    # wheel discs: about the wheel's diameter across x and z, thin in y, centred near z = r
    discs = [(lo + hi) / 2 for o, c, lo, hi in parts
             if abs((hi.x - lo.x) - diameter) < 0.12 and abs((hi.z - lo.z) - diameter) < 0.12 and hi.y - lo.y < 0.35]
    centres = []
    for d in discs:
        for cl in centres:
            if abs(cl[0].x - d.x) < 0.5 and abs(cl[0].y - d.y) < 0.5:
                cl.append(d)
                break
        else:
            centres.append([d])
    wheels = []
    for cl in centres:
        c = sum(cl, Vector()) / len(cl)
        wheels.append(c)
    print(name, "wheels found", [tuple(round(v, 2) for v in w) for w in wheels])
    if len(wheels) != 4:
        return []
    xs = sorted({round(w.x, 1) for w in wheels})
    # pick every wheel's faces first (indices go stale once a mesh is cut), then cut once per object
    plan = []                                   # (tag, centre, {object: [faces]})
    for w in wheels:
        tag = ("f" if w.x < (xs[0] + xs[-1]) / 2 else "r") + ("l" if w.y > 0 else "r")    # the pickup faces -x
        by_obj = {}
        # tyre, rim and hub only: parts centred on the axle (arch liners and flaps sit above it)
        for o, c, lo, hi in parts:
            if ((Vector(((lo.x + hi.x) / 2, (lo.z + hi.z) / 2)) - Vector((w.x, w.z))).length < 0.08
                    and max(hi.x - lo.x, hi.z - lo.z) < diameter + 0.06 and abs((lo.y + hi.y) / 2 - w.y) < 0.3):
                by_obj.setdefault(o, []).extend(c)
        plan.append((tag, w, by_obj))
    out = []
    for tag, w, by_obj in plan:
        pieces = []
        for o, faces in by_obj.items():
            keep = set(faces)
            me = o.data.copy()
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
            bm.to_mesh(me)
            bm.free()
            # world space baked in now (a new object's matrix_world is not evaluated outside the view layer)
            me.transform(o.matrix_world)
            x = bpy.data.objects.new(f"pw_{o.name}", me)
            coll.objects.link(x)
            pieces.append(x)
        if not pieces:
            continue
        wo = pieces[0]
        if len(pieces) > 1:
            bm = bmesh.new()
            for x in pieces:
                bm.from_mesh(x.data)
            bm.to_mesh(wo.data)
            bm.free()
            for x in pieces[1:]:
                bpy.data.objects.remove(x, do_unlink=True)
        wo.name = f"pwheel_{tag}"
        wo.data.transform(Matrix.Translation(-w))
        wo.location = w
        out.append(wo)
    # now take all the wheel faces out of the body
    cut = {}
    for _, _, by_obj in plan:
        for o, faces in by_obj.items():
            cut.setdefault(o, set()).update(faces)
    for o, faces in cut.items():
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in faces], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    print(name, "wheels split", [o.name for o in out])
    return out


def fillet(pts, r, step=0.2):
    """Round every corner with an arc of radius r and resample: vehicles cannot turn on a point."""
    P = [np.array(p, float) for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u, w = (a - b), (c - b)
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        u, w = u / lu, w / lw
        ang = math.acos(max(-1, min(1, float(u @ w))))
        if r <= 0 or ang > math.pi - 1e-3:
            out.append(b)
            continue
        d = min(r / math.tan(ang / 2), lu / 2, lw / 2)
        rr = d * math.tan(ang / 2)
        p0, p1 = b + u * d, b + w * d
        bis = (u + w) / np.linalg.norm(u + w)
        ctr = b + bis * math.hypot(d, rr)
        a0 = math.atan2(*(p0 - ctr)[::-1])
        a1 = math.atan2(*(p1 - ctr)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        n = max(2, int(abs(da) * rr / step))
        for k in range(n + 1):
            t = a0 + da * k / n
            out.append(ctr + rr * np.array([math.cos(t), math.sin(t)]))
    out.append(P[-1])
    # resample evenly
    seg = [np.linalg.norm(q - p) for p, q in zip(out[:-1], out[1:])]
    total = sum(seg)
    res, acc, j = [], 0.0, 0
    n = max(2, int(total / step))
    for k in range(n + 1):
        s_ = total * k / n
        while j < len(seg) - 1 and acc + seg[j] < s_:
            acc += seg[j]
            j += 1
        t = 0 if seg[j] == 0 else (s_ - acc) / seg[j]
        res.append(out[j] + (out[j + 1] - out[j]) * min(1, max(0, t)))
    return np.array(res)


def profile(c, T):
    """Trapezoid speed profile: wait t0, speed up over ta, cruise, slow down over ta, stop by T.
    Returns (L, s_of_tau, tau_of_s) for this crew."""
    v, t0, ta = c["v"], c["t0"], c["ta"]
    L = v * (T - t0 - ta) * 0.98

    def s_of(tau):
        t = tau - t0
        if t <= 0:
            return 0.0
        tc = L / v - ta                      # cruise time
        if t < ta:
            return v * t * t / (2 * ta)
        if t < ta + tc:
            return v * ta / 2 + v * (t - ta)
        t2 = min(t - ta - tc, ta)
        return v * ta / 2 + v * tc + v * t2 - v * t2 * t2 / (2 * ta)

    taus = np.linspace(0, T, 2000)
    ss = np.array([s_of(t) for t in taus])
    tau_of = lambda s: float(np.interp(s, ss, taus))
    return L, s_of, tau_of


def inside(poly, x, z):
    n, ins = len(poly), False
    for i in range(n):
        (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % n]
        if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
            ins = not ins
    return ins
