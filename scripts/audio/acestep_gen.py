"""ACE-Step 1.5 from code: sketch music (beds, loops, stingers) offline.

The idea half of the soundtrack pipeline: ACE-Step generates a take from a
text caption; LMMS arranges, refines and loops it; Audacity finishes it.
Runs in ACE-Step's own venv (~/craft-suite/repos/ACE-Step-1.5/.venv) with the
models in ~/craft-suite/models/ace-step (install-audio.sh acestep acestep-models).

    acestep-gen --caption "warm kalimba lullaby, soft felt piano, cosy, slow" \
                --duration 30 --bpm 72 --key "D major" --seeds 7 11 --out takes/

    # or from Python, inside that venv:
    from acestep_gen import Studio
    with Studio(lm=False) as st:                       # DiT only: about half the memory
        paths = st.generate('cosy music box loop', duration=20, seeds=[3], out='takes')

Memory: the 2B turbo DiT alone needs ~6 GB; the 1.7B "thinking" LM adds ~4 GB.
On a 16 GB Mac keep lm=False (the default) and run nothing else heavy at the
same time (no simulator, no emulator, no native compile). The LM only helps
when you leave bpm/key/duration open or write lyrics; for instrumental beds
with explicit bpm/key/duration it adds little.

Takes are 48 kHz stereo WAV (32-bit float), one per seed, named
<stem>_s<seed>.wav. Every take is a sketch: listen, pick, then cut and loop it
in LMMS (Song.sample) and finish in Audacity.
"""
from __future__ import annotations

import argparse
import glob
import os
import shutil
import sys
import time

CS = os.path.expanduser('~/craft-suite')
REPO = os.path.join(CS, 'repos/ACE-Step-1.5')
MODELS = os.environ.get('ACESTEP_CHECKPOINTS_DIR', os.path.join(CS, 'models/ace-step'))
os.environ['ACESTEP_CHECKPOINTS_DIR'] = MODELS
os.environ.setdefault('PYTORCH_ENABLE_MPS_FALLBACK', '1')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')

DIT = 'acestep-v15-turbo'
LM = 'acestep-5Hz-lm-1.7B'


def _device() -> str:
    import torch
    if torch.cuda.is_available():
        return 'cuda'
    if getattr(torch.backends, 'mps', None) and torch.backends.mps.is_available():
        return 'mps'
    return 'cpu'


class Studio:
    """Loads the models once; generate() as many takes as you like."""

    def __init__(self, lm: bool = False, device: str | None = None):
        if not os.path.isdir(os.path.join(MODELS, DIT)):
            raise FileNotFoundError(f'ACE-Step models missing in {MODELS}: run install-audio.sh acestep-models')
        sys.path.insert(0, REPO)
        from acestep.handler import AceStepHandler
        from acestep.llm_inference import LLMHandler
        self.device = device or _device()
        self.dit = AceStepHandler()
        msg, ok = self.dit.initialize_service(project_root=REPO, config_path=DIT, device=self.device)
        if not ok:
            raise RuntimeError(f'ACE-Step DiT failed to load: {msg}')
        self.llm = LLMHandler()
        if lm:
            backend = 'mlx' if self.device == 'mps' else 'pt'
            msg, ok = self.llm.initialize(checkpoint_dir=MODELS, lm_model_path=LM, backend=backend, device=self.device)
            if not ok:
                raise RuntimeError(f'ACE-Step LM failed to load: {msg}')
        self.lm = lm

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self.dit = self.llm = None
        try:
            import gc
            import torch
            gc.collect()
            if self.device == 'mps':
                torch.mps.empty_cache()
        except Exception:
            pass

    def generate(self, caption: str, duration: float = 30, bpm: int | None = None, key: str = '',
                 timesig: str = '4', lyrics: str = '[Instrumental]', seeds=(7,), steps: int = 8,
                 shift: float = 3.0, out: str = '.', stem: str = 'take') -> list[str]:
        from acestep.inference import GenerationConfig, GenerationParams, generate_music
        os.makedirs(out, exist_ok=True)
        paths = []
        for seed in seeds:
            params = GenerationParams(
                caption=caption, lyrics=lyrics, instrumental=lyrics.strip() in ('', '[Instrumental]'),
                bpm=bpm, keyscale=key, timesignature=timesig, duration=float(duration),
                inference_steps=steps, shift=shift, seed=int(seed), thinking=self.lm,
                use_cot_metas=self.lm, use_cot_caption=self.lm, use_cot_language=self.lm,
            )
            config = GenerationConfig(batch_size=1, use_random_seed=False, seeds=[int(seed)], audio_format='wav32')
            tmp = os.path.join(out, f'.acestep_{stem}_{seed}_{int(time.time())}')
            t0 = time.time()
            res = generate_music(self.dit, self.llm, params, config, save_dir=tmp)
            if not res.success:
                raise RuntimeError(f'ACE-Step generation failed: {res.error}')
            src = res.audios[0].get('path') or (glob.glob(os.path.join(tmp, '**', '*.wav'), recursive=True) or [None])[0]
            dst = os.path.abspath(os.path.join(out, f'{stem}_s{seed}.wav'))
            shutil.move(src, dst)
            shutil.rmtree(tmp, ignore_errors=True)
            print(f'{dst}  ({time.time() - t0:.0f} s)', flush=True)
            paths.append(dst)
        return paths


def main(argv=None):
    ap = argparse.ArgumentParser(description='Generate music takes with ACE-Step 1.5 (offline).')
    ap.add_argument('--caption', required=True, help='style, mood, instruments, tempo words (max 512 chars)')
    ap.add_argument('--duration', type=float, default=30, help='seconds, 10-600')
    ap.add_argument('--bpm', type=int, default=None)
    ap.add_argument('--key', default='', help='e.g. "D major", "A minor"')
    ap.add_argument('--timesig', default='4', help='2, 3, 4 or 6 (for 6/8)')
    ap.add_argument('--lyrics', default='[Instrumental]')
    ap.add_argument('--seeds', type=int, nargs='+', default=[7])
    ap.add_argument('--steps', type=int, default=8, help='turbo: 1-20, 8 recommended')
    ap.add_argument('--lm', action='store_true', help='also load the 1.7B LM (~4 GB more memory)')
    ap.add_argument('--device', default=None, help='mps | cuda | cpu (default: best available)')
    ap.add_argument('--out', default='.')
    ap.add_argument('--stem', default='take')
    a = ap.parse_args(argv)
    with Studio(lm=a.lm, device=a.device) as st:
        st.generate(a.caption, duration=a.duration, bpm=a.bpm, key=a.key, timesig=a.timesig, lyrics=a.lyrics,
                    seeds=a.seeds, steps=a.steps, out=a.out, stem=a.stem)


if __name__ == '__main__':
    main()
