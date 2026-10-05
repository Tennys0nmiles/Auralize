"""Blind pick page for replicate_lines.py runs: per take, the recording and all options from both conditions
(noprof*, prof*) shuffled as A-F; pick the closest, rate it, and say whether the notes/rhythm were transcribed right.
Usage: python make_pick_lines.py <out dir>  -> <out dir>/pick.html
"""
import glob, hashlib, html, json, os, sys

d = sys.argv[1]
runs = {}
for f in sorted(glob.glob(os.path.join(d, 'results_*.json'))):
    for r in json.load(open(f)):
        runs.setdefault(r['take'], []).append(r)
secs = []
for take, rs in sorted(runs.items()):
    label = rs[0]['label']
    tags = [o['tag'] for r in rs for o in r['options']]
    order = sorted(tags, key=lambda t: hashlib.md5((take + t).encode()).hexdigest())
    letters = dict(zip('ABCDEF', order))
    cells = []
    for L, tag in letters.items():
        code = open(os.path.join(d, f'{take}_{tag}.strudel')).read()
        cells.append(f'<div class="opt"><div class="lbl">Option {L}</div><audio controls preload="none" src="{take}_{tag}.wav"></audio>'
                     f'<details><summary>code</summary><pre>{html.escape(code)}</pre></details></div>')
    r0 = rs[0]
    secs.append(f'''<section data-id="{take}" data-map='{json.dumps(letters)}'>
<h2>{html.escape(take)}: “{html.escape(label)}” <span class="mut">({r0['kind']}, {r0['bars']} bar{'s' if r0['bars'] != 1 else ''} at {r0['bpm']} BPM, {r0['n_events']} {r0['kind']})</span></h2>
<div class="grid"><div class="opt"><div class="lbl">Your recording</div><audio controls preload="none" src="{take}_target.wav"></audio></div>{''.join(cells)}</div>
<div class="rate"><span>Closest to what you meant:</span>{''.join(f'<label><input type="radio" name="p_{take}" value="{L}" data-k="pick"> {L}</label>' for L in letters)}
<label><input type="radio" name="p_{take}" value="none" data-k="pick"> none</label>
<label>How good? <select data-k="like"><option></option>{''.join(f'<option>{i}</option>' for i in range(1, 6))}</select></label>
<label>Notes/rhythm right? <select data-k="transcription"><option></option><option>yes</option><option>mostly</option><option>no</option></select></label>
<label>Note <input data-k="note" size="34"></label></div></section>''')

page = f'''<!doctype html><html><head><meta charset="utf-8"><title>Replicate lines: pick</title><meta name="viewport" content="width=device-width, initial-scale=1">
<style>:root{{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#e2e0da;--card:#fff}}@media (prefers-color-scheme: dark){{:root{{--bg:#151514;--fg:#ecebe7;--mut:#a3a19b;--line:#33322f;--card:#1e1e1c}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;max-width:1150px;margin:0 auto;padding:16px}}section{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:12px 0}}
h2{{font-size:16px;margin:2px 0 8px}}.mut{{color:var(--mut);font-weight:normal;font-size:13px}}.lbl{{color:var(--mut);font-size:13px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}}audio{{width:100%}}
pre{{white-space:pre-wrap;font-size:11px;background:var(--bg);padding:6px;border-radius:6px}}.rate{{display:flex;flex-wrap:wrap;gap:12px;margin-top:8px;font-size:13px;align-items:center}}button{{font:inherit;padding:6px 12px}}</style></head><body>
<h1>Your imitations → synth lines</h1>
<p>Each take has <b>six options</b> (A–F, shuffled): three made without your voice calibration and three with it. You don't know which is
which. Pick the one closest to what you meant, rate it, and tell me whether the <b>notes and rhythm</b> came out right (that's the
transcription, separate from the sound). Picks stay in this browser; copy them at the end.</p>
{''.join(secs)}<p><button id="copy">Copy my picks</button> <span id="msg"></span></p>
<script>const KEY='auralize-lines-'+location.pathname;let st={{}};try{{st=JSON.parse(localStorage.getItem(KEY)||'{{}}')}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(KEY,JSON.stringify(st))}}catch(e){{}}}};
document.querySelectorAll('section').forEach(s=>{{const id=s.dataset.id,map=JSON.parse(s.dataset.map);s.querySelectorAll('[data-k]').forEach(el=>{{const k=el.dataset.k;
if(el.type==='radio'){{if(st[id]&&st[id].pick===el.value)el.checked=true;el.addEventListener('change',()=>{{st[id]=st[id]||{{}};st[id].pick=el.value;st[id].tag=map[el.value]||'none';save();}});}}
else{{if(st[id]&&st[id][k]!=null)el.value=st[id][k];el.addEventListener('change',()=>{{st[id]=st[id]||{{}};st[id][k]=el.value;save();}});}}}});}});
document.getElementById('copy').onclick=async()=>{{const t=JSON.stringify(st,null,1);try{{await navigator.clipboard.writeText(t);document.getElementById('msg').textContent='copied';}}catch(e){{prompt('Copy:',t)}}}};</script></body></html>'''
open(os.path.join(d, 'pick.html'), 'w').write(page)
print(os.path.join(d, 'pick.html'))
