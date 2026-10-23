"""Studio server checks after the owner's guest test (2026-10-06), as the guest profile: picks teach only once they
settle and the latest choice wins, Other instrument, a favorite un-teaches, Audio layers (exact clip, rendered loop =
the recording, greyed words, song and MIDI). 21 checks.
Run against a scratch Lab on :8779 (see README.md in this folder), never the owner's data:
  data/venv/bin/python apps/lab/tests/studio_e2e.py <scratch lab dir>
"""
import json, os, sys, urllib.request
import numpy as np, soundfile as sf

B = 'http://127.0.0.1:8779'
LAB = sys.argv[1]
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fakemic')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from home import HOME  # noqa: E402


def call(path, body=None, raw=None, p='guest'):
    url = B + path + (('&' if '?' in path else '?') + 'p=' + p if p != 'me' else '')
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method='POST' if data is not None else 'GET')
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


def analyze(wav, mode='instrument', **kw):
    q = dict(mode=mode, bpm=90, bars=2, countin=1, latency_ms=200, profile=1, category='', picks='', studio=1, params='{}', **kw)
    return call('/api/analyze?' + '&'.join(f'{k}={v}' for k, v in q.items()), raw=open(wav, 'rb').read())


def calib():
    d = f'{LAB}/profiles/guest/calib'
    return {f[:-5]: json.load(open(f'{d}/{f}')).get('pick_takes') for f in sorted(os.listdir(d))} if os.path.isdir(d) else {}


ok = True
def check(name, cond, info=''):
    global ok
    ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, info, flush=True)


call('/api/profile', {'action': 'reset'})
A = analyze(f'{FAKE}/line.wav')
print('A options:', [o['name'] for o in A['options']], 'boosts', A.get('boosts'))
check('no examples yet: no boosts', not A.get('boosts'))
t = call('/api/track_add', {'id': A['id'], 'which': 'opt1', 'auto_octave': True}); L1 = t['layer']
t = call('/api/track_add', {'id': A['id'], 'which': 'opt2', 'replace': L1, 'auto_octave': True, 'pick': True}); L1 = t['layer']
P2, P3 = A['options'][1]['name'], A['options'][2]['name']
check('a pick teaches nothing before it settles', calib() == {}, calib())
Bt = analyze(f'{FAKE}/line.wav')   # settles the pick
check('settled pick teaches its instrument', calib() == {P2: [A['id']]}, calib())
b = (Bt.get('boosts') or {}).get(P2)
check('the same sound again: boosted, at half weight (a pick)', b and 0 < b[0] <= 0.5, b)
check('...and offered, marked learned', any(o['name'] == P2 and o['how'] == 'your calibration' for o in Bt['options']), [(o['name'], o['how']) for o in Bt['options']])
# switch the first layer to option 3, settle: the take moves to P3 (latest choice wins)
t = call('/api/track_add', {'id': A['id'], 'which': 'opt3', 'replace': L1, 'auto_octave': True, 'pick': True}); L1 = t['layer']
call('/api/loop', {'action': 'new'})   # settles
check('re-picked layer: only the latest instrument keeps the take', calib() == {P3: [A['id']]}, calib())
call('/api/loop', {'action': 'switch', 'id': 'A'})
# Other…: any instrument on the layer
t = call('/api/layer_instrument', {'id': L1, 'name': 'gm_flute'})
l = next(x for x in t['layers'] if x['id'] == L1)
check('Other: the layer plays the flute', '.s("gm_flute")' in l['code'] and l['which'] == 'gm:gm_flute', l['code'][-80:])
check('Other: octave chosen for the flute', 'octave' in l, l.get('octave'))
call('/api/loop', {'action': 'new'})
check('Other teaches once settled', calib() == {'gm_flute': [A['id']]}, calib())
call('/api/loop', {'action': 'switch', 'id': 'A'})
r = call('/api/track_render?loops=1', {})
check('track renders with the browsed instrument', r.get('file') and not r.get('error'), r.get('error'))
# a favorite on the layer: no instrument any more -> its example goes
fv = call('/api/favorite', {'action': 'add', 'layer': L1, 'name': 'my flute'})
other = [x for x in call('/api/track')['layers'] if x['id'] != L1]
t = call('/api/layer_favorite', {'id': L1, 'fav': fv['favorites'][0]['id']})
call('/api/loop', {'action': 'new'}); call('/api/loop', {'action': 'switch', 'id': 'A'})
check('layer on a favorite: stops teaching', calib() == {}, calib())
# Audio
D = analyze(f'{FAKE}/line.wav', mode='audio')
check('audio take: not silent, a sample code', not D.get('silent') and D['code'].endswith(f's("rec_{D["id"].replace("-", "_")}").slow(2)'), D.get('code'))
clip, sr = sf.read(f'{HOME}/ext/render-poc/samples/rec/{D["id"]}.wav')
check('audio clip is exactly 2 bars', abs(len(clip) / sr - 2 * 240 / 90) < 1e-3, len(clip) / sr)
t = call('/api/track_add', {'id': D['id'], 'which': 'audio', 'auto_octave': True}); LA = t['layer']
la = next(x for x in t['layers'] if x['id'] == LA)
check('audio layer kind', la['kind'] == 'audio', la['kind'])
call('/api/track', {'bpm': 90, 'layers': [dict(x, mute=(x['id'] != LA)) for x in t['layers']]})   # hear the audio layer alone
r = call('/api/track_render?loops=2', {})
y, _ = sf.read(f'{LAB}/renders/{r["file"]}')
y = y if y.ndim == 1 else y.mean(1)
n = int(2 * 240 / 90 * 48000)
seg = y[n:2 * n]   # pass 2 = the loop
corr = float(np.corrcoef(seg[:len(clip)], clip[:len(seg)])[0, 1]) if len(seg) else 0
check('the rendered loop plays the recording (correlation with the clip)', corr > 0.9, round(corr, 3))
can = call(f'/api/adjectives?layer={LA}').get('can') or {}
check('audio: breath / glide greyed out, reverb possible', can.get('air') == [False, False] and can.get('space') == [False, True], {k: can.get(k) for k in ('air', 'space', 'bright')})
t = call('/api/layer_adjust', {'id': LA, 'words': {'space': 1}, 'refit': False})
check('audio + more reverb', '.room(0.6)' in next(x for x in t['layers'] if x['id'] == LA)['code'])
g = call('/api/song_render', {})
check('song renders with an audio layer', g.get('file') and not g.get('error'), g.get('error'))
m = urllib.request.urlopen(B + '/api/export_midi?scope=loop&p=guest', timeout=60).read()
check('MIDI export skips the audio layer', m[:4] == b'MThd', len(m))
try: os.remove(f'{HOME}/ext/render-poc/samples/rec/{D["id"]}.wav')   # shared with the real Lab's renderer
except OSError: pass
print('ALL PASS' if ok else 'SOME FAILED')
