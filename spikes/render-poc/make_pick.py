"""Blind 3-option pick page for a Step B run with options (step_b.py NOPT=3).
Usage: python make_pick.py <run dir>  -> <run dir>/pick.html
For each sound: the voice, options A/B/C (shuffled per sound, deterministic), "which is closest to what the
voice was imitating?", a 1-5 rating of the pick and a note. "Copy my picks" exports JSON with the option
tags (opt1 = the default/best-scoring patch), so the picks can train the preference model.
"""
import hashlib, html, json, os, sys

d = sys.argv[1]
R = json.load(open(os.path.join(d, 'results.json')))
secs = []
for r in R:
    n = r['target']
    opts = [o['tag'] for o in r['options']]
    order = sorted(opts, key=lambda t: hashlib.md5((n + t).encode()).hexdigest())
    letters = dict(zip('ABC', order))
    cells = []
    for L, tag in letters.items():
        o = next(x for x in r['options'] if x['tag'] == tag)
        code = open(os.path.join(d, f'{n}_{tag}_fit.strudel')).read()
        cells.append(f'''<div class="opt"><div class="lbl">Option {L}</div><audio controls preload="none" src="{n}_{tag}_fit.wav"></audio>
<details><summary>code</summary><pre>{html.escape(code)}</pre></details></div>''')
    secs.append(f'''
<section data-id="{n}" data-map='{json.dumps(letters)}'>
  <h2>{html.escape(n)}</h2>
  <div class="grid"><div class="opt"><div class="lbl">Voice (target)</div><audio controls preload="none" src="{n}_target.wav"></audio></div>{''.join(cells)}</div>
  <div class="rate">
    <span>Closest to what the voice was imitating:</span>
    {''.join(f'<label><input type="radio" name="p_{n}" value="{L}" data-k="pick"> {L}</label>' for L in 'ABC')}
    <label><input type="radio" name="p_{n}" value="none" data-k="pick"> none</label>
    <label>How good is your pick? <select data-k="like"><option></option>{''.join(f'<option>{i}</option>' for i in range(1, 6))}</select></label>
    <label>Note <input data-k="note" size="36"></label>
  </div>
</section>''')

page = f'''<!doctype html><html><head><meta charset="utf-8"><title>Replicate: pick one of three</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#e2e0da;--card:#fff}}
@media (prefers-color-scheme: dark){{:root{{--bg:#151514;--fg:#ecebe7;--mut:#a3a19b;--line:#33322f;--card:#1e1e1c}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:0 auto;padding:16px}}
section{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:14px 0}}
h1{{font-size:22px}} h2{{font-size:16px;margin:4px 0 8px}} .lbl{{color:var(--mut);font-size:13px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}} audio{{width:100%}}
pre{{white-space:pre-wrap;font-size:11px;background:var(--bg);padding:6px;border-radius:6px;overflow-x:auto}}
.rate{{display:flex;flex-wrap:wrap;gap:12px;margin-top:8px;font-size:13px;align-items:center}} button{{font:inherit;padding:6px 12px}}
</style></head><body>
<h1>Pick the synth the voice was imitating</h1>
<p>Each sound now gets <b>three different synth options</b> (A/B/C, shuffled). Pick the one closest to what the voice was going for,
or "none". Your picks are the first training data for learning what <i>you</i> mean (e.g. thud vs click, smooth vs gritty).
Notes are welcome. Picks stay in this browser; press the button at the end to copy them.</p>
{''.join(secs)}
<p><button id="copy">Copy my picks</button> <span id="msg"></span></p>
<script>
const KEY='auralize-pick-'+location.pathname;
let st={{}}; try{{st=JSON.parse(localStorage.getItem(KEY)||'{{}}')}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(KEY,JSON.stringify(st))}}catch(e){{}}}};
document.querySelectorAll('section').forEach(s=>{{const id=s.dataset.id, map=JSON.parse(s.dataset.map);
  s.querySelectorAll('[data-k]').forEach(el=>{{const k=el.dataset.k;
    if(el.type==='radio'){{ if(st[id]&&st[id].pick===el.value) el.checked=true;
      el.addEventListener('change',()=>{{st[id]=st[id]||{{}};st[id].pick=el.value;st[id].tag=map[el.value]||'none';save();}}); }}
    else {{ if(st[id]&&st[id][k]!=null) el.value=st[id][k];
      el.addEventListener('change',()=>{{st[id]=st[id]||{{}};st[id][k]=el.value;save();}}); }} }}); }});
document.getElementById('copy').onclick=async()=>{{const t=JSON.stringify(st,null,1);
  try{{await navigator.clipboard.writeText(t);document.getElementById('msg').textContent='copied';}}catch(e){{prompt('Copy:',t)}}}};
</script></body></html>'''
open(os.path.join(d, 'pick.html'), 'w').write(page)
print(os.path.join(d, 'pick.html'))
