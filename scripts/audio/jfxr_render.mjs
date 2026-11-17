// jfxr from the command line: render a sound to WAV with jfxr's own synth
// (~/craft-suite/repos/jfxr/lib, built by install-audio.sh).
//
//   node jfxr_render.mjs SPEC.json OUT.wav        render one sound
//   node jfxr_render.mjs --presets                list preset generators
//   node jfxr_render.mjs --params                 list every parameter (unit, range, default, help)
//
// SPEC is either a .jfxr file saved from the jfxr app (any version-1 sound
// JSON), or a recipe that starts from a preset generator and overrides
// parameters, reproducibly:
//   { "preset": "Blip/select", "seed": 7, "params": { "frequency": 880, "decay": 0.12 } }
// Parameter names are jfxr's keys (attack, sustain, decay, frequency,
// frequencySweep, waveform, harmonics, vibratoDepth, lowPassCutoff, …).
// The output is 44.1 kHz 16-bit mono; take it into Audacity to finish.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';

globalThis.self = globalThis; // the UMD bundle looks for `self`
const require = createRequire(import.meta.url);
const jfxr = require(path.join(os.homedir(), 'craft-suite/repos/jfxr/lib/dist/jfxr.min.js'));

const args = process.argv.slice(2);

if (args[0] === '--presets') {
  for (const p of jfxr.ALL_PRESETS) console.log(p.name);
  process.exit(0);
}

if (args[0] === '--params') {
  const s = new jfxr.Sound();
  s.forEachParam((key, p) => {
    const range = p.type === 'enum' ? Object.keys(p.values).join('|') : `${p.minValue}..${p.maxValue}`;
    console.log(`${key} [${p.unit || p.type || ''}] ${range} default=${p.defaultValue} — ${(p.description || p.label || '').replace(/\s+/g, ' ')}`);
  });
  process.exit(0);
}

if (args.length < 2) {
  console.error('usage: node jfxr_render.mjs SPEC.json OUT.wav | --presets | --params');
  process.exit(2);
}

const spec = JSON.parse(fs.readFileSync(args[0], 'utf8'));
let json;
if (spec.preset) {
  const preset = jfxr.ALL_PRESETS.find((p) => p.name.toLowerCase() === String(spec.preset).toLowerCase());
  if (!preset) throw new Error(`no jfxr preset ${spec.preset}; try --presets`);
  if (spec.seed) preset.random = new preset.random.constructor(spec.seed);
  const sound = new jfxr.Sound();
  preset.applyTo(sound);
  for (const [k, v] of Object.entries(spec.params || {})) {
    if (!sound[k] || typeof sound[k] !== 'object' || !('value' in sound[k])) throw new Error(`no jfxr parameter ${k}; try --params`);
    sound[k].value = v;
  }
  json = sound.serialize();
} else {
  json = JSON.stringify(spec);
}

new jfxr.Synth(json).run((clip) => {
  fs.writeFileSync(args[1], Buffer.from(clip.toWavBytes()));
  console.log(`${path.resolve(args[1])} ${clip.getNumSamples()} samples @ ${clip.getSampleRate()} Hz`);
});
