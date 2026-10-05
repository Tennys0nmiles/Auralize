"""Noise audit of Replicate line renders (owner complaint 2026-10-05: 'far too much white noise/static').
For each option: level in the gaps between transcribed notes (should be silent; dB re the render's peak),
spectral flatness during notes (dB; white noise ~0, a clean tone << -20) and the share of energy above 6 kHz,
compared with the take itself (after breath removal), plus whether the code has a noise layer / oscillator noise.
Usage: python noise_audit.py <renders dir> [more dirs...]  -> table + summary per dir"""
import glob, json, os, re, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def frames(x, sr=48000, win=0.04, hop=0.01):
    w, h = int(win * sr), int(hop * sr)
    n = max(1, (len(x) - w) // h)
    return np.stack([x[i * h:i * h + w] for i in range(n)])


def measure(y, mask_note, mask_gap, sr=48000):
    fr = frames(y); n = min(len(fr), len(mask_note))
    fr, mn, mg = fr[:n], mask_note[:n], mask_gap[:n]
    rms = np.sqrt((fr ** 2).mean(1)) + 1e-9; db = 20 * np.log10(rms / rms.max())
    spec = np.abs(np.fft.rfft(fr * np.hanning(fr.shape[1]), axis=1)) ** 2 + 1e-12
    f = np.fft.rfftfreq(fr.shape[1], 1 / sr); band = (f > 100) & (f < 10000)
    flat = 10 * np.log10(np.exp(np.log(spec[:, band]).mean(1)) / spec[:, band].mean(1))
    hf = spec[:, f > 6000].sum(1) / spec[:, f > 50].sum(1)
    loud = mn & (db > -25)
    return dict(gap_db=float(np.median(db[mg])) if mg.any() else None, gap_p90=float(np.percentile(db[mg], 90)) if mg.any() else None,
                note_flat=float(np.median(flat[loud])) if loud.any() else None, note_hf=float(np.median(hf[loud])) if loud.any() else None)


def audit(d):
    out = []
    res = []
    for f in sorted(glob.glob(f'{d}/results_*.json')):
        res += [(r['take'], r) for r in json.load(open(f))]
    for take, r in sorted(res, key=lambda q: q[0]):
        if r['kind'] != 'notes': continue
        x, sr = sf.read(f'{d}/{take}_target.wav'); step = 60 / r['bpm'] / 4
        nfr = len(frames(x))
        t = np.arange(nfr) * 0.01 + 0.02
        note = np.zeros(nfr, bool)
        for e in r['events']:
            a, b = (e['s0'] * step, e['s1'] * step) if 's0' in e else (e['t0'], e['t1'])
            note |= (t >= a) & (t < b)
        # gaps: at least 120 ms from any note (release tails of the take itself are not counted)
        near = np.convolve(note.astype(float), np.ones(25), 'same') > 0
        gap = ~near & (t < r['bars'] * 16 * step)
        try:
            import replicate_lines as R
            xc = R.clean_breath(x)[0]
        except Exception:
            xc = x
        tgt = measure(xc, note, gap)
        for o in r['options']:
            fn = f'{d}/{take}_{o["tag"]}.wav'
            if not os.path.exists(fn): continue
            y, _ = sf.read(fn)
            m = measure(y, note, gap)
            code = o['code']
            m.update(take=take, tag=o['tag'], structure=o['structure'],
                     noise_layer=bool(re.search(r's\("[^"]*(white|pink|brown)', code)),
                     osc_noise=float(re.search(r'\.noise\(([0-9.]+)\)', code).group(1)) if re.search(r'\.noise\(([0-9.]+)\)', code) else 0.0,
                     release=float(re.search(r'\.release\(([0-9.]+)\)', code).group(1)) if re.search(r'\.release\(([0-9.]+)\)', code) else None,
                     tgt_flat=tgt['note_flat'], tgt_hf=tgt['note_hf'])
            out.append(m)
    return out


if __name__ == '__main__':
    for d in sys.argv[1:]:
        rows = audit(d)
        print(f'== {d}  ({len(rows)} options on pitched takes)')
        for m in rows:
            fm = lambda v: '  n/a' if v is None else f'{v:6.1f}'
            print(f"  {m['take']} {m['tag']:8s} gap {fm(m['gap_db'])} dB (p90 {fm(m['gap_p90'])})"
                  f"  flat {fm(m['note_flat'])} (take {fm(m['tgt_flat'])})  hf {m['note_hf'] or 0:.3f} (take {m['tgt_hf'] or 0:.3f})"
                  f"  noise_layer {int(m['noise_layer'])} osc_noise {m['osc_noise']:.2f} rel {m['release']}  {m['structure']}")
        g = [m['gap_db'] for m in rows if m['gap_db'] is not None]
        summ = dict(dir=d, n=len(rows), gap_db_median=round(float(np.median(g)), 1) if g else None,
                    gaps_louder_than_m40db=sum(1 for v in g if v > -40), excess_flat_db=round(float(np.median([m['note_flat'] - m['tgt_flat'] for m in rows if m['note_flat'] is not None and m['tgt_flat'] is not None])), 1),
                    hf_ratio_vs_take=round(float(np.median([m['note_hf'] / max(1e-4, m['tgt_hf']) for m in rows if m['note_hf'] is not None and m['tgt_hf'] is not None])), 2),
                    with_noise_layer=sum(m['noise_layer'] for m in rows), with_osc_noise_over_0_1=sum(1 for m in rows if m['osc_noise'] > 0.1))
        print('  SUMMARY', json.dumps(summ))
