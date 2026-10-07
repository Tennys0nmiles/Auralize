#!/usr/bin/env python3
"""How much does each "needs more / needs less" word change the sound when it edits the code directly (adjust.quick:
instrument layers, drums, Audio layers, any layer without a refit)? Every word in both directions on a few layer codes,
rendered and measured with bench_words' measures. Owner, 2026-10-06: "I dont hear much difference from the adjust
buttons, make them do more".

  MEM=3G scripts/capped.sh /mnt/data/Auralize/venv/bin/python apps/lab/bench_quick.py [OUT.json]
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, '/mnt/data/Auralize/ext/render-poc')
import adjust as ADJ, bench_words as BW   # noqa: E402

LAB = os.environ.get('AURALIZE_LAB_READ', '/mnt/data/Auralize/lab')
PAT = '<[d4@4 d#4@4 a#4@4 g#4@4] [f#4@4 f4@4 f#4@3 g#4@4 f4]>'
CODES = {
    'tremolo strings': f'setcps(90.0/60/4)\nnote("{PAT}").s("gm_tremolo_strings").n(2)',
    'piano': f'setcps(90.0/60/4)\nnote("{PAT}").s("gm_piano").n(1)',
    'synth (my sound)': json.load(open(f'{LAB}/takes/20261006-023412-replicate.json'))['options'][0]['code'],
    'drums': 'setcps(90.0/60/4)\ns("<[bd ~ hh ~ sd ~ hh hh bd bd hh ~ sd ~ hh ~] [bd ~ hh ~ sd ~ hh bd ~ bd hh ~ sd ~ hh hh]>").room(0.35)',
}
# how each word's measure is reported: relative (%) or absolute difference
REL = {'bright', 'warm', 'buzz', 'punch'}


def change(w, a, b):
    if w in REL: return 100 * (b - a) / (abs(a) + 1e-9)
    return b - a


def main(out):
    import fastfit as F
    S = F.ScoreServer(k=2, sr=48000, nice=5)
    S.samples('http://localhost:7357/samples/uzu-drumkit/strudel.local.json')
    res = []
    try:
        for name, code in CODES.items():
            base = S.render([code], 90 / 240, 1.0, cycles=2)[0]
            for w in ADJ.WORD_KEYS:
                for d in (1, -1):
                    c2, did = ADJ.quick(code, {w: d})
                    if c2 == code:
                        res.append(dict(layer=name, word=w, dir=d, changed=False)); continue
                    y = S.render([c2], 90 / 240, 1.0, cycles=2)[0]
                    ma, mb = BW.MEASURE[w](base), BW.MEASURE[w](y) if len(y) else float('nan')
                    res.append(dict(layer=name, word=w, dir=d, changed=True, m0=round(ma, 4), m1=round(mb, 4), delta=round(change(w, ma, mb), 2), code=c2))
                    print(f"{name:17s} {w:8s} {'more' if d > 0 else 'less'}: {ma:9.3f} -> {mb:9.3f}  ({res[-1]['delta']:+.1f}{'%' if w in REL else ''})", flush=True)
    finally:
        S.close()
    json.dump(res, open(out, 'w'), indent=1)
    lab = {w[0]: (w[2], w[3]) for w in ADJ.WORDS}
    print(f"\n{'word':22s}" + ''.join(f'{n[:16]:>18s}' for n in CODES))
    for w in ADJ.WORD_KEYS:
        for d in (1, -1):
            row = [r for r in res if r['word'] == w and r['dir'] == d]
            cells = [('—' if not r['changed'] else f"{r['delta'] * d:+.1f}{'%' if w in REL else ''}") for r in row]   # + = moved the asked way
            print(f"{lab[w][1] if d > 0 else lab[w][0]:22s}" + ''.join(f'{c:>18s}' for c in cells))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/bench_quick.json')
