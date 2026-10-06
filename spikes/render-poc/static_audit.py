"""Which synth settings make the 'static / buzz across all notes' the owner hears? (owner review, 2026-10-05)
For each Replicate option: harmonic-to-noise ratio of the render during notes (energy at the note's harmonics vs
between them), then the same with one feature switched off at a time (FM, noise layers, osc noise, vibrato, effects,
pitch envelope, filter envelope). The HNR gain from switching a feature off = how much static that feature adds.
Usage: python static_audit.py <replicate_lines out dir> [more dirs]"""
import json, re, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fastfit as F
from harm import hnr_track, note_lookup, SR



ABLATIONS = {
    'no FM': lambda c: re.sub(r'\.fm\([^)]*\)|\.fmh\([^)]*\)|\.fmdecay\([^)]*\)|\.fmsustain\([^)]*\)|\.fmattack\([^)]*\)', '', c),
    'no noise layers': lambda c: re.sub(r',\s*\n\)', '\n)', '\n'.join(l for l in c.split('\n') if not re.match(r'\s*s\("[^"]*(white|pink|brown)', l))),
    'no osc noise': lambda c: re.sub(r'\.noise\([^)]*\)', '', c),
    'no vibrato': lambda c: re.sub(r'\.vib\([^)]*\)|\.vibmod\([^)]*\)', '', c),
    'no fx': lambda c: re.sub(r'\.(distort|crush|room|size|delay|delaytime|delayfeedback|coarse)\([^)]*\)', '', c),
    'no pitch env': lambda c: re.sub(r'\.(penv|panchor|psustain|pattack|pdecay)\([^)]*\)', '', c),
    'no filter env': lambda c: re.sub(r'\.(lpenv|lpattack|lpdecay|lpsustain)\([^)]*\)', '', c),
}


if __name__ == '__main__':
    S = F.ScoreServer(k=2, sr=SR, nice=5)
    rows = []
    for d in sys.argv[1:]:
        for fn in sorted(os.listdir(d)):
            if not (fn.startswith('results_') and fn.endswith('.json')): continue
            for r in json.load(open(f'{d}/{fn}')):
                if r['kind'] != 'notes': continue
                look = note_lookup(r); cps = r['bpm'] / 240
                import soundfile as sf
                from scipy.signal import resample_poly
                x, _ = sf.read(f'{d}/{r["take"]}_target.wav'); th, tf = hnr_track(resample_poly(x, 1, 2), look, both=True); take_h, take_f = np.median(th), np.median(tf)
                for o in r['options']:
                    codes = [o['code']] + [fn_(o['code']) for fn_ in ABLATIONS.values()]
                    ys = S.render(codes, cps, 0.3, cycles=r['bars'])
                    bh, bf = hnr_track(ys[0], look, both=True); base, basef = (np.median(bh), np.median(bf)) if len(bh) else (np.nan, np.nan)
                    gains = {}
                    for (name, _), c, y in zip(ABLATIONS.items(), codes[1:], ys[1:]):
                        if c == o['code'] or not len(y): continue
                        gains[name] = round(float(np.median(hnr_track(y, look)) - base), 1)
                    rows.append(dict(dir=d, take=r['take'], tag=o['tag'], hnr=round(float(base), 1), take_hnr=round(float(take_h), 1), f0share=round(float(basef), 1), take_f0share=round(float(take_f), 1), gains=gains,
                                     fm=re.search(r'\.fm\(([0-9.]+)\)', o['code']).group(1) if '.fm(' in o['code'] else None,
                                     fmh=re.search(r'\.fmh\(([0-9.]+)\)', o['code']).group(1) if '.fmh(' in o['code'] else None))
                    g = ', '.join(f'{k} {v:+.1f}' for k, v in sorted(gains.items(), key=lambda kv: -kv[1]) if abs(v) >= 1)
                    print(f"{r['take']} {o['tag']:8s} HNR {base:5.1f} dB (take {take_h:5.1f})  f0 share {basef:5.1f} (take {take_f:5.1f})  fm {rows[-1]['fm']} fmh {rows[-1]['fmh']} | {g}", flush=True)
    S.close()
    json.dump(rows, open('/mnt/data/Auralize/renders/static_audit.json', 'w'), indent=1)
    agg = {}
    for r in rows:
        for k, v in r['gains'].items(): agg.setdefault(k, []).append(v)
    print('MEDIAN HNR', np.median([r['hnr'] for r in rows]), 'take', np.median([r['take_hnr'] for r in rows]),
          '| f0 share', np.median([r['f0share'] for r in rows]), 'take', np.median([r['take_f0share'] for r in rows]))
    for k, v in sorted(agg.items(), key=lambda kv: -np.mean(kv[1])):
        print(f'  switching off {k:16s}: mean HNR gain {np.mean(v):+.1f} dB, > 3 dB in {sum(1 for x in v if x > 3)}/{len(v)} options')
