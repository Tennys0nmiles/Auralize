"""Step C on the owner's takes: top-3 GM preset suggestions per take, each rendered playing the take's transcribed
line, for a listening page. Methods: unit matching (with the user's profile, if given) and fused (unit + embedding).
Usage: python suggest_presets.py <session dir> <out dir> [--profile p.json]"""
import argparse, html, json, os
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
import fastfit as F, units as U, match as M
import replicate_lines as R

ap = argparse.ArgumentParser(); ap.add_argument('session'); ap.add_argument('out'); ap.add_argument('--profile'); ap.add_argument('--hints'); a = ap.parse_args()
import hints as H
HINTS = json.load(open(a.hints)) if a.hints else {}
os.makedirs(a.out, exist_ok=True)
meta = json.load(open(f'{a.session}/meta.json'))
prof = json.load(open(a.profile)) if a.profile else None
lat = (json.load(open(f'{a.session}/profile.json')).get('timing', {}).get('offset_ms') or 0) / 1000 if os.path.exists(f'{a.session}/profile.json') else 0.0
S = F.ScoreServer(k=1, sr=24000, nice=10); S48 = F.ScoreServer(k=4, sr=48000, nice=10)
takes = sorted(n for n, p in meta['prompts'].items() if p.get('label'))
# embeddings of the take windows
rows = []
for name in takes:
    p = meta['prompts'][name]; x = R.load48(f'{a.session}/{name}.wav')
    xw, bpm, bars, t0 = R.take_window(x, p, lat)
    if not bpm:
        dur = len(xw) / 48000; bpm, bars = 240 / dur, 1
    kind, events, vf = R.line_events(xw, 48000, bpm, bars, 0.03 if p.get('bars') else 0.0)
    sf.write(f'{a.out}/{name}_target.wav', (xw / (np.max(np.abs(xw)) + 1e-9) * 0.5).astype(np.float32), 48000)
    rows.append(dict(name=name, label=p['label'], x=xw, bpm=bpm, bars=bars, kind=kind, events=events))
open(f'{U.UNITS}/owner_list.txt', 'w').write('\n'.join(f'{a.out}/{r["name"]}_target.wav' for r in rows))
os.system(f'nice -n 10 /mnt/data/Auralize/venv-emb/bin/python emb.py {U.UNITS}/owner_list.txt {U.UNITS}/owner_emb.npz 6.0 > /dev/null 2>&1')
E = np.load(f'{U.UNITS}/owner_emb.npz'); EM = {os.path.basename(p)[:-11]: e for p, e in zip(E['paths'], E['emb'])}
secs, out = [], []
for r in rows:
    vu, allu, spread = M.take_units(r['x'], S)
    ru = M.rank_unit(vu, prof); re_ = M.rank_embed(EM[r['name']], vu.get('f0_midi'))
    fused = M.fuse(ru, re_)
    hc = HINTS.get(r['name'])
    if hc:
        ru = H.filter_presets(hc, ru, lambda n: M.P[n]['family']); fused = H.filter_presets(hc, fused, lambda n: M.P[n]['family'])
    picks = {'unit': [x[1] for x in ru[:3]], 'unit+embed': [x[1] for x in fused[:3]]}
    pat = R.bar_pattern(r['events'], r['bars'], r['kind'], (lambda e: R.note_name(e['midi'])) if r['kind'] == 'notes' else (lambda e: 'c3'))
    if r['kind'] == 'hits':
        pat = pat.replace('x', 'c3')
    cells = []
    for meth, names in picks.items():
        for i, nm in enumerate(names):
            code = f'setcps({r["bpm"]:.3f}/60/4)\nnote("{pat}").s("{nm}").n({M.P[nm]["n"]})'
            y = S48.render([code], r['bpm'] / 240, 1.0, cycles=r['bars'])[0]
            fn = f'{r["name"]}_{meth.replace("+", "_")}_{i + 1}.wav'
            sf.write(f'{a.out}/{fn}', (y / (np.max(np.abs(y)) + 1e-9) * 0.5).astype(np.float32), 48000)
            cells.append(f'<div class="opt"><div class="lbl">{html.escape(meth)} #{i + 1}: <b>{nm[3:].replace("_", " ")}</b> <span class="mut">({M.P[nm]["family"]})</span></div>'
                         f'<audio controls preload="none" src="{fn}"></audio><details><summary>code</summary><pre>{html.escape(code)}</pre></details></div>')
    out.append(dict(take=r['name'], label=r['label'], unit=vu, spread=spread, n_units=len(allu), picks=picks))
    secs.append(f'<section data-id="{r["name"]}"><h2>{r["name"]}: “{html.escape(r["label"])}” <span class="mut">({len(allu)} units, spread {spread:.2f})</span></h2>'
                f'<div class="grid"><div class="opt"><div class="lbl">Your recording</div><audio controls preload="none" src="{r["name"]}_target.wav"></audio></div>{"".join(cells)}</div>'
                f'<div class="rate"><label>Best suggestion: <select data-k="pick"><option></option>{"".join(f"<option>{m} #{i+1}</option>" for m in picks for i in range(3))}<option>none</option></select></label>'
                f'<label>Note <input data-k="note" size="40"></label></div></section>')
S.close(); S48.close()
json.dump(out, open(f'{a.out}/suggestions.json', 'w'), indent=1, default=float)
page = f'''<!doctype html><html><head><meta charset="utf-8"><title>Instrument suggestions</title><meta name="viewport" content="width=device-width, initial-scale=1">
<style>:root{{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#e2e0da;--card:#fff}}@media (prefers-color-scheme: dark){{:root{{--bg:#151514;--fg:#ecebe7;--mut:#a3a19b;--line:#33322f;--card:#1e1e1c}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;max-width:1150px;margin:0 auto;padding:16px}}section{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:12px 0}}
h2{{font-size:16px;margin:2px 0 8px}}.mut{{color:var(--mut);font-weight:normal;font-size:13px}}.lbl{{font-size:13px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}}audio{{width:100%}}
pre{{white-space:pre-wrap;font-size:11px;background:var(--bg);padding:6px;border-radius:6px}}.rate{{display:flex;flex-wrap:wrap;gap:12px;margin-top:8px;font-size:13px}}button{{font:inherit;padding:6px 12px}}</style></head><body>
<h1>Perform: which preset instrument does your take belong to?</h1>
<p>Step C test. For each take, your transcribed notes/rhythm are played on the <b>top-3 GM presets</b> from two methods:
<b>unit</b> (your typical "sound unit" vs each preset's note, on things a voice controls: attack, decay, brightness relative to your
range, noisiness, vibrato) and <b>unit+embed</b> (fused with a neural audio fingerprint). These takes were synth imitations, so
synth presets are fair answers. Pick the best suggestion (or none). Copy picks at the end.</p>
{''.join(secs)}<p><button id="copy">Copy my picks</button> <span id="msg"></span></p>
<script>const KEY='auralize-presets-'+location.pathname;let st={{}};try{{st=JSON.parse(localStorage.getItem(KEY)||'{{}}')}}catch(e){{}}
document.querySelectorAll('section').forEach(s=>{{const id=s.dataset.id;s.querySelectorAll('[data-k]').forEach(el=>{{const k=el.dataset.k;if(st[id]&&st[id][k]!=null)el.value=st[id][k];
el.addEventListener('change',()=>{{st[id]=st[id]||{{}};st[id][k]=el.value;try{{localStorage.setItem(KEY,JSON.stringify(st))}}catch(e){{}}}});}});}});
document.getElementById('copy').onclick=async()=>{{const t=JSON.stringify(st,null,1);try{{await navigator.clipboard.writeText(t);document.getElementById('msg').textContent='copied';}}catch(e){{prompt('Copy:',t)}}}};</script></body></html>'''
open(f'{a.out}/presets.html', 'w').write(page)
for o in out: print(o['take'], o['label'][:30], '| unit:', o['picks']['unit'], '| fused:', o['picks']['unit+embed'])
