"""Shared helpers for quick AVP experiments (research only; AVP is CC BY 4.0)."""
import csv, glob, os, re
import numpy as np
import soundfile as sf

ROOT = '/mnt/data/Auralize/datasets/AVP/AVP_Dataset'
CLASSES = ['kd', 'sd', 'hhc', 'hho']
FILE2CLASS = {'Kick': 'kd', 'Snare': 'sd', 'HHclosed': 'hhc', 'HHopened': 'hho'}


def participants(subset):
    ps = []
    for d in glob.glob(f'{ROOT}/{subset}/Participant_*'):
        ps.append(int(d.rsplit('_', 1)[1]))
    return sorted(ps)


def load_file(subset, p, kind):
    """kind in Kick/Snare/HHclosed/HHopened/Improvisation. Returns y, sr, onsets(s), labels."""
    base = f'{ROOT}/{subset}/Participant_{p}/P{p}_{kind}_{subset}'
    y, sr = sf.read(base + '.wav', dtype='float32')
    if y.ndim > 1:
        y = y.mean(axis=1)
    rows = [r for r in csv.reader(open(base + '.csv')) if r]
    on = np.array([float(r[0]) for r in rows])
    lab = [r[1].strip() for r in rows]
    return y, sr, on, lab


def isolated_events(subset, p):
    """All isolated (training) events for a participant: list of (y, sr, onset, label, filekind)."""
    out = []
    for kind, c in FILE2CLASS.items():
        y, sr, on, lab = load_file(subset, p, kind)
        out.append((y, sr, on, lab, kind))
    return out
