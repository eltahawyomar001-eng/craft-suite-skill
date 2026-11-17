// The crew and the fleet, rigged the way games rig them: mocap clips on shared skeletons
// (Microsoft Rocketbox), walk cycles played at the speed the worker actually moves so the feet
// never slide, drivers seated with their hands on the wheel, wheels that roll by the distance
// travelled and steer by the path's curvature, brushes and augers that spin while they work.
// Models: public/models/crew (art/blender/crew.py) and public/models/fleet (art/blender/fleet.py).
import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';

const BASE = import.meta.env.BASE_URL;

/** Load everybody once. Returns factories for people and machines. */
export async function loadCast(loader) {
  const glb = (p) => loader.loadAsync(`${BASE}models/${p}`);
  const [clipsM, clipsF, info, mower, sweeper, blower, gondola, davit, props, m08, m07, f01, gard] = await Promise.all([
    glb('crew/clips_m.glb'), glb('crew/clips_f.glb'), fetch(`${BASE}models/crew/clips.json`).then((r) => r.json()),
    glb('fleet/mower.glb'), glb('fleet/sweeper.glb'), glb('fleet/blower.glb'), glb('fleet/gondola.glb'), glb('fleet/davit.glb'),
    glb('fleet/props.glb'),
    glb('crew/construction_male_08.glb'), glb('crew/construction_male_07.glb'), glb('crew/construction_female_01.glb'), glb('crew/gardener_male_01.glb'),
  ]);
  const clips = new Map([...clipsM.animations, ...clipsF.animations].map((c) => [c.name, c]));
  const avatars = { m08: m08.scene, m07: m07.scene, f01: f01.scene, gardener: gard.scene };
  const machines = { mower: mower.scene, sweeper: sweeper.scene, blower: blower.scene, gondola: gondola.scene, davit: davit.scene };
  const shadows = (o) => o.traverse((m) => { if (m.isMesh) { m.castShadow = false; m.frustumCulled = !m.isSkinnedMesh; } });
  return {
    info,
    person(name) {
      const o = cloneSkinned(avatars[name]);
      shadows(o);
      return new Person(o, clips, info, name === 'f01' ? 'f' : 'm');
    },
    machine(name) {
      const o = machines[name].clone(true);
      shadows(o);
      return new Machine(o, name);
    },
    prop(name) { return props.scene.getObjectByName(name).clone(true); },
  };
}

// ---- motion along a route ---------------------------------------------------------------------------

/** A dense polyline with arc length; at(s) gives position, heading and curvature. */
export class Path {
  constructor(pts) {
    this.p = pts;
    this.S = [0];
    for (let i = 1; i < pts.length; i++) this.S.push(this.S[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    this.L = this.S[this.S.length - 1];
  }
  at(s, out = {}) {
    const { p, S } = this;
    s = Math.max(0, Math.min(this.L, s));
    let lo = 0, hi = S.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (S[m] <= s) lo = m; else hi = m; }
    const k = (s - S[lo]) / ((S[hi] - S[lo]) || 1);
    out.x = p[lo][0] + (p[hi][0] - p[lo][0]) * k;
    out.z = p[lo][1] + (p[hi][1] - p[lo][1]) * k;
    // heading from a short chord (smooth over the resampled corners), curvature from two chords
    const a = this._dir(s - 0.6), b = this._dir(s + 0.6);
    out.dx = (a[0] + b[0]) / 2; out.dz = (a[1] + b[1]) / 2;
    const n = Math.hypot(out.dx, out.dz) || 1;
    out.dx /= n; out.dz /= n;
    const cross = a[0] * b[1] - a[1] * b[0];
    out.k = cross / 1.2;                      // signed, 1/m (positive turns towards +z from +x)
    return out;
  }
  _dir(s) {
    const { p, S } = this;
    s = Math.max(0.001, Math.min(this.L - 0.001, s));
    let i = 1;
    while (i < S.length - 1 && S[i] < s) i++;
    const dx = p[i][0] - p[i - 1][0], dz = p[i][1] - p[i - 1][1];
    const n = Math.hypot(dx, dz) || 1;
    return [dx / n, dz / n];
  }
}

/** Distance travelled at step time tau: wait t0, speed up over ta, cruise, slow down, stop at L.
 *  The same profile wrote the clean-time map (art/blender/wear.py, _profile). */
export function travelled(c, tau) {
  const { v, t0, ta, L } = c;
  const t = tau - t0;
  if (t <= 0) return 0;
  const tc = L / v - ta;
  if (t < ta) return (v * t * t) / (2 * ta);
  if (t < ta + tc) return (v * ta) / 2 + v * (t - ta);
  const t2 = Math.min(t - ta - tc, ta);
  return (v * ta) / 2 + v * tc + v * t2 - (v * t2 * t2) / (2 * ta);
}

// ---- people ----------------------------------------------------------------------------------------

/** A worker: one mixer, clips cross-faded, the walk played at the speed the worker moves. */
export class Person {
  constructor(obj, clips, info, sex) {
    this.obj = obj;
    this.info = info;
    this.sex = sex;
    this.mixer = new THREE.AnimationMixer(obj);
    this.clips = clips;
    this.actions = new Map();
    this.current = null;
    this.walkName = sex === 'f' ? 'f_walk_neutral_01' : 'm_walk_neutral_01';
    this.yaw = 0;
    this.held = null;
  }
  action(name) {
    if (!this.actions.has(name)) this.actions.set(name, this.mixer.clipAction(this.clips.get(name)));
    return this.actions.get(name);
  }
  play(name, fade = 0.45) {
    if (this.current === name) return this.action(name);
    const next = this.action(name);
    next.enabled = true;
    next.setEffectiveTimeScale(1);
    next.setEffectiveWeight(1);
    next.time = name.includes('idle') || name.includes('drive') ? Math.random() * next.getClip().duration : next.time;
    next.play();
    const prev = this.current && this.action(this.current);
    if (prev) next.crossFadeFrom(prev, fade, true);
    this.current = name;
    return next;
  }
  /** Seat the worker on a machine: pelvis over the seat point, facing the machine's +x. */
  seat(machine) {
    const s = machine.obj.getObjectByName('seat');
    this.obj.position.set(s.position.x, s.position.y - this.info.seat[1], s.position.z);
    this.obj.rotation.set(0, Math.PI / 2, 0);
    machine.obj.add(this.obj);
    this.play('m_drive', 0);
  }
  /** Walk to (x, z) facing along (dx, dz); speed in m/s picks walk or idle and the playback rate. */
  move(x, z, dx, dz, speed, dt, idle) {
    this.obj.position.x = x;
    this.obj.position.z = z;
    if (speed > 0.05) {
      // turn smoothly (people do not snap round), at most ~2.5 rad/s
      const want = Math.atan2(dx, dz);
      let d = want - this.yaw;
      d = Math.atan2(Math.sin(d), Math.cos(d));
      this.yaw += Math.sign(d) * Math.min(Math.abs(d), 2.5 * dt);
      this.obj.rotation.y = this.yaw;
      const a = this.play(this.walkName, 0.35);
      a.setEffectiveTimeScale(speed / (this.info.speed[this.walkName] || 1));
    } else {
      this.play(idle, 0.5);
    }
  }
  face(yaw) { this.yaw = yaw; this.obj.rotation.y = yaw; }
  /** A tablet held in both hands, its screen towards the face. */
  hold(prop) {
    this.held = prop;
    prop.visible = true;
    this._L = this.obj.getObjectByName('Bip01_L_Hand');
    this._R = this.obj.getObjectByName('Bip01_R_Hand');
    this._H = this.obj.getObjectByName('Bip01_Head');
  }
  update(dt) {
    this.mixer.update(dt);
    if (this.held && this._L) {
      this.obj.updateMatrixWorld(true);
      const l = V1.setFromMatrixPosition(this._L.matrixWorld), r = V2.setFromMatrixPosition(this._R.matrixWorld), h = V3.setFromMatrixPosition(this._H.matrixWorld);
      const mid = V4.addVectors(l, r).multiplyScalar(0.5);
      const ax = V5.subVectors(r, l).normalize();
      const toFace = V6.subVectors(h, mid);
      const up = toFace.sub(V7.copy(ax).multiplyScalar(toFace.dot(ax))).normalize();
      const fw = V7.crossVectors(ax, up);
      M4.makeBasis(ax, up, fw).setPosition(mid.addScaledVector(up, 0.02));
      this.held.matrixAutoUpdate = false;
      this.held.matrix.copy(M4);
      this.held.matrixWorldNeedsUpdate = true;
    }
  }
}
const V1 = new THREE.Vector3(), V2 = new THREE.Vector3(), V3 = new THREE.Vector3(), V4 = new THREE.Vector3();
const V5 = new THREE.Vector3(), V6 = new THREE.Vector3(), V7 = new THREE.Vector3(), M4 = new THREE.Matrix4();

// ---- machines --------------------------------------------------------------------------------------

/** A machine on wheels (or a cradle on ropes): rolling wheels, steered rear axle, spinning tools. */
export class Machine {
  constructor(obj, name) {
    this.obj = obj;
    this.name = name;
    this.wheels = [];
    obj.traverse((o) => {
      if (/^wheel_/.test(o.name) && !o.isMesh) this.wheels.push(o);
      else if (/^wheel_/.test(o.name) && o.isMesh && !this.wheels.includes(o.parent)) this.wheels.push(o);
    });
    // wheel radius from the geometry
    this.radius = new Map(this.wheels.map((w) => {
      const b = new THREE.Box3().setFromObject(w);
      return [w, Math.max(0.05, (b.max.y - b.min.y) / 2)];
    }));
    this.steer = ['steer_rl', 'steer_rr'].map((n) => obj.getObjectByName(n)).filter(Boolean);
    this.brushes = ['brush_l', 'brush_r'].map((n) => obj.getObjectByName(n)).filter(Boolean);
    this.auger = obj.getObjectByName('auger');
    const fl = obj.getObjectByName('wheel_fl'), rl = obj.getObjectByName('steer_rl');
    this.wheelbase = fl && rl ? Math.abs(fl.position.x - rl.position.x) : 1.2;
    this.yaw = null;
    this.pitch = 0;
  }
  /** Put the machine at (x, z) heading (dx, dz); ds metres since the last frame, k the curvature. */
  drive(x, z, dx, dz, ds, k, dt, working) {
    const o = this.obj;
    o.position.x = x;
    o.position.z = z;
    const yaw = Math.atan2(-dz, dx);
    o.rotation.y = yaw;
    for (const w of this.wheels) w.rotation.z -= ds / this.radius.get(w);
    // rear-wheel steering: the rear wheels turn against the bend (k < 0 bends towards -z, i.e. left)
    const delta = THREE.MathUtils.clamp(Math.atan(this.wheelbase * k), -0.55, 0.55);
    for (const s of this.steer) s.rotation.y += (delta - s.rotation.y) * Math.min(1, dt * 6);
    if (working) {
      for (const [i, b] of this.brushes.entries()) b.rotation.y += dt * 8.5 * (i ? 1 : -1);
      if (this.auger) this.auger.rotation.z -= dt * 11;
    }
    // a little life in the body: settle back on braking, lean out of the bends
    const speed = dt > 0 ? ds / dt : 0;
    const acc = dt > 0 ? (speed - (this._v || 0)) / dt : 0;
    this._v = speed;
    this.pitch += (THREE.MathUtils.clamp(-acc * 0.004, -0.02, 0.02) - this.pitch) * Math.min(1, dt * 4);
    o.rotation.z = this.pitch;
    o.rotation.x = THREE.MathUtils.clamp(speed * speed * k * 0.01, -0.02, 0.02);
  }
}
