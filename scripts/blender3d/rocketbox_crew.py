"""Craft Suite: Rocketbox people for a three.js scene (from the Falke project)

    blender -b --factory-startup -P rocketbox_crew.py -- --rocketbox DIR --out DIR

Edit WORKERS / MALE / FEMALE below for your cast. Layout expected under DIR:
<Avatar>/<Avatar>.fbx + <Avatar>/Textures/*.tga, and anim/<clip>.fbx.

Original notes:: Microsoft Rocketbox workers (MIT) with real motion capture.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P art/blender/crew.py

For each worker: import the rigged avatar (FBX), wire its colour and normal maps, attach the
mocap clips as named NLA tracks (same 3ds Max biped skeleton, so no retargeting), measure how far
each locomotion clip travels per second (the "xy" clips carry that in a MotionExtractionHelper),
and export one Draco + WebP glTF per worker with every clip as a named animation.
Writes public/models/crew/<name>.glb (mesh, skeleton, textures; no animation) and
public/models/crew/clips.glb: every clip once, on a bare skeleton. All Rocketbox people share the
same biped, so the browser plays any clip on any worker (shared animation, as engines do).
public/models/crew/clips.json holds the stride speeds (m/s), so walks never slide.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

_argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
_opt = dict(zip(_argv[::2], _argv[1::2]))
RB = os.path.abspath(_opt.get("--rocketbox", "art/dl/rocketbox"))      # clone of microsoft/Microsoft-Rocketbox (MIT): avatars + Animations
OUT = os.path.abspath(_opt.get("--out", "public/models/crew"))

MALE = ["m_walk_neutral_01", "m_idle_neutral_01", "m_idle_look_around_01", "m_documents_check",
        "m_sit_chair_idle_neutral_01", "m_work_mid", "m_crouch_idle"]
FEMALE = ["f_walk_neutral_01", "f_idle_neutral_01", "f_idle_look_around_01"]
WORKERS = {
    "Construction_Male_08": MALE,      # blue overalls, yellow hi-vis vest
    "Construction_Male_07": MALE,      # blue overalls, orange hi-vis vest
    "Construction_Female_01": FEMALE,  # blue overalls, yellow hi-vis vest
    "Gardener_Male_01": MALE,          # brown work overalls
}
FPS = 30


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_anim=True, automatic_bone_orientation=False)
    return [o for o in bpy.data.objects if o not in before]


def wire_textures(mesh, folder):
    """Point each material at its colour and normal map (the FBX keeps 3ds Max paths)."""
    files = {f.lower(): os.path.join(folder, f) for f in os.listdir(folder)}
    for slot in mesh.material_slots:
        m = slot.material
        if not m:
            continue
        key = m.name.split(".")[0].lower()            # e.g. m108_body
        nt = m.node_tree
        b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None:
            continue
        for n in [n for n in nt.nodes if n.type == "TEX_IMAGE"]:
            nt.nodes.remove(n)
        col = files.get(f"{key}_color.tga")
        if col:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(col)
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        nor = files.get(f"{key}_normal.tga")
        if nor:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(nor)
            t.image.colorspace_settings.name = "Non-Color"
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.8
            nt.links.new(t.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
        b.inputs["Roughness"].default_value = 0.8
        b.inputs["Specular IOR Level"].default_value = 0.3
        opa = files.get(f"{key}_opacity_color.tga") or files.get(f"{key.split('_')[0]}_opacity_color.tga")
        if "opacity" in key and col:                   # eyelashes and hair cards
            m.blend_method = "HASHED" if hasattr(m, "blend_method") else None


def clip_speed(objs):
    """Metres per second the clip travels: from the motion-extraction helper, if there is one."""
    for o in objs:
        if o.name.startswith("MotionExtractionHelper") and o.animation_data and o.animation_data.action:
            a = o.animation_data.action
            f0, f1 = a.frame_range
            bpy.context.scene.frame_set(int(f0))
            p0 = o.matrix_world.translation.copy()
            bpy.context.scene.frame_set(int(f1))
            p1 = o.matrix_world.translation.copy()
            d = (p1 - p0)
            return float(np.hypot(d.x, d.y)) / ((f1 - f0) / FPS)
    return 0.0


def shrink(limit=1024):
    for im in list(bpy.data.images):
        if im.type != "IMAGE" or not im.size[0]:
            continue
        w, h = im.size
        lim = limit if "body" in im.name else limit // 2
        if max(w, h) > lim:
            s = lim / max(w, h)
            im.scale(int(w * s), int(h * s))


def export(path, animations):
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_animations=animations,
                              export_animation_mode="NLA_TRACKS", export_skins=True, export_yup=True,
                              export_optimize_animation_size=True, export_frame_step=2,
                              export_image_format="WEBP", export_image_quality=82,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                              export_cameras=False, export_lights=False)
    print("wrote", path, f"{os.path.getsize(path) / 1e6:.2f} MB")


BONE = "Bip01 {} {}"
SEAT = {}     # measured from the sitting clip, written to clips.json


def play(arm, clip):
    """Show one baked clip on its own (NLA tracks muted)."""
    for t in arm.animation_data.nla_tracks:
        t.mute = True
    act = bpy.data.actions[clip]
    arm.animation_data.action = act
    return [int(v) for v in act.frame_range]


def evaluated_points(mesh):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


def two_bone(arm, side, T, P):
    """Analytic two-bone IK (shoulder, elbow, wrist) towards T with the elbow bent towards P, all in
    armature space. Only the upper arm and forearm turn; the hand keeps its clip rotation."""
    pb = arm.pose.bones
    ua, fa, hd = (pb[BONE.format(side, n)] for n in ("UpperArm", "Forearm", "Hand"))
    S, E, Wr = ua.head.copy(), fa.head.copy(), hd.head.copy()
    l1, l2 = (E - S).length, (Wr - E).length
    d = min((T - S).length, (l1 + l2) * 0.995)
    u = (T - S).normalized()
    v = (P - S) - u * (P - S).dot(u)
    v.normalize()
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    E2 = S + u * a + v * h
    R1 = (E - S).rotation_difference(E2 - S).to_matrix().to_4x4()
    ua.matrix = Matrix.Translation(S) @ R1 @ Matrix.Translation(-S) @ ua.matrix
    bpy.context.view_layer.update()
    E3, W3 = fa.head.copy(), hd.head.copy()
    T2 = S + u * d
    R2 = (W3 - E3).rotation_difference(T2 - E3).to_matrix().to_4x4()
    fa.matrix = Matrix.Translation(E3) @ R2 @ Matrix.Translation(-E3) @ fa.matrix
    bpy.context.view_layer.update()
    return ua, fa


def ik_bake(arm, base, name, aim, frames=None):
    """Copy `base` and solve both arms onto hand targets every frame, the way games layer a
    hand pose over a body clip. aim(side, sign, pelvis) -> (wrist target, elbow pole), world space."""
    f0, f1 = play(arm, base)
    if frames:
        f1 = min(f1, f0 + frames)
    act = bpy.data.actions[base].copy()
    act.name = name
    act.use_fake_user = True
    arm.animation_data.action = act
    inv = arm.matrix_world.inverted()
    sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        pel = arm.matrix_world @ arm.pose.bones["Bip01 Pelvis"].head
        for side, sgn in (("L", 1), ("R", -1)):
            T, P = aim(side, sgn, pel)
            for b in two_bone(arm, side, inv @ T, inv @ P):
                prop = "rotation_quaternion" if b.rotation_mode == "QUATERNION" else "rotation_euler"
                b.keyframe_insert(prop, frame=f)
    # drop the keys past the trimmed end
    for fc in all_fcurves(act):
        for k in [k for k in fc.keyframe_points if k.co.x > f1 + 0.5][::-1]:
            fc.keyframe_points.remove(k)
    arm.animation_data.action = None
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, f0, act).name = name
    for t in arm.animation_data.nla_tracks:
        t.mute = False
    print("baked", name, f0, f1)


def all_fcurves(act):
    """F-curves of an action (Blender 5 keeps them in layers, strips and channelbags)."""
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out


def derive(arm, mesh, speeds):
    """Clips the library does not have, made from the mocap: driving (seated, hands on the wheel)
    and pushing (walking with both hands on a handlebar)."""
    pb = arm.pose.bones
    head = lambda b: arm.matrix_world @ pb[b].head
    # which way the worker faces: from the foot to the toes in the walk
    play(arm, "m_walk_neutral_01")
    bpy.context.scene.frame_set(1)
    fwd = (head(BONE.format("L", "Toe0")) - head(BONE.format("L", "Foot"))) + (head(BONE.format("R", "Toe0")) - head(BONE.format("R", "Foot")))
    fwd.z = 0
    fwd.normalize()
    up = Vector((0, 0, 1))
    lat = up.cross(fwd)          # the worker's left
    # sitting: the seat is under the pelvis, at the lowest point of the buttocks
    f0, f1 = play(arm, "m_sit_chair_idle_neutral_01")
    bpy.context.scene.frame_set((f0 + f1) // 2)
    pel = head("Bip01 Pelvis")
    pts = [p for p in evaluated_points(mesh) if (p.xy - pel.xy).length < 0.13]
    seat = Vector((pel.x, pel.y, min(p.z for p in pts)))
    # the shared steering wheel: 0.45 m ahead of the seat point, 0.25 m above it
    wheel = seat + fwd * 0.45 + up * 0.25
    print("forward", tuple(round(v, 3) for v in fwd), "seat", tuple(round(v, 3) for v in seat), "pelvis", tuple(round(v, 3) for v in pel))
    # driving: wrists just short of the rim at nine and three o'clock, elbows out and down
    ik_bake(arm, "m_sit_chair_idle_neutral_01", "m_drive",
            lambda side, sg, pel: (wheel + lat * sg * 0.165 - fwd * 0.06 - up * 0.02, seat + lat * sg * 0.6 + up * 0.1), frames=360)
    # pushing: wrists on a bar 0.40 m ahead of the pelvis, just above it, moving with the pelvis
    play(arm, "m_walk_neutral_01")
    hips = []
    for f in range(1, 37):
        bpy.context.scene.frame_set(f)
        hips.append(head("Bip01 Pelvis").z)
    print("walk pelvis height", round(min(hips), 3), round(max(hips), 3))
    ik_bake(arm, "m_walk_neutral_01", "m_push",
            lambda side, sg, pel: (pel + fwd * 0.38 + lat * sg * 0.22 + up * 0.03, pel + lat * sg * 0.7 - fwd * 0.25 - up * 0.2))
    SEAT["push"] = {"bar": [0.42, round(sum(hips) / len(hips) + 0.05, 3)]}   # ahead of the pelvis, height
    speeds["m_push"] = speeds["m_walk_neutral_01"]
    speeds["m_drive"] = 0.0
    # seat point in glTF axes (Blender x, y, z -> x, z, -y), relative to the avatar's origin
    SEAT["seat"] = [round(seat.x, 4), round(seat.z, 4), round(-seat.y, 4)]
    SEAT["forward"] = [round(fwd.x, 4), 0.0, round(-fwd.y, 4)]
    return ["m_drive", "m_push"]


def empty_at(name, loc):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    return e


def build(name, clips, speeds, with_clips=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    objs = import_fbx(os.path.join(RB, name, f"{name}.fbx"))
    arm = next(o for o in objs if o.type == "ARMATURE")
    mesh = next(o for o in objs if o.type == "MESH")
    wire_textures(mesh, os.path.join(RB, name, "Textures"))
    arm.name = f"crew_{name}"
    arm.animation_data_create()
    arm.animation_data.action = None
    for clip in clips:
        before_actions = set(bpy.data.actions)
        a_objs = import_fbx(os.path.join(RB, "anim", f"{clip}.fbx"))
        speeds[clip] = round(clip_speed(a_objs), 4)
        a_arm = next(o for o in a_objs if o.type == "ARMATURE")
        f0, f1 = (int(v) for v in a_arm.animation_data.action.frame_range)
        # retarget: the clip was authored against its own bind pose, so copy the motion in world
        # space (rotations on every bone, position on the pelvis) and bake it for this avatar
        for pb in arm.pose.bones:
            if pb.name not in a_arm.pose.bones:
                continue
            c = pb.constraints.new("COPY_ROTATION")
            c.target, c.subtarget = a_arm, pb.name
            if pb.name == "Bip01 Pelvis":
                c = pb.constraints.new("COPY_LOCATION")
                c.target, c.subtarget = a_arm, pb.name
        bpy.context.view_layer.objects.active = arm
        for o in bpy.context.view_layer.objects:
            o.select_set(o == arm)
        bpy.ops.object.mode_set(mode="POSE")
        bpy.ops.pose.select_all(action="SELECT")
        bpy.ops.nla.bake(frame_start=f0, frame_end=f1, step=1, only_selected=False, visual_keying=True,
                         clear_constraints=True, use_current_action=False, bake_types={"POSE"})
        bpy.ops.object.mode_set(mode="OBJECT")
        act = arm.animation_data.action
        act.name = clip
        act.use_fake_user = True
        arm.animation_data.action = None
        track = arm.animation_data.nla_tracks.new()
        track.name = clip
        strip = track.strips.new(clip, f0, act)
        strip.name = clip
        for o in a_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        for a in set(bpy.data.actions) - before_actions - {act}:
            bpy.data.actions.remove(a)
    derived = derive(arm, mesh, speeds) if with_clips and clips is MALE else []
    # the avatar's own one-frame take is not a clip
    for a in list(bpy.data.actions):
        if a.name not in clips and a.name not in derived:
            bpy.data.actions.remove(a)
    shrink(1024)
    os.makedirs(OUT, exist_ok=True)
    if with_clips:
        # the clip library: the skeleton alone, every clip as a named animation
        bpy.data.objects.remove(mesh, do_unlink=True)
        export(os.path.join(OUT, f"clips_{'f' if clips is FEMALE else 'm'}.glb"), True)
    else:
        arm.animation_data.nla_tracks.clear() if hasattr(arm.animation_data.nla_tracks, "clear") else None
        for t in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(t)
        export(os.path.join(OUT, f"{name.lower()}.glb"), False)


def main():
    speeds = {}
    for name in WORKERS:
        build(name, [], speeds)                                 # people
    build("Construction_Male_08", MALE, speeds, with_clips=True)  # male clip library
    build("Construction_Female_01", FEMALE, speeds, with_clips=True)
    json.dump({"fps": FPS, "speed": speeds, **SEAT}, open(os.path.join(OUT, "clips.json"), "w"), indent=1)
    print("speeds", speeds)


main()
