"""After setup on a new machine (SETUP.md): does everything the Lab needs work? Instruments, a Perform line on the
instrument sounds, the shipped instrument-matching baseline, a beat on the drum kit, and a Replicate (the synth fit).
Writes takes into the scratch Lab only.
Run against a scratch Lab on :8779 started WITHOUT AURALIZE_BASELINE= (README.md in this folder):
  data/venv/bin/python apps/lab/tests/setup_check.py <scratch lab dir>
"""
import json, os, sys, time, urllib.request
import numpy as np, soundfile as sf

B = 'http://127.0.0.1:8779'
LAB = sys.argv[1]
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fakemic')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from home import HOME  # noqa: E402


def call(path, raw=None):
    req = urllib.request.Request(B + path, data=raw, method='POST' if raw is not None else 'GET')
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read())


def analyze(mode, wav):
    time.sleep(1.1)   # take ids are second-resolution timestamps
    q = dict(mode=mode, bpm=90, bars=2, countin=1, latency_ms=200, profile=1, category='', picks='', studio=1, params='{}')
    t = time.time(); r = call('/api/analyze?' + '&'.join(f'{k}={v}' for k, v in q.items()), raw=open(f'{FAKE}/{wav}', 'rb').read())
    print(f'  ({mode}: {time.time() - t:.0f} s)', flush=True)
    return r


def sound(r):   # every rendered file of a result is there and not silent
    fs = [f'{LAB}/renders/{f}' for k, f in (r.get('files') or {}).items() if k != 'orig']
    return bool(fs) and all(os.path.exists(f) and np.abs(sf.read(f)[0]).max() > 0.01 for f in fs), len(fs)


ok = True
def check(name, cond, info=''):
    global ok
    ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, info, flush=True)


I = call('/api/instruments')
check('instrument list loaded (units/presets.json)', len(I.get('presets') or []) >= 100, len(I.get('presets') or []))
L = analyze('instrument', 'line.wav')
check('Perform line: notes found', len(L.get('notes') or []) >= 2, len(L.get('notes') or []))
check('...and instruments suggested', len(L.get('options') or []) >= 3, [o['name'] for o in L.get('options') or []][:5])
check('...rendered on the instrument sounds (soundfonts, renderer, browser)', *sound(L))
shipped = os.path.isdir(f'{HOME}/baseline/calib')
if shipped:
    check("the owner's shipped calibrations are the baseline", (L.get('baseline') or 0) > 0 and
          any(b[2] == 'base' for b in (L.get('boosts') or {}).values()), (L.get('baseline'), L.get('calibrated')))
else:
    print(f'SKIP the shipped baseline: no {HOME}/baseline/calib (setup/assets not unpacked here)')
R = analyze('rhythm', 'beat.wav')
check('beat: hits found', len(R.get('hits') or []) >= 4, len(R.get('hits') or []))
check('...rendered on the drum kit', *sound(R))
P = analyze('replicate', 'line.wav')
check('Replicate: fitted synth options', len(P.get('options') or []) >= 1 and all(o.get('code') for o in P['options']), len(P.get('options') or []))
check('...rendered', *sound(P))
print('INFO notes found by:', L.get('transcriber') or P.get('transcriber'), '| singing model installed:',
      os.path.exists(f'{HOME}/venv-some/bin/python'))
print('ALL PASS' if ok else 'SOME FAILED')
