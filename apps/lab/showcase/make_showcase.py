#!/usr/bin/env python3
"""Showcase video of the Studio loop (owner, 2026-10-06: "a screen recording / time lapse that showcases the process").

For each layer, in the order it was made: the voice recording (with the loop so far quietly underneath, as heard
while overdubbing), a time-lapsed "thinking" step, what was done to it (other suggestion picked, "fit my sound",
octave, glide), then the loop so far playing. It ends with the whole loop at its final tempo and its Strudel code.
Everything comes from the saved track and takes. Nothing is re-analysed, and the Lab's data is only read.

  MEM=2G scripts/capped.sh /mnt/data/Auralize/venv/bin/python apps/lab/showcase/make_showcase.py [--out DIR] [--fps 30]

Heavy steps run one after the other inside the cap: one render page (the Lab's engine) for the audio, then one
headless page that draws showcase.html frame by frame into ffmpeg.
"""
import argparse, json, math, os, subprocess, sys, time
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = '/mnt/data/Auralize/ext/render-poc'
sys.path.insert(0, EXT)
LAB = os.environ.get('AURALIZE_LAB', '/mnt/data/Auralize/lab')
SR = 48000
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'


def load(tid):
    return json.load(open(f'{LAB}/takes/{tid}.json'))


def sound_label(r, which):
    if r['mode'] == 'rhythm': return 'drum kit'
    if r['mode'] == 'melody': return {'piano': 'piano', 'synth': 'plain synth'}.get(which, which)
    k = int(which[3:]) - 1 if which.startswith('opt') else 0
    o = r['options'][k]
    extra = ' · ' + ' · '.join((o.get('label') or '').split(' · ')[1:]) if o.get('adjusted_from') else ''   # adjusted with words
    if o.get('adjusted_from'): k = o['adjusted_from'] - 1; base = r['options'][k]
    else: base = o
    if r['mode'] == 'replicate': return f"my sound {LETTERS[k]}" + (' · legato' if base.get('articulation') else '') + extra
    return (base.get('label') or base.get('name') or f'option {k + 1}') + extra


def code_block(l):
    expr = '\n'.join(x for x in l['code'].split('\n') if not x.strip().startswith('setcps(')).strip()
    return f"  // {l.get('label') or l['name']}\n  ({expr}).postgain({float(l.get('gain', 1)):.2f})"


def track_code(layers, bpm):
    """As the Lab server's track_code: the tempo, then the audible layers stacked with their volumes."""
    lay = [l for l in layers if not l.get('mute')]
    if any(l.get('solo') for l in lay): lay = [l for l in lay if l.get('solo')]
    body = [code_block(l) for l in lay]
    return f'setcps({bpm}/60/4)\n' + ('stack(\n' + ',\n'.join(body) + '\n)' if body else 'silence')


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)


def level(x, target_db):
    return x * 10 ** ((target_db - rms_db(x)) / 20) if len(x) and np.any(x) else x


def peaks(x, n=480):
    b = np.array_split(np.abs(x), n)
    p = np.array([v.max() if len(v) else 0 for v in b])
    return [round(float(v), 3) for v in p / (p.max() + 1e-9)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=f"/mnt/data/Auralize/showcase/{time.strftime('%Y%m%d-%H%M%S')}")
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--final-s', type=float, default=10.0, help='how long the finished loop plays at the end')
    ap.add_argument('--stills', action='store_true', help='only write a PNG per segment (layout check), no video')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    track = json.load(open(f'{LAB}/track.json'))
    layers = [l for l in track['layers']]
    if not layers: sys.exit('the track is empty')
    bpm_final = float(track.get('bpm') or 90)

    # ---- what each layer went through
    info = []
    for i, l in enumerate(layers):
        takes = l.get('line_takes') or [l['take']]
        rec = load(takes[0]); fin = load(l['take']); kind = 'beat' if fin['mode'] == 'rhythm' else 'line'
        which = (l.get('which') or 'opt1').replace('_mix', '')
        first = sound_label(rec, 'kit' if rec['mode'] == 'rhythm' else 'piano' if rec['mode'] == 'melody' else 'opt1')
        picked = sound_label(fin, which) if fin['mode'] == 'instrument' and which != 'opt1' else None
        fit = fin['mode'] == 'replicate' and rec['mode'] in ('instrument', 'melody')
        octave = int(l.get('octave') or 0); glide = l.get('artic') if l.get('artic') in ('auto', 'always') and l.get('artic_ok') else None
        edits = ([f"{'+' if octave > 0 else ''}{octave} octave{'s' if abs(octave) > 1 else ''}"] if octave else []) + \
                ([{'auto': 'glide where I slid', 'always': 'always glide'}[glide]] if glide else [])
        notes = [dict(s0=n['s0'], s1=n['s1'], midi=n['midi'], slide=n.get('slide')) for n in fin.get('notes', []) if n.get('midi') is not None and n.get('s0') is not None]
        hits = [dict(step=h['step'], cls=h['cls'], vel=h.get('vel', 0.9)) for h in fin.get('hits', []) if h.get('step') is not None]
        bpm_rec = float(rec.get('bpm') or 90); bars = int(l.get('bars') or rec.get('bars') or 2)
        voice, vsr = sf.read(f"{LAB}/renders/{rec['files']['orig']}", always_2d=True); voice = voice.mean(1)
        take_s = bars * 240 / bpm_rec
        info.append(dict(label=l.get('label') or (('Drums' if kind == 'beat' else f'Line {i + 1}')), kind=kind, bars=bars, notes=notes, hits=hits,
                         sound_first=first, sound_picked=picked, sound_final=sound_label(fin, which), fit=fit, octave=octave, glide=glide,
                         edit_text=' · '.join(edits), think_s=max(1, round(float(rec.get('analysis_s', 2)) + float(rec.get('render_s', 0)))),
                         fit_s=round(float(fin.get('analysis_s', 30))) if fit else 0, take_s=take_s, bpm_rec=bpm_rec,
                         peaks=peaks(voice[:int(take_s * vsr)]), voice=voice, code_block=code_block(l)))
    bpm_rec = info[0]['bpm_rec']
    loop_bars = 1
    for l in layers: loop_bars = loop_bars * int(l.get('bars') or 1) // math.gcd(loop_bars, int(l.get('bars') or 1))

    # ---- audio: each stage of the loop, rendered by the Lab's engine (one page)
    import fastfit as F
    S = F.ScoreServer(k=1, sr=SR, nice=5)
    S.samples('http://localhost:7357/samples/uzu-drumkit/strudel.local.json')
    def loop_audio(lay, bpm, passes):
        L = loop_bars * 240 / bpm
        y = S.render([track_code(lay, bpm)], bpm / 240, 0.5, cycles=loop_bars * (passes + 1))[0]   # pass 1 gives the tails
        y = np.pad(y, (0, max(0, int((passes + 1) * L * SR) - len(y))))
        return y[int(L * SR):int((passes + 1) * L * SR)]
    stage = [loop_audio(layers[:i + 1], bpm_rec, 1) for i in range(len(layers))]
    L_final = loop_bars * 240 / bpm_final; n_final = max(2, round(a.final_s / L_final))
    final = loop_audio(layers, bpm_final, n_final + int(np.ceil(2.6 / L_final)))   # + passes that fade out under the outro
    S.close()
    ref = rms_db(stage[-1])   # one loudness for every loop stage: layers add up as they did in the Studio
    gain_loop = 10 ** ((-17 - ref) / 20)

    # ---- timeline (seconds)
    segs, t = [], 0.0
    def seg(type_, dur, **kw):
        nonlocal t
        segs.append(dict(type=type_, t0=round(t, 4), t1=round(t + dur, 4), **kw)); t += dur
    n = len(info)
    seg('intro', 3.2, title='A loop made with my voice', sub=f"Auralize Studio · {n} layers · time-lapse",
        sub2=' → '.join(x['label'] for x in info))
    for i, L in enumerate(info):
        step = f'Layer {i + 1} of {n}'
        what = 'Beatbox a beat' if L['kind'] == 'beat' else 'Hum a line'
        seg('rec', L['take_s'] + 0.2, layer=i, bpm=bpm_rec, step=step, cap=what + (' over the loop' if i else ''),
            sub=f"{L['bars']} bars · {bpm_rec:g} BPM · just my voice")
        seg('think', 2.2, layer=i, bpm=bpm_rec, step=step, cap='Auralize finds the kicks, snares and hats' if L['kind'] == 'beat'
            else 'Auralize finds the notes and matches instruments', sub=f"<span class='ff'>⏩ time-lapse</span> · {L['think_s']} s")
        if L['sound_picked']:
            seg('pick', 1.6, layer=i, bpm=bpm_rec, step=step, cap=f"Tried the other suggestions → {L['sound_picked']}", sub='keys 1 / 2 / 3')
        if L['fit']:
            seg('fit', 2.6, layer=i, bpm=bpm_rec, step=step, cap='“Fit my sound”: a synth patch built from my own voice',
                sub=f"<span class='ff'>⏩ time-lapse</span> · {L['fit_s']} s")
        if L['edit_text']:
            seg('edit', 1.6, layer=i, bpm=bpm_rec, step=step, cap=L['edit_text'], sub='changed after recording, no re-take')
        seg('play', loop_bars * 240 / bpm_rec, layer=i, bpm=bpm_rec, step=step,
            cap=f"{L['label']}: {L['sound_final']}", sub='the loop so far' if i else 'first layer')
    if abs(bpm_final - bpm_rec) > 0.5:
        seg('bpm', 1.6, bpm=bpm_final, step='Finish', cap=f"Tempo {bpm_rec:g} → {bpm_final:g} BPM", sub='same notes, faster loop')
    seg('final', n_final * L_final, bpm=bpm_final, step='Finish', cap='The finished loop', sub='and the Strudel code it wrote')
    seg('outro', 2.6, title='Made with Auralize', sub='voice → Strudel code', sub2=time.strftime('%B %-d, %Y'))

    # ---- soundtrack: each sound placed on the timeline
    mix = np.zeros(int(t * SR) + SR)
    def place(x, t0, dur=None, fin=0.01, fout=0.01):
        x = np.asarray(x, float)[:int(dur * SR) if dur else None].copy()
        a, b = int(fin * SR), int(fout * SR)
        if a: x[:a] *= np.linspace(0, 1, min(a, len(x)))[:len(x[:a])]
        if b: x[-b:] *= np.linspace(1, 0, min(b, len(x)))[-len(x[-b:]):]
        i0 = int(t0 * SR); mix[i0:i0 + len(x)] += x[:len(mix) - i0]
    def voice(L):
        v = level(L['voice'][:int((L['take_s'] + 0.2) * SR)], -19)
        return 0.85 * np.tanh(v / 0.85)   # a soft limiter: beatbox transients stay under the ceiling without making it quiet
    for i, L in enumerate(info):
        mine = [s_ for s_ in segs if s_.get('layer') == i]
        rec = next(s_ for s_ in mine if s_['type'] == 'rec'); play = next(s_ for s_ in mine if s_['type'] == 'play')
        place(voice(L), rec['t0'], rec['t1'] - rec['t0'])
        if i: place(stage[i - 1] * gain_loop * 10 ** (-12 / 20), rec['t0'], L['take_s'])   # the loop under the take (overdub)
        # a quiet bed while it thinks (the loop so far; the first time, the voice itself), so the time-lapse isn't silent
        gap = play['t0'] - rec['t1']
        src = voice(L) * 10 ** (-20 / 20) if not i else stage[i - 1] * gain_loop * 10 ** (-15 / 20)
        place(np.tile(src, int(np.ceil(gap * SR / len(src))) + 1), rec['t1'], gap, fin=0.3, fout=0.3)
        place(stage[i] * gain_loop, play['t0'], play['t1'] - play['t0'])
    fs_ = next(s_ for s_ in segs if s_['type'] == 'final'); ou = next(s_ for s_ in segs if s_['type'] == 'outro')
    place(final * gain_loop, fs_['t0'], fs_['t1'] - fs_['t0'] + ou['t1'] - ou['t0'], fout=ou['t1'] - ou['t0'])   # rings out under the titles
    mix = mix[:int(t * SR)]
    mix = np.tanh(mix / 0.95) * 0.95 if np.max(np.abs(mix)) > 0.95 else mix   # soft ceiling, rarely touched
    sf.write(f'{a.out}/soundtrack.wav', mix.astype(np.float32), SR, subtype='PCM_16')

    # ---- the page, then the frames
    show = dict(layers=[{k: v for k, v in L.items() if k != 'voice'} for L in info], segments=segs, loop_bars=loop_bars,
                bpm_rec=bpm_rec, bpm_final=bpm_final, duration=t)
    html = open(f'{HERE}/showcase.html').read().replace('/*DATA*/null', json.dumps(show))
    open(f'{a.out}/showcase.html', 'w').write(html)
    json.dump({k: v for k, v in show.items()}, open(f'{a.out}/timeline.json', 'w'), indent=1)
    print(f'timeline {t:.1f} s, {len(segs)} segments; filming at {a.fps} fps…', flush=True)
    env = dict(os.environ, PATH=f'{EXT}/../node22/bin:' + os.environ['PATH'], PLAYWRIGHT_BROWSERS_PATH=f'{EXT}/../pw-browsers')
    if a.stills:   # mid-point of every segment as a PNG, to check the layout before filming
        env['STILLS'] = ','.join(f"{(s_['t0'] + s_['t1']) / 2:.2f}" for s_ in segs)
        subprocess.run(['node', f'{HERE}/capture.mjs', f'{a.out}/showcase.html', '', a.out, str(t)], cwd=EXT, env=env, check=True); return
    subprocess.run(['node', f'{HERE}/capture.mjs', f'{a.out}/showcase.html', f'{a.out}/soundtrack.wav', f'{a.out}/showcase.mp4', str(t), str(a.fps)],
                   cwd=EXT, env=env, check=True)
    print(f'done: {a.out}/showcase.mp4')


if __name__ == '__main__':
    main()
