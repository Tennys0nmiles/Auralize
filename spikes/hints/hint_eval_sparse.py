"""D15 with a SPARSE output format: the model lists only the constraints the hint states, as
{"constraints": [{"field": ..., "value": ...}, ...]} (empty list for vague hints), instead of filling every field of the
dense schema (where Granite-3.3-2B set fields the hint never implied 86 % of the time). Same 50 hints and scoring as
hint_eval.py (the list is converted back to the dense form, unset fields = defaults).
Usage: python hint_eval_sparse.py <model.gguf> [threads=6]   -> results/sparse_<model>.json"""
import json, os, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hint_eval as H

P = H.schema['properties']; E = P['effects']['properties']
choices = []
for f in ('route', 'role', 'register', 'wave', 'brightness', 'noisiness', 'attack', 'sustain', 'drum_kit'):
    if f in P: choices.append((f, [v for v in P[f]['enum'] if v not in ('any', 'none', 'auto')]))
for e in E: choices.append((e, [v for v in E[e]['enum'] if v != 'any']))
choices.append(('word', P['words']['items']['enum']))
choices.append(('family_include', P['families_include']['items']['enum']))
choices.append(('family_exclude', P['families_exclude']['items']['enum']))
SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['constraints'], 'properties': {'constraints': {
    'type': 'array', 'maxItems': 8, 'items': {'anyOf': [
        {'type': 'object', 'additionalProperties': False, 'required': ['field', 'value'],
         'properties': {'field': {'const': f}, 'value': {'enum': vals}}} for f, vals in choices]}}}}
EFFECTS = list(E)
SYSTEM = H.SYSTEM.split('Rules:')[0] + """Output: a JSON object {"constraints": [...]} listing ONLY what the hint states or clearly implies, one
{"field", "value"} pair per constraint. Most hints give 1-3 constraints; vague hints ("something cool") give an empty list.
Never add a constraint the hint does not support. If the hint contradicts itself on a field, leave that field out.
Effects (crush = bit depth reduction, distort = distortion, room = reverb, delay = echo, vibrato = pitch wobble): value
"off" only if the hint explicitly asks for none ("dry", "no reverb"), else light/heavy.
""" + 'Fields:' + H.SYSTEM.split('Fields:')[1].replace('- words: timbre words', '- word (one pair per word, at most 4): timbre words').replace(
    '- families_include / families_exclude:', '- family_include / family_exclude (one pair each):')


def to_dense(c):
    d = dict(H.DEFAULTS); d['effects'] = {e: 'any' for e in EFFECTS}; d['words'] = []; d['families_include'] = []; d['families_exclude'] = []
    for it in c.get('constraints', []):
        f, v = it.get('field'), it.get('value')
        if f in EFFECTS: d['effects'][f] = v
        elif f == 'word': d['words'].append(v)
        elif f == 'family_include': d['families_include'].append(v)
        elif f == 'family_exclude': d['families_exclude'].append(v)
        elif f in d: d[f] = v
    return d


def ask(port, hint):
    body = dict(messages=[{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': f'Hint: "{hint}" /no_think'}],
                temperature=0, max_tokens=300, cache_prompt=True,
                response_format={'type': 'json_schema', 'json_schema': {'name': 'constraints', 'schema': SCHEMA}},
                chat_template_kwargs={'enable_thinking': False})
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    t = time.time(); r = json.load(urllib.request.urlopen(req, timeout=600))
    return json.loads(r['choices'][0]['message']['content']), time.time() - t


def main(model, threads=6):
    port = 8092
    proc = subprocess.Popen(['nice', '-n', '10', H.SERVER, '-m', model, '--port', str(port), '-t', str(threads), '-c', '4096', '--no-webui'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        t0 = time.time()
        while True:
            try: urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2); break
            except Exception:
                if time.time() - t0 > 240: raise RuntimeError('server did not start')
                time.sleep(1)
        load_s = time.time() - t0
        ask(port, 'warm up')
        rows, tok, tn, tfp, tm, lat = [], 0, 0, 0, 0, []
        for item in H.evalset:
            try: raw, dt = ask(port, item['hint'])
            except Exception as ex: raw, dt = {}, 0.0; print('error', item['hint'], ex)
            c = to_dense(raw); ok, n, fp, m = H.score(c, item['expect'])
            tok += ok; tn += n; tfp += fp; tm += m; lat.append(dt)
            rows.append(dict(hint=item['hint'], expect=item['expect'], raw=raw, ok=ok, n=n, fp=fp, s=round(dt, 2)))
        s = dict(model=os.path.basename(model), format='sparse', size_gb=round(os.path.getsize(model) / 1e9, 2), threads=threads, load_s=round(load_s, 1),
                 field_acc=round(tok / max(1, tn), 3), false_constraint_rate=round(tfp / max(1, tm), 3),
                 exact_hints=sum(1 for r in rows if r['ok'] == r['n'] and r['fp'] == 0), latency_median_s=round(sorted(lat)[len(lat) // 2], 2),
                 latency_max_s=round(max(lat), 2))
        json.dump(dict(summary=s, rows=rows), open(f'{os.path.dirname(os.path.abspath(__file__))}/results/sparse_{os.path.basename(model)}.json', 'w'), indent=1)
        print(json.dumps(s), flush=True)
    finally:
        proc.terminate(); proc.wait()


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
