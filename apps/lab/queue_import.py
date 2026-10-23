"""Fill the Lab's Review queue (Review tab) from material prepared offline.
  python queue_import.py melody <recorder session dir>            # each labelled take -> a Melody A/B item
  python queue_import.py replicate <replicate_lines out dir> <recorder session dir>
                                                                  # each take x condition -> a 3-option Replicate item
Melody items are analysed by the running Lab (POST /api/analyze), so they use exactly the Lab's code. Replicate items
are imported from replicate_lines.py renders; the condition (with/without profile) is stored in the take but not shown.
Env: AURALIZE_LAB (data dir), LAB_URL (default http://127.0.0.1:8770)."""
import json, os, random, shutil, sys, time, urllib.request
import numpy as np, soundfile as sf
from home import HOME
LAB = os.environ.get('AURALIZE_LAB', f'{HOME}/lab')
URL = os.environ.get('LAB_URL', 'http://127.0.0.1:8770')


def queue_add(items):
    p = f'{LAB}/queue.json'
    q = json.load(open(p)) if os.path.exists(p) else []
    have = {it['id'] for it in q}
    q += [it for it in items if it['id'] not in have]
    json.dump(q, open(p, 'w'), indent=1)
    print(f'queue: {len(q)} items ({len(q) - len(have)} new)')


def latency_ms(session):
    try: return int(json.load(open(f'{session}/profile.json'))['timing']['offset_ms'])
    except Exception: return 0


def melody(session):
    meta = json.load(open(f'{session}/meta.json')); lat = latency_ms(session); items = []
    for name, p in sorted(meta['prompts'].items()):
        if not p.get('label'): continue
        body = open(f'{session}/{name}.wav', 'rb').read()
        q = f"mode=melody&bpm={p.get('bpm', 0) if p.get('bars') else 0}&bars={p.get('bars', 0)}&countin={1 if p.get('countIn') else 0}&latency_ms={lat}&params=%7B%7D"
        r = json.loads(urllib.request.urlopen(urllib.request.Request(f'{URL}/api/analyze?{q}', data=body, method='POST'), timeout=600).read())
        if r.get('error'): print(name, 'error', r['error']); continue
        print(name, r['id'], len(r['notes']), 'notes', '| B:', len(r['alt']['notes']) if r.get('alt') else '-')
        if not r['notes'] and not (r.get('alt') and r['alt']['notes']): continue   # unpitched take: nothing to judge here
        items.append(dict(id=r['id'], mode='melody', label=f'Melody A/B · {name} “{p["label"]}”'))
    queue_add(items)


def replicate(out_dir, session):
    meta = json.load(open(f'{session}/meta.json')); items = []
    sets = {}
    for f in sorted(os.listdir(out_dir)):
        if f.startswith('results_') and f.endswith('.json'):
            sets[f[8:-5]] = {r['take']: r for r in json.load(open(f'{out_dir}/{f}'))}
    stamp = time.strftime('%Y%m%d-%H%M%S'); tag = os.path.basename(out_dir.rstrip('/'))
    for take in sorted({t for s in sets.values() for t in s}):
        conds = [c for c in sets if take in sets[c]]; random.shuffle(conds)
        for vi, cond in enumerate(conds):
            r = sets[cond][take]; tid = f'{stamp}-{tag}-{take}-v{vi + 1}'
            files = {'orig': f'{tid}_orig.wav'}; shutil.copy(f'{out_dir}/{take}_target.wav', f'{LAB}/renders/{tid}_orig.wav')
            opts = []
            for i, o in enumerate(r['options'][:3]):
                src = f'{out_dir}/{take}_{o["tag"]}.wav'
                if not os.path.exists(src): continue
                shutil.copy(src, f'{LAB}/renders/{tid}_opt{i + 1}.wav'); files[f'opt{i + 1}'] = f'{tid}_opt{i + 1}.wav'
                opts.append(dict(code=o['code'], loss=round(o['loss_line'], 3), structure=o['structure'], simplified=o.get('simplified')))
            step = 60 / r['bpm'] / 4
            res = dict(kind='replicate', line_kind=r['kind'], events=r['n_events'], notes=r['events'], pattern=None, bpm=r['bpm'], bars=r['bars'],
                       grid=True, tuning=r.get('tuning', 0), options=opts, codes={f'option {i + 1}': o['code'] for i, o in enumerate(opts)},
                       id=tid, mode='replicate', files=files, analysis_s=r.get('wall_s'), render_s=0.0, condition=cond, source=out_dir,
                       opts=dict(bpm=r['bpm'], bars=r['bars'], profile=cond.startswith('prof'), imported=True), duration=r['bars'] * 16 * step)
            json.dump(res, open(f'{LAB}/takes/{tid}.json', 'w'), indent=1)
            items.append(dict(id=tid, mode='replicate', label=f'Replicate · {take} “{meta["prompts"][take]["label"]}” · variant {vi + 1} of {len(conds)}'))
    queue_add(items)


if __name__ == '__main__':
    os.makedirs(f'{LAB}/takes', exist_ok=True); os.makedirs(f'{LAB}/renders', exist_ok=True)
    {'melody': lambda: melody(sys.argv[2]), 'replicate': lambda: replicate(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
