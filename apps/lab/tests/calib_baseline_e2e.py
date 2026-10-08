"""The owner's Calibrate imitations as every other profile's instrument-matching baseline (2026-10-07): a guest gets
them at the baseline weight, the owner counts them as their own, a guest pick overrides and makes the baseline step
aside, guest learning and reset never touch the owner's calib/. Writes a fake owner calibration into the scratch Lab.
15 checks.
Run against a scratch Lab on :8779 (see README.md in this folder), never the owner's data:
  /mnt/data/Auralize/venv/bin/python apps/lab/tests/calib_baseline_e2e.py <scratch lab dir>
"""
import json, os, sys, time, urllib.request, hashlib, shutil

B = 'http://127.0.0.1:8779'
LAB = sys.argv[1]
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fakemic')


def call(path, body=None, raw=None, p='guest'):
    url = B + path + (('&' if '?' in path else '?') + 'p=' + p if p != 'me' else '')
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method='POST' if data is not None else 'GET')
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


def analyze(p='guest', **kw):
    time.sleep(1.1)   # take ids are second-resolution timestamps
    q = dict(mode='instrument', bpm=90, bars=2, countin=1, latency_ms=200, profile=1, category='', picks='', studio=1, params='{}', **kw)
    return call('/api/analyze?' + '&'.join(f'{k}={v}' for k, v in q.items()), raw=open(f'{FAKE}/line.wav', 'rb').read(), p=p)


def owner_calib_digest():
    d = f'{LAB}/calib'
    return {f: hashlib.md5(open(f'{d}/{f}', 'rb').read()).hexdigest() for f in sorted(os.listdir(d))} if os.path.isdir(d) else {}


def guest_calib():
    d = f'{LAB}/profiles/guest/calib'
    return sorted(f[:-5] for f in os.listdir(d)) if os.path.isdir(d) else []


ok = True
def check(name, cond, info=''):
    global ok
    ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, info, flush=True)


shutil.rmtree(f'{LAB}/calib', ignore_errors=True)
call('/api/profile', {'action': 'reset'})
A = analyze()
check('no calibrations anywhere: no boosts', not A.get('boosts'), A.get('boosts'))
names = [o['name'] for o in A['options']]
# the owner "calibrates" an instrument the take is NOT already suggesting with exactly this sound
r = call('/api/instruments', p='me'); allp = [x['name'] for x in r['presets'] if x['category'] == 'Woodwind' and x['name'] not in names]
OWN = allp[0]
os.makedirs(f'{LAB}/calib', exist_ok=True)
json.dump(dict(name=OWN, label=OWN, category='Woodwind', notes=[60, 62, 64], units=A['units'], file='x.wav', latency_ms=200),
          open(f'{LAB}/calib/{OWN}.json', 'w'))
before = owner_calib_digest()
G = analyze()
b = (G.get('boosts') or {}).get(OWN)
check("guest with no examples: the owner's calibration boosts it, at the baseline weight", b and b[2] == 'base' and abs(b[0] - 0.75) < 0.01, b)
check('...and it is suggested, marked as the shared calibration (not "your")', any(o['name'] == OWN and o['how'] == 'calibration' for o in G['options']), [(o['name'], o['how']) for o in G['options']])
check('result counts the baseline presets', G.get('baseline') == 1 and G.get('calibrated') == 0, (G.get('baseline'), G.get('calibrated')))
Me = analyze(p='me')
bm = (Me.get('boosts') or {}).get(OWN)
check("owner's own profile: their calibration counts fully as their own", bm and bm[2] == 'own' and abs(bm[0] - 1) < 0.01, bm)
check('...marked "your calibration"', any(o['name'] == OWN and o['how'] == 'your calibration' for o in Me['options']))
# the guest picks something else for this sound: their own example wins, the baseline steps aside
P = next(o['name'] for o in G['options'] if o['name'] != OWN)
k = next(i for i, o in enumerate(G['options']) if o['name'] == P)
t = call('/api/track_add', {'id': G['id'], 'which': f'opt{k + 1}', 'auto_octave': True, 'pick': True})
H = analyze()   # settles the pick
check('the pick teaches the guest (their own folder only)', guest_calib() == [P], guest_calib())
bh = H.get('boosts') or {}
check("guest's own pick boosts its instrument", bh.get(P) and bh[P][2] == 'own' and bh[P][0] > 0.4, bh.get(P))
check("the owner's baseline steps aside where the guest's own examples know the sound", bh.get(OWN) and bh[OWN][0] < 0.01, bh.get(OWN))
check('...so the owner\'s instrument is no longer marked from calibration', not any(o['name'] == OWN and o['how'] != 'sound match' for o in H['options']), [(o['name'], o['how']) for o in H['options']])
rank = H['ranking']
check("guest's pick ranks above the owner's baseline instrument", P in rank and (OWN not in rank or rank.index(P) < rank.index(OWN)), rank[:6])
# the guest picks the owner's instrument itself: their example replaces the owner's for it
t = call('/api/track_add', {'id': H['id'], 'which': f"opt{next(i for i, o in enumerate(H['options']) if o['name'] == P) + 1}", 'auto_octave': True})
L = t['layer']
t = call('/api/layer_instrument', {'id': L, 'name': OWN})
call('/api/loop', {'action': 'new'})   # settles
check('guest taught the owner\'s instrument too', OWN in guest_calib(), guest_calib())
J = analyze()
bj = (J.get('boosts') or {}).get(OWN)
check("for that instrument the guest's own example replaces the owner's", bj and bj[2] == 'own', bj)
check("the owner's calibration files were never touched by the guest", owner_calib_digest() == before)
call('/api/profile', {'action': 'reset'})
check('guest reset: the owner\'s calibration is still there', owner_calib_digest() == before and os.path.exists(f'{LAB}/calib/{OWN}.json'))
print('ALL PASS' if ok else 'SOME FAILED')
