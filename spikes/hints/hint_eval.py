"""D15: which small local LLM parses text hints into the constraint schema? (L15: always an LLM, never a keyword table)
Runs llama-server (CPU) per model with grammar-constrained JSON (response_format json_schema), asks each of the 50 hints,
scores: accuracy on the fields each hint implies, false constraints on fields it doesn't imply, latency.
Usage: python hint_eval.py <model.gguf> [threads=6]   -> results/<model>.json
"""
import json, os, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = '/mnt/data/Auralize/ext/llama/llama-b11413/llama-server'
schema = json.load(open(f'{HERE}/schema.json'))
evalset = json.load(open(f'{HERE}/hints_eval.json'))
lib = json.load(open(f'{HERE}/../descriptors/library.json'))['words']
WORDS = {
    'buzzy': 'raw, saw-like buzz', 'clear': 'pure, clean tone', 'warm': 'soft, rounded, low-passed', 'bright': 'lots of high frequencies',
    'dark': 'muffled, few highs', 'airy': 'light, spacious, ethereal like a breeze (NOT breathy or noisy)', 'metallic': 'inharmonic, clangy, bell-metal',
    'hollow': 'odd-harmonic, square/clarinet-like', 'gritty': 'rough, distorted or bit-crushed', 'smooth': 'soft attack, no harshness',
    'plucky': 'sharp attack, quick decay', 'punchy': 'strong sharp attack, short and tight', 'wobbly': 'pitch or filter wobble',
    'glassy': 'sharp tinkling like flicking a glass', 'fat': 'thick, layered, detuned or with an octave below', 'thin': 'weak lows, high-passed',
    'lo-fi': 'bit-crushed, degraded, retro/8-bit', 'spacey': 'big reverb/echo, cosmic',
}
DEFAULTS = dict(route='auto', role='none', register='any', wave='any', brightness='any', noisiness='any', attack='any', sustain='any', drum_kit='any')
SYSTEM = f"""You turn a musician's short text hint about a sound into constraints for a synth/instrument search in the Strudel live-coding language.
The audio recording decides timing, notes and exact values; your constraints only NARROW the search. Output JSON matching the schema.

Rules:
- Set a field ONLY if the hint clearly implies it. Otherwise use the default: route "auto", role "none", register/wave/brightness/noisiness/attack/sustain/drum_kit "any", every effect "any", lists empty [].
- Never invent constraints the hint does not support. Vague hints ("something cool") give all defaults.
- If the hint contradicts itself on a field, leave that field at its default.
- "off" means the hint explicitly asks for none of that effect ("dry", "no reverb", "no effects").

Fields:
- route: "drums" for drum/percussion takes (kick, snare, hats, "bass drum" is a drum), "melody" for pitched parts, "sound" for one-off sound effects.
- role: bass, lead, pad, pluck, keys, chords, arp, drums, fx.
- register: low / mid / high.  wave: sine, triangle, saw, square, noise (only if named or clearly implied, e.g. "supersaw" -> saw, "8-bit" -> square, "sub" -> sine).
- words: timbre words from this library (use only these): {json.dumps(WORDS)}
- brightness: dark/neutral/bright. noisiness: clean/some/noisy. attack: soft/medium/sharp. sustain: short/medium/long.
- effects (crush = bit depth reduction, distort = distortion, room = reverb, delay = echo, vibrato = pitch wobble): each off/any/light/heavy.
- families_include / families_exclude: GM instrument families: piano (incl. electric piano/Rhodes), chromatic perc (bells, marimba, vibraphone, celesta, glockenspiel), organ, guitar, bass, strings (violin, cello, pizzicato), ensemble (choir, string section), brass, reed (sax, clarinet, oboe, bassoon), pipe (flute, recorder, whistle), synth lead, synth pad, synth fx, ethnic, percussive, sound fx; plus "synth" (any synth family) and "acoustic" (exclude only).
- drum_kit: 808, 909, acoustic, lofi.
"""


def ask(port, hint):
    body = dict(messages=[{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': f'Hint: "{hint}" /no_think'}],
                temperature=0, max_tokens=400, response_format={'type': 'json_schema', 'json_schema': {'name': 'constraints', 'schema': schema}},
                chat_template_kwargs={'enable_thinking': False})
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=600))
    txt = r['choices'][0]['message']['content']
    return json.loads(txt), time.time() - t, r.get('usage', {})


def get(c, key):
    if key.startswith('effects.'):
        return c.get('effects', {}).get(key.split('.')[1], 'any')
    return c.get(key)


def score(c, exp):
    ok, n = 0.0, 0
    for k, v in exp.items():
        n += 1; p = get(c, k)
        if isinstance(v, list):
            ok += 1.0 if set(v) <= set(p or []) else (0.5 if set(v) & set(p or []) else 0.0)
        elif k.startswith('effects.') and v in ('light', 'heavy'):
            ok += 1.0 if p == v else (0.5 if p in ('light', 'heavy') else 0.0)
        else:
            ok += 1.0 if p == v else 0.0
    # false constraints: fields the hint does not imply but the model set
    fp, m = 0, 0
    for k, d in DEFAULTS.items():
        if k in exp: continue
        m += 1; fp += c.get(k, d) != d
    for e in ['crush', 'distort', 'room', 'delay', 'vibrato']:
        if f'effects.{e}' in exp: continue
        m += 1; fp += c.get('effects', {}).get(e, 'any') != 'any'
    for k in ['words', 'families_include', 'families_exclude']:
        if k in exp: continue
        m += 1; fp += bool(c.get(k))
    return ok, n, fp, m


def main(model, threads=6):
    port = 8091
    proc = subprocess.Popen(['nice', '-n', '10', SERVER, '-m', model, '--port', str(port), '-t', str(threads), '-c', '4096', '--no-webui'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        t0 = time.time()
        while True:
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2); break
            except Exception:
                if time.time() - t0 > 180: raise RuntimeError('server did not start')
                time.sleep(1)
        load_s = time.time() - t0
        rows, tot_ok, tot_n, tot_fp, tot_m, lat = [], 0, 0, 0, 0, []
        ask(port, 'warm up')
        for item in evalset:
            try:
                c, dt, usage = ask(port, item['hint'])
            except Exception as ex:
                c, dt, usage = {}, 0.0, {}
                print('error', item['hint'], ex)
            ok, n, fp, m = score(c, item['expect'])
            tot_ok += ok; tot_n += n; tot_fp += fp; tot_m += m; lat.append(dt)
            rows.append(dict(hint=item['hint'], expect=item['expect'], got=c, ok=ok, n=n, fp=fp, s=round(dt, 2)))
        summary = dict(model=os.path.basename(model), size_gb=round(os.path.getsize(model) / 1e9, 2), threads=threads, load_s=round(load_s, 1),
                       field_acc=round(tot_ok / max(1, tot_n), 3), false_constraint_rate=round(tot_fp / max(1, tot_m), 3),
                       exact_hints=sum(1 for r in rows if r['ok'] == r['n'] and r['fp'] == 0), latency_median_s=round(sorted(lat)[len(lat) // 2], 2),
                       latency_max_s=round(max(lat), 2))
        os.makedirs(f'{HERE}/results', exist_ok=True)
        json.dump(dict(summary=summary, rows=rows), open(f'{HERE}/results/{os.path.basename(model)}.json', 'w'), indent=1)
        print(json.dumps(summary))
    finally:
        proc.terminate(); proc.wait()


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
