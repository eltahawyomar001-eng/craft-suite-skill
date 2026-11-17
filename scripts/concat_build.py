"""Build a vertical short-form video in Concat (headless MCP) from a JSON spec.

usage: python3 concat_build.py <spec.json> [--preview t1,t2,...] [--export]
Paths in the spec are relative to the spec's "root" (default: the spec file's parent folder's parent).
Worked example: ~/craft-suite/projects/rare-quran-tiktok/specs/*.json
The spec names the audio, the shots (plates laid end to end with dissolves),
the phrases (Arabic + translations with their times) and the labels.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
from concat_cc import Concat  # noqa: E402

ROOT = None
FONTS = os.path.expanduser('~/craft-suite/fonts')


def build(spec, previews=(), export=False):
    name = spec['name']
    ROOT = spec['root']
    loc = os.path.join(ROOT, 'concat')
    os.makedirs(loc, exist_ok=True)
    P = os.path.join(loc, name)
    if os.path.exists(P):
        shutil.rmtree(P)                     # rebuild from the spec every time
    cc = Concat()
    cc('project_create', location=loc, name=name, video={"width": 1080, "height": 1920, "rateNum": 30, "rateDen": 1})
    for fam, f in [('Amiri Quran', 'AmiriQuran-Regular.ttf'), ('Amiri', 'Amiri-Regular.ttf'),
                   ('Cormorant Garamond', 'CormorantGaramond-Italic.ttf')]:
        cc('edit_apply', path=P, command={"op": "addFont", "family": fam, "path": os.path.join(FONTS, f)})

    # picture: shots end to end on T1, each trimmed to its slot, slow push, dissolve on each cut
    t = 0.0
    for k, sh in enumerate(spec['shots']):
        m = cc('media_import', path=P, file=os.path.join(ROOT, sh['file']))['createdId']
        c = cc('clip_add', path=P, mediaId=m, trackId='T1', start=t)['createdId']
        have = cc('media_probe', path=os.path.join(ROOT, sh['file'])).get('duration') or 5.0   # stills come in at 5 s
        cc('clip_trim', path=P, clipId=c, edge='end', delta=sh['len'] - have)
        z0, z1 = sh.get('zoom', (1.0, 1.06))
        cc('keyframe_set', path=P, clipId=c, property='scale', at=0.0, value=z0)
        cc('keyframe_set', path=P, clipId=c, property='scale', at=1.0, value=z1)
        if sh.get('offsetY') is not None:
            cc('clip_transform', path=P, clipId=c, offsetY=sh['offsetY'])
        patch = {}
        if k > 0 and spec.get('dissolve'):
            patch['transitionIn'] = {"id": spec.get('transition', 'concat.dissolve'), "duration": spec['dissolve']}
        if sh.get('effects'):
            patch['videoEffects'] = sh['effects']
        if patch:
            cc('clip_update', path=P, clipId=c, patch=patch)
        if sh.get('overlay'):                 # same picture, brighter TV, on the lane above: CRT flicker
            om = cc('media_import', path=P, file=os.path.join(ROOT, sh['overlay']))['createdId']
            oc = cc('clip_add', path=P, mediaId=om, trackId='T2', start=t)['createdId']
            cc('clip_trim', path=P, clipId=oc, edge='end', delta=sh['len'] - 5.0)
            cc('keyframe_set', path=P, clipId=oc, property='scale', at=0.0, value=z0)
            cc('keyframe_set', path=P, clipId=oc, property='scale', at=1.0, value=z1)
            for at, op in sh.get('flicker', []):
                cc('keyframe_set', path=P, clipId=oc, property='opacity', at=at, value=op)
            if patch.get('transitionIn'):
                cc('clip_update', path=P, clipId=oc, patch={"transitionIn": patch['transitionIn']})
        t += sh['len']
    total = t

    # sound
    a = cc('media_import', path=P, file=os.path.join(ROOT, spec['audio']))['createdId']
    ac = cc('clip_add', path=P, mediaId=a, trackId='T4', start=0)['createdId']

    # looks over everything
    for lk in spec.get('looks', []):
        lid = cc('effect_layer_add', path=P, start=0, duration=total, effectId=lk['id'], name=lk['id'].split('.')[-1])['createdId']
        if lk.get('params'):
            cc('clip_update', path=P, clipId=lid, patch={"videoEffects": [{"id": lk['id'], "params": lk['params']}]})
        if lk.get('opacity') is not None:
            cc('clip_update', path=P, clipId=lid, patch={"opacity": lk['opacity']})
        if lk.get('mask'):                    # e.g. a soft dark band behind the words
            cc('clip_mask', path=P, clipId=lid, mask=lk['mask'])

    # words
    st = spec['style']
    def title(text, start, end, style, offsetY, fx=None, fade=0.45):
        s = dict(style); s['content'] = text
        c = cc('title_add', path=P, start=start, duration=end - start, above=True, offsetY=offsetY, style=s)['createdId']
        patch = {"fadeIn": fade, "fadeOut": fade}
        if fx:
            patch['videoEffects'] = fx
        cc('clip_update', path=P, clipId=c, patch=patch)
        return c
    for lab in spec.get('labels', []):
        title(lab['text'], lab.get('start', 0), lab.get('end', total), st[lab['style']], lab['y'], fade=lab.get('fade', 0.6))
    for ph in spec['phrases']:
        title(ph['ar'], ph['start'], ph['end'], st['ar'], st['ar_y'], fx=st.get('ar_fx'))
        for key in ('en', 'de'):
            if ph.get(key):
                title(ph[key], ph['start'], ph['end'], st[key], st[key + '_y'])
    cc('project_save', path=P)

    outdir = os.path.join(ROOT, 'out', name)
    os.makedirs(outdir, exist_ok=True)
    for tt in previews:
        cc('preview_frame', path=P, time=tt, width=1080, height=1920, output=os.path.join(outdir, f'frame_{tt:05.2f}.png'))
    if export:
        job = cc('export_start', path=P, output=os.path.join(outdir, f'{name}_master.mp4'), width=1080, height=1920, crf=17)['job']
        while True:
            w = cc('export_wait', job=job, timeoutSeconds=600)
            if w.get('state') != 'running':
                break
        print('export', w.get('state'), w.get('output'))
    cc.close()
    print('built', P, 'total', round(total, 2), 's')


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    spec.setdefault('root', os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[1]))))
    prev = []
    if '--preview' in sys.argv:
        prev = [float(x) for x in sys.argv[sys.argv.index('--preview') + 1].split(',')]
    build(spec, prev, '--export' in sys.argv)
