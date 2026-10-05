"""Build a local listening page for a Step B run: target (voice) vs synth fit, the code, and ratings.
Usage: python make_listen.py /mnt/data/Auralize/renders/step_b_local  -> <dir>/listen.html (open in a browser)
Ratings are kept in the page (localStorage) and can be copied as JSON with one button.
"""
import html, json, os, sys

d = sys.argv[1]
R = json.load(open(os.path.join(d, 'results.json')))
s2 = sys.argv[2] if len(sys.argv) > 2 else '/mnt/data/Auralize/renders/cmaes'
cmp_label = sys.argv[3] if len(sys.argv) > 3 else 'Session-2 literal fit (old loss)'
rows = []
for r in R:
    n = r['target']
    code = open(os.path.join(d, f'{n}_fit.strudel')).read()
    old = os.path.join(s2, f'{n}_fit.wav')
    parts = ', '.join(f'{k} {v:.2f}' for k, v in (r.get('parts48') or {}).items())
    rows.append(f'''
<section data-id="{n}">
  <h2>{html.escape(n)}</h2>
  <div class="grid">
    <div><div class="lbl">Your voice (target)</div><audio controls preload="none" src="{n}_target.wav"></audio></div>
    <div><div class="lbl">Synth fit (Step B, {html.escape(r['winner'])})</div><audio controls preload="none" src="{n}_fit.wav"></audio></div>
    {f'<div><div class="lbl">{html.escape(cmp_label)}</div><audio controls preload="none" src="file://{old}"></audio></div>' if os.path.exists(old) else ''}
  </div>
  <details><summary>Strudel code &middot; loss {r['loss48']:.3f} &middot; {r['renders']} renders in {r['wall_s']:.1f} s</summary><pre>{html.escape(code)}</pre><p class="parts">{html.escape(parts)}</p></details>
  <div class="rate">
    <label title="1 = no relation · 3 = right idea, details off · 5 = clearly the sound being imitated">Could the voice be imitating this synth? (1 no relation … 5 clearly) <select data-k="like"><option></option>{''.join(f'<option>{i}</option>' for i in range(1, 6))}</select></label>
    <label>Better than the comparison? <select data-k="ab"><option></option><option>new</option><option>same</option><option>old</option></select></label>
    <label>Note <input data-k="note" size="40"></label>
  </div>
</section>''')

page = f'''<!doctype html><html><head><meta charset="utf-8"><title>Replicate listening test</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#e2e0da;--card:#fff}}
@media (prefers-color-scheme: dark){{:root{{--bg:#151514;--fg:#ecebe7;--mut:#a3a19b;--line:#33322f;--card:#1e1e1c}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;max-width:980px;margin:0 auto;padding:16px}}
section{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:14px 0}}
h1{{font-size:22px}} h2{{font-size:16px;margin:4px 0 8px}} .lbl{{color:var(--mut);font-size:13px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px}} audio{{width:100%}}
pre{{white-space:pre-wrap;font-size:12px;background:var(--bg);padding:8px;border-radius:6px;overflow-x:auto}}
.parts{{color:var(--mut);font-size:12px}} .rate{{display:flex;flex-wrap:wrap;gap:14px;margin-top:8px;font-size:13px}}
button{{font:inherit;padding:6px 12px}}
</style></head><body>
<h1>Replicate: does the synth sound like what you were imitating?</h1>
<p>Each row: a recorded voice, the synth code Auralize found for it (Step B), and the old session-2 fit, which tried to copy the voice itself.
The goal is <b>not</b> a synth that sounds like a voice. It's the synth sound the person was imitating: the same pitch movement,
loudness shape (attack, decay), brightness and noisiness, but clearly a synth.</p>
<p><b>Rating:</b> "Could the voice be imitating this synth?" 1 = no relation · 3 = right idea, details off · 5 = clearly the sound being imitated.
"Better than the old fit?" asks which of the two is the more plausible thing being imitated. Ratings stay in this browser; press the button at the end to copy them.</p>
{''.join(rows)}
<p><button id="copy">Copy my ratings</button> <span id="msg"></span></p>
<script>
const KEY='auralize-listen-'+location.pathname;
let st={{}}; try{{st=JSON.parse(localStorage.getItem(KEY)||'{{}}')}}catch(e){{}}
document.querySelectorAll('section').forEach(s=>{{const id=s.dataset.id;s.querySelectorAll('[data-k]').forEach(el=>{{
  const k=el.dataset.k; if(st[id]&&st[id][k]!=null) el.value=st[id][k];
  el.addEventListener('change',()=>{{st[id]=st[id]||{{}};st[id][k]=el.value;try{{localStorage.setItem(KEY,JSON.stringify(st))}}catch(e){{}}}});}})}});
document.getElementById('copy').onclick=async()=>{{const t=JSON.stringify(st,null,1);
  try{{await navigator.clipboard.writeText(t);document.getElementById('msg').textContent='copied';}}catch(e){{prompt('Copy:',t)}}}};
</script></body></html>'''
open(os.path.join(d, 'listen.html'), 'w').write(page)
print(os.path.join(d, 'listen.html'))
