"""Render the word-library candidates (words_vN.json) to WAV with the real superdough renderer and build a pick page.
Usage: python render_words.py words_v1.json /mnt/data/Auralize/renders/words_v1
"""
import html, json, os, sys
import numpy as np, soundfile as sf
sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import fastfit as F

spec = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
items = [(w, i, c.replace('{P}', spec['phrase'])) for w, cs in spec['words'].items() for i, c in enumerate(cs)]
S = F.ScoreServer(k=4, sr=48000, nice=10)
ys = S.render([c for _, _, c in items], 0.5, 1.5)
S.close()
for (w, i, c), y in zip(items, ys):
    pk = np.max(np.abs(y)) if len(y) else 0
    if pk == 0: print('SILENT/ERROR:', w, i, c)
    sf.write(f'{out}/{w}_{"ABC"[i]}.wav', (y / (pk + 1e-9) * 0.5).astype(np.float32), 48000)
secs = []
for w, cs in spec['words'].items():
    cells = ''.join(f'<div class="opt"><div class="lbl">{L}</div><audio controls preload="none" src="{w}_{L}.wav"></audio>'
                    f'<pre>{html.escape(c.replace("{P}", spec["phrase"]))}</pre></div>' for L, c in zip('ABC', cs))
    radios = ''.join(f'<label><input type="radio" name="p_{w}" value="{L}" data-k="pick"> {L}</label>' for L in 'ABC')
    secs.append(f'<section data-id="{w}"><h2>“{html.escape(w)}”</h2><div class="grid">{cells}</div><div class="rate"><span>Best fit for the word:</span>{radios}'
                f'<label><input type="radio" name="p_{w}" value="none" data-k="pick"> none</label><label>Note <input data-k="note" size="40"></label></div></section>')
page = f'''<!doctype html><html><head><meta charset="utf-8"><title>Timbre words</title><meta name="viewport" content="width=device-width, initial-scale=1">
<style>:root{{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#e2e0da;--card:#fff}}@media (prefers-color-scheme: dark){{:root{{--bg:#151514;--fg:#ecebe7;--mut:#a3a19b;--line:#33322f;--card:#1e1e1c}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:0 auto;padding:16px}}section{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:12px 0}}
h2{{font-size:17px;margin:2px 0 8px}}.lbl{{color:var(--mut);font-size:13px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}}audio{{width:100%}}
pre{{white-space:pre-wrap;font-size:11px;background:var(--bg);padding:6px;border-radius:6px}}.rate{{display:flex;flex-wrap:wrap;gap:12px;margin-top:8px;font-size:13px;align-items:center}}button{{font:inherit;padding:6px 12px}}</style></head><body>
<h1>Which sound fits the word?</h1><p>Each word has three Strudel patches playing the same phrase (C–E–G–C). Pick the one that best captures the word, or “none”, and add a note if the word means something else to you. Picks stay in this browser; copy them at the end.</p>
{"".join(secs)}<p><button id="copy">Copy my picks</button> <span id="msg"></span></p>
<script>const KEY='auralize-words-'+location.pathname;let st={{}};try{{st=JSON.parse(localStorage.getItem(KEY)||'{{}}')}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(KEY,JSON.stringify(st))}}catch(e){{}}}};
document.querySelectorAll('section').forEach(s=>{{const id=s.dataset.id;s.querySelectorAll('[data-k]').forEach(el=>{{const k=el.dataset.k;
if(el.type==='radio'){{if(st[id]&&st[id].pick===el.value)el.checked=true;el.addEventListener('change',()=>{{st[id]=st[id]||{{}};st[id].pick=el.value;save();}});}}
else{{if(st[id]&&st[id][k]!=null)el.value=st[id][k];el.addEventListener('change',()=>{{st[id]=st[id]||{{}};st[id][k]=el.value;save();}});}}}});}});
document.getElementById('copy').onclick=async()=>{{const t=JSON.stringify(st,null,1);try{{await navigator.clipboard.writeText(t);document.getElementById('msg').textContent='copied';}}catch(e){{prompt('Copy:',t)}}}};</script></body></html>'''
open(f'{out}/words.html', 'w').write(page)
print(f'{out}/words.html', len(items), 'renders')
