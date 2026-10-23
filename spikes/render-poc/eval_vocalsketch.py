"""Step C evaluation on VocalSketch acoustic-instrument imitations (pitched instruments with GM counterparts).
Ranks the 122 clean GM presets for each imitation with unit matching, embedding similarity, cue rules and fusions;
reports instrument MRR and family top-1/top-3 (family of the top-k presets contains the target family), per stimulus
type (sound label = imitated from the name only; sound recording = heard the instrument first).
VocalSketch licence: 'other-open' on Zenodo, no licence text in the README -> evaluation only.
Usage: python eval_vocalsketch.py <vocalsketch root> [max_per_sound]"""
import csv, json, os, sys, collections
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
import fastfit as F, units as U, match as M

ROOT = sys.argv[1]; MAXN = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
TARGET = {  # VocalSketch sound label -> acceptable GM presets
    'tuba': ['gm_tuba'], 'trumpet': ['gm_trumpet', 'gm_muted_trumpet'], 'trombone': ['gm_trombone'], 'horn': ['gm_french_horn'],
    'clarinet': ['gm_clarinet'], 'oboe': ['gm_oboe', 'gm_english_horn'], 'bassoon': ['gm_bassoon'], 'alto sax': ['gm_alto_sax', 'gm_tenor_sax', 'gm_soprano_sax'],
    'flute': ['gm_flute'], 'violin (bowed)': ['gm_violin'], 'viola (bowed)': ['gm_viola'], 'cello (bowed)': ['gm_cello'], 'bass (bowed)': ['gm_contrabass'],
    'violin (plucked)': ['gm_pizzicato_strings'], 'viola (plucked)': ['gm_pizzicato_strings'], 'cello (plucked)': ['gm_pizzicato_strings'],
    'bass (plucked)': ['gm_acoustic_bass'], 'guitar': ['gm_acoustic_guitar_nylon', 'gm_acoustic_guitar_steel'], 'piano': ['gm_piano'],
    'vibraphone (sustained)': ['gm_vibraphone'], 'vibraphone (bowed)': ['gm_vibraphone'], 'marimba (hit with a rubber mallet)': ['gm_marimba'],
    'xylophone': ['gm_xylophone'], 'orchestra bells': ['gm_glockenspiel'],
}
rows = [r for r in csv.DictReader(open(f'{ROOT}/vocal_imitations.csv')) if r['audio_concept_subset'] == 'acoustic instruments' and r['included'] == 'True' and r['sound_label'] in TARGET]
per = collections.defaultdict(list)
for r in rows: per[r['sound_label']].append(r)
rows = [r for v in per.values() for r in v[:MAXN]]
wavdir = next(d for d in [f'{ROOT}/vocal_imitations/included', f'{ROOT}/vocal_imitations'] if os.path.isdir(d))
# embeddings for the imitations (separate venv)
lst = f'{U.UNITS}/vs_list.txt'
paths = [f'{wavdir}/{r["filename"]}' for r in rows]
open(lst, 'w').write('\n'.join(p for p in paths if os.path.exists(p)))
if not os.path.exists(f'{U.UNITS}/vs_emb.npz') or os.environ.get('REEMBED'):
    os.system(f'nice -n 10 /mnt/data/Auralize/venv-emb/bin/python emb.py {lst} {U.UNITS}/vs_emb.npz 4.0 > /dev/null 2>&1')
E = np.load(f'{U.UNITS}/vs_emb.npz'); EM = {p: e for p, e in zip(E['paths'], E['emb'])}
S = F.ScoreServer(k=1, sr=24000, nice=10)
# pass 1: voice units for all imitations (also the voice reference set for hub correction)
VU = {}
for r, p in zip(rows, paths):
    if not os.path.exists(p) or p not in EM: continue
    y, sr = sf.read(p, always_2d=True); x = y.mean(1); x = resample_poly(x, 48000, sr) if sr != 48000 else x
    try:
        VU[p] = M.take_units(x, S)
    except Exception as ex:
        print('skip', p, ex)
VREF = M.unit_vref([v[0] for v in VU.values()])
HREF = M.embed_hubref([EM[p] for p in VU])
res = []
for r, p in zip(rows, paths):
    if p not in VU: continue
    if not os.path.exists(p) or p not in EM: continue
    vu, allu, spread = VU[p]
    m0 = vu.get('f0_midi')
    ranks = {'unit': M.rank_unit(vu), 'unit_vhub': M.rank_unit(vu, vref=VREF), 'embed': M.rank_embed(EM[p], m0),
             'embed_vhub': M.rank_embed(EM[p], m0, hubref=HREF), 'rules': M.rank_rules(vu)}
    ranks['unit+embed'] = M.fuse(ranks['unit'], ranks['embed'])
    ranks['unit+embed_vhub'] = M.fuse(ranks['unit_vhub'], ranks['embed_vhub'])
    ranks['all3'] = M.fuse(ranks['unit_vhub'], ranks['embed_vhub'], ranks['rules'])
    tgt = TARGET[r['sound_label']]; tfam = {U.family(t) for t in tgt}
    row = dict(label=r['sound_label'], stim=r['stimulus_type'], file=r['filename'])
    for k, rk in ranks.items():
        names = [x[1] for x in rk]
        ri = min((names.index(t) + 1 for t in tgt if t in names), default=len(names) + 1)
        fams = [P_fam for P_fam in (M.P[n]['family'] for n in names)]
        row[k] = dict(rank=ri, rr=1.0 / ri, fam1=fams[0] in tfam, fam3=any(f in tfam for f in fams[:3]), top3=names[:3])
    res.append(row)
S.close()
json.dump(res, open(f'{U.UNITS}/vs_results.json', 'w'), indent=0)
def summ(sub):
    out = {}
    for k in ['unit', 'unit_vhub', 'embed', 'embed_vhub', 'rules', 'unit+embed', 'unit+embed_vhub', 'all3']:
        out[k] = dict(MRR=round(np.mean([x[k]['rr'] for x in sub]), 3), inst_top3=round(np.mean([x[k]['rank'] <= 3 for x in sub]), 3),
                      fam_top1=round(np.mean([x[k]['fam1'] for x in sub]), 3), fam_top3=round(np.mean([x[k]['fam3'] for x in sub]), 3))
    return out
print(json.dumps(dict(n=len(res), chance=dict(MRR=round(np.mean([1 / (i + 1) for i in range(len(M.NAMES))]), 3), fam_top1=round(1 / 16, 3)),
                      all=summ(res), name_stimulus=summ([x for x in res if x['stim'] == 'sound label']),
                      heard_recording=summ([x for x in res if x['stim'] == 'sound recording'])), indent=1))
