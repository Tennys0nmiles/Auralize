import re, sys
P='/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/research/03-parts/'
def rd(f): return open(P+f, encoding='utf-8').read()
CIT=re.compile(r'\[(\d+(?:\s*[,–\-]\s*\d+)*)\]')
def prefix_cits(text, pre):
    def rep(m):
        inner=m.group(1)
        return '['+re.sub(r'(\d+)', lambda n: pre+n.group(1), inner)+']'
    # do not touch fenced code blocks
    out=[]; inside=False
    for line in text.split('\n'):
        if line.strip().startswith('```'): inside=not inside; out.append(line); continue
        out.append(line if inside else CIT.sub(rep, line))
    return '\n'.join(out)
def split_sections(text, marker_regexes):
    """return dict name->text between markers (marker line included)"""
    idx=[]
    lines=text.split('\n')
    for name,rx in marker_regexes:
        for i,l in enumerate(lines):
            if re.match(rx,l): idx.append((i,name)); break
        else: raise SystemExit('marker not found: '+rx)
    idx.sort()
    res={}
    for k,(i,name) in enumerate(idx):
        j=idx[k+1][0] if k+1<len(idx) else len(lines)
        res[name]='\n'.join(lines[i:j]).rstrip()+'\n'
    return res
def refs_prefix(text, pre):
    return re.sub(r'(?m)^(\d+)\. ', lambda m: f'{pre}{m.group(1)}. ', text)

# ---- Part A1-A2 (fork A)
A=rd('A12-imitation-studies-and-methods.md')
As=split_sections(A,[('t0',r'^## 0\. '),('s1',r'^## 1\. '),('s2',r'^## 2\. '),('s3',r'^## 3\. '),('s4',r'^## 4\. '),('s5',r'^## 5\. '),('s6',r'^## 6\. '),('ref',r'^## 7\. References')])
def demoteA(t):
    t=re.sub(r'(?m)^## 0\. Decision-relevant takeaways.*$', '### A0. Decision-relevant takeaways (Part A1–A2)', t)
    t=re.sub(r'(?m)^## 1\. Item 1: Human studies.*$', '### A1. Human studies: how people vocally imitate instruments and which cues carry identity', t)
    t=re.sub(r'(?m)^## 2\. Item 2: (.*)$', r'### A2. Computational approaches: \1', t)
    t=re.sub(r'(?m)^## 3\. Reusable assets.*$', '### A2.9 Reusable assets (Part A scope)', t)
    t=re.sub(r'(?m)^## 4\. Implications.*$', '### A2.10 Implications for Perform mode (fork A view; combined design in A3.8 and C1)', t)
    t=re.sub(r'(?m)^## 5\. Open questions.*$', '### A2.11 Open questions (Part A1–A2)', t)
    t=re.sub(r'(?m)^## 6\. Verified vs recalled.*$', '### A2.12 Verified vs recalled (Part A1–A2)', t)
    t=re.sub(r'(?m)^### 1\.(\d+)', r'#### A1.\1', t)
    t=re.sub(r'(?m)^### 2\.(\d+)', r'#### A2.\1', t)
    return t
Abody=''.join(As[k] for k in ['t0','s1','s2','s3','s4','s5','s6'])
Abody=prefix_cits(demoteA(Abody),'A')
Aref=refs_prefix(As['ref'].replace('## 7. References','### References A (Part A1–A2; fork A)'),'A')

# ---- Part B5/B7 (fork B)
B=rd('B57-strudel-sources-and-formats.md')
Bs=split_sections(B,[('t0',r'^## 0\. '),('s5',r'^## 5\. '),('s7',r'^## 7\. '),('s8',r'^## 8\. '),('ref',r'^## References')])
# replace 5.3.5 table with merged table
merged=rd('gm_merged_table.md').rstrip('\n')
s5=Bs['s5']
start=s5.index('| gm_* name |')
end=s5.index('### 5.4')
table_block=s5[start:end]
# keep anything after the table rows (blank lines)
s5=s5[:start]+merged+'\n\nColumns "clean FluidR3 n" and "clean GeneralUser n" list **all** working indices (merged by the parent agent from `gm.mjs` at `0a6d61e14a`; cross-checked against fork B\'s first-index columns with 0 mismatches). Broken entries are listed explicitly. Abbreviations for the n=0 bank: JC = JCLive (non-commercial), As = Aspirin, Fl = FluidR3_GM, Ch = Chaos, AcGtr = "Acoustic_Guitar".\n\n'+s5[end:]
def demoteB(t):
    t=re.sub(r'(?m)^## 0\. Decision-relevant takeaways.*$', '### B0. Decision-relevant takeaways (Parts B5/B7)', t)
    t=re.sub(r'(?m)^## 5\. (.*)$', r'## B5. \1', t)
    t=re.sub(r'(?m)^## 7\. (.*)$', r'## B7. \1', t)
    t=re.sub(r'(?m)^## 8\. (.*)$', r'### B7.6 Verified vs recalled, open items (Parts B5/B7)', t)
    t=re.sub(r'(?m)^(#{3,4}) 5\.', r'\1 B5.', t)
    t=re.sub(r'(?m)^(#{3,4}) 7\.', r'\1 B7.', t)
    return t
B0=prefix_cits(demoteB(Bs['t0']),'B')
B5=prefix_cits(demoteB(s5),'B')
B7=prefix_cits(demoteB(Bs['s7']),'B')
B8=prefix_cits(demoteB(Bs['s8']),'B')
Bref=refs_prefix(Bs['ref'].replace('## References','### References B (Parts B5 and B7; fork B)'),'B')

# ---- Part B6 (fork C)
C=rd('B6-free-libraries.md')
Cs=split_sections(C,[('t0',r'^## 0\. '),('ref',r'^## 7\. References')])
def demoteC(t):
    t=re.sub(r'(?m)^## (\d)\. (.*)$', r'### B6.\1 \2', t)
    t=re.sub(r'(?m)^### (\d+)\.(\d+) ', r'#### B6.\1.\2 ', t)
    return t
# order matters: first demote ### x.y -> #### , then ## x. -> ###
Ct=Cs['t0']
Ct=re.sub(r'(?m)^### (\d+)\.(\d+) ', r'#### B6.\1.\2 ', Ct)
Ct=re.sub(r'(?m)^## (\d)\. (.*)$', r'### B6.\1 \2', Ct)
C6=prefix_cits(Ct,'C')
Cref=refs_prefix(Cs['ref'].replace('## 7. References','### References C (Part B6; fork C)'),'C')

head=rd('00-head.md'); A34=rd('A34-final.md'); syn=rd('90-synthesis.md'); Dref=rd('95-refs-D.md'); status=rd('98-status.md')

doc=[head,'\n---\n',
'## Part A1–A2. Human studies and computational approaches\n\n*Contributed by sub-agent A; headings renumbered and citations prefixed [A#] by the parent. Section A2.12 lists what was verified vs recalled.*\n\n'+Abody,
'\n---\n', A34,
'\n---\n','## Part B. Preset sources\n\n'+B0+'\n',
B5,'\n---\n',
'## B6. Free, redistributable multisampled instrument libraries (licence audit)\n\n*Contributed by sub-agent C; citations prefixed [C#].* Key distinction: "royalty-free" (use in your music) ≠ "redistributable" (re-host or re-package the samples); hosting a converted preset is distribution.\n\n'+C6,
'\n---\n',B7,'\n'+B8,
'\n---\n',syn,'\n---\n',status,
'\n---\n','## References\n\n',Aref,'\n',Bref,'\n',Cref,'\n',Dref]
out='\n'.join(doc)
open(P+'../03-instrument-choice-presets.md','w',encoding='utf-8').write(out)
print('written chars', len(out))
