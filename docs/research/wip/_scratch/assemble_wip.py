import os, datetime
P="/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/research"
parts=["02-header-wip.md","02-parts/A-f0.md","02-parts/B-notes.md","02-parts/C-datasets.md","02-parts/D-rhythm-pitch-expression.md","02-parts/E-tools.md","02-parts/X-crosscutting.md"]
out=[]
for p in parts:
    fp=f"{P}/{p}"
    if not os.path.exists(fp): continue
    with open(fp) as f: txt=f.read()
    if p.startswith("02-parts/"):
        out.append(f"\n\n<!-- ===== begin part {p} ===== -->\n\n")
    out.append(txt)
out.append(f"\n\n<!-- auto-assembled {datetime.datetime.now().isoformat(timespec='seconds')} -->\n")
s="".join(out)
for dst in [f"{P}/02-melody-transcription.md","/home/xesun/projects/Auralize/docs/research/wip/02-melody-transcription.md"]:
    tmp=dst+".tmp"
    with open(tmp,"w") as f: f.write(s)
    os.replace(tmp,dst)
