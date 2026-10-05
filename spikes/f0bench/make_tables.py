import json, glob, os
import numpy as np
R = "/mnt/data/Auralize/ext/f0bench/results"
order = ["swiftf0", "rmvpe", "fcpe", "crepe_tiny", "crepe_full", "pesto", "penn", "basicpitch",
         "pyin", "yin", "swipe", "praat", "rapt", "harvest", "dio"]
conds = ["clean", "pink10", "pink0", "reverb_pink20", "humproxy"]


def load(name):
    d = {}
    for p in (f"{R}/acc_{name}_q.json", f"{R}/acc_{name}.json", f"{R}/acc_{name}_x.json"):
        if os.path.exists(p):
            for c, v in json.load(open(p)).items():
                if c not in d or "per_track" in v:
                    d[c] = v
    return d or None


print("### Vocadito, voicing-independent pitch accuracy: RPA (RCA) per condition\n")
print("| Estimator | " + " | ".join(conds) + " |")
print("|---|" + "---|" * len(conds))
for n in order:
    d = load(n)
    if not d:
        continue
    cells = []
    for c in conds:
        if c in d:
            cells.append(f"{d[c]['RPA']:.3f} ({d[c]['RCA']:.3f})")
        else:
            cells.append("–")
    print(f"| {n} | " + " | ".join(cells) + " |")

print("\n### Vocadito, clean: voicing and octave errors at each method's default threshold\n")
print("| Estimator | VR | VFA | OA (default thr) | OA (oracle thr) [thr] | octave err (% ref-voiced frames) | gross err >50c |")
print("|---|---|---|---|---|---|---|")
for n in order:
    d = load(n)
    if not d or "clean" not in d:
        continue
    a = d["clean"]
    orc = f"{a['oracle_OA']:.3f} [{a['oracle_thr']}]" if "oracle_OA" in a else "n/a (binary)"
    print(f"| {n} | {a['VR']:.3f} | {a['VFA']:.3f} | {a['OA']:.3f} | {orc} | {100*a['octave_err']:.2f} | {100*a['gross_err']:.1f} % |")

print("\n### OA under degradation (default thr / oracle thr)\n")
print("| Estimator | " + " | ".join(conds[1:]) + " |")
print("|---|" + "---|" * (len(conds) - 1))
for n in order:
    d = load(n)
    if not d:
        continue
    cells = []
    for c in conds[1:]:
        if c in d:
            a = d[c]
            o = f"{a['oracle_OA']:.3f}" if "oracle_OA" in a else "–"
            cells.append(f"{a['OA']:.3f} / {o}")
        else:
            cells.append("–")
    print(f"| {n} | " + " | ".join(cells) + " |")

# low-voice subset (tracks with low average pitch), if per-track info present
meta = {}
import csv
for row in csv.DictReader(open("/mnt/data/Auralize/datasets/vocadito/vocadito_metadata.csv")):
    meta[f"vocadito_{row['track_id']}"] = float(row["average_pitch"])
low = {k for k, v in meta.items() if v <= 53}   # MIDI <= 53 (~175 Hz)
high = {k for k, v in meta.items() if v >= 58}  # MIDI >= 58 (~233 Hz)
print(f"\n### Clean RPA by singer register (per-track mean; low = avg MIDI<=53, n={len(low)}; high = avg MIDI>=58, n={len(high)})\n")
print("| Estimator | low-register RPA | high-register RPA | all |")
print("|---|---|---|---|")
for n in order:
    d = load(n)
    if not d or "clean" not in d or "per_track" not in d["clean"]:
        continue
    pt = d["clean"]["per_track"]
    lo = [p["RPA"] for p in pt if p["track"] in low]
    hi = [p["RPA"] for p in pt if p["track"] in high]
    print(f"| {n} | {np.mean(lo):.3f} | {np.mean(hi):.3f} | {np.mean([p['RPA'] for p in pt]):.3f} |")

print("\n### Timing (30 s Vocadito clip)\n")
print("| Estimator | threads | CPU-time × RT | wall × RT | load avg |")
print("|---|---|---|---|---|")
for n in order:
    for th in (1, 4):
        p = f"{R}/time_{n}_{th}.json"
        if os.path.exists(p):
            t = json.load(open(p))
            if "error" in t:
                print(f"| {n} | {th} | error | | |")
            else:
                print(f"| {n} | {th} | {t['x_realtime_cpu']:.1f} | {t['x_realtime_wall']:.1f} | {t['loadavg']:.1f} |")

wf = glob.glob(f"{R}/whistle_*.json")
if wf:
    print("\n### Synthetic whistle (784–2349 Hz melody with vibrato/glides), RPA\n")
    print("| Estimator | direct (fmax=4 kHz where allowed) | 2× downshift then ×2 |")
    print("|---|---|---|")
    w = {}
    for f in wf:
        w.update(json.load(open(f)))
    for n in order:
        if n in w:
            d = w[n]
            fmt = lambda v: f"{v:.3f}" if isinstance(v, float) else v
            print(f"| {n} | {fmt(d['direct_fmax4000'])} | {fmt(d['downshift2x'])} |")

lp = f"{R}/lowhum.json"
if os.path.exists(lp):
    w = json.load(open(lp))
    print("\n### Synthetic low male hum (65–123 Hz harmonic source, nasal resonance, light noise), RPA / octave err\n")
    print("| Estimator | RPA | octave err | gross err |")
    print("|---|---|---|---|")
    for n in order:
        if n in w and "RPA" in w[n]:
            print(f"| {n} | {w[n]['RPA']:.3f} | {100*w[n]['octave_err']:.1f} % | {100*w[n]['gross_err']:.1f} % |")
