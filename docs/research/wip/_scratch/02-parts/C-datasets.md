# Section 3: Datasets for hum, sing and whistle → notes (Fork C)

_Compiled 2026-10-05. Tags: **[V]** = verified this session against a primary source (dataset page, Zenodo/HF API record, LICENSE/README, paper PDF); **[R]** = recalled and unverified. "Class": **(a)** licence allows commercial use, so it can train a model we ship; **(b)** eval/research only (NC, ND, custom research licence or unclear); **(c)** unavailable or broken right now. Class (a) assumes that training on CC BY / CC BY-SA data and shipping the weights counts as commercial use with attribution, and that ShareAlike *may* be argued to attach to the weights. This is a legal grey area, not legal advice._

## Key takeaways
1. **No public dataset matches Auralize's real condition.** That condition is true amateurs humming, singing or whistling on a laptop or headset mic, *against a click with a count-in*, with note labels aligned to what was actually performed. The closest is **HumTrans** (56 h of hums recorded on participants' own device mics after a 3 s beep, humming along with playback). But its GT is the *prompt MIDI*, which is not time-aligned. Its participants are music students. It is **CC BY-NC 4.0** [V C1–C3]. **We need an owner-recorded test set** (see the last subsection).
2. **Do not use HumTrans's official metric script as-is.** It calls `mir_eval` with `pitch_tolerance=1.0` (±1 cent), which is why the published baselines are 3–7% F1 [V C3, C5]. With standard tolerances on Gupta et al.'s *re-aligned* test subset (440 of 769 clips), octave-aware COnP-style F1 is 0.27–0.65 across systems. Off-the-shelf singing transcribers (VOCANO, MIR-ST500 model, JDC-STP, basic-pitch) lose about 40% relative when octave-aware, so **octave choice on hums is a major error source** [V C3].
3. **Commercially usable (class a) note-annotated data is scarce and small:**
   - vocadito: 40 amateur-ish clips on phone and computer mics, f0 plus 2 note annotations, CC BY 4.0 [V C15, C16]
   - Annotated-VocalSet: professional singers, CC BY 4.0 [V C20]
   - N20EMv2: about 38.9k notes, CC BY-SA 4.0 [V C36]
   - the choral sets: Dagstuhl ChoirSet, ESMUC, Choral Singing Dataset, all CC BY 4.0 [V C30–C33]

   Commercially usable *unlabelled* amateur audio: **MTG-QBH** (118 laptop-mic queries, CC BY 4.0) [V C10] and **SingBAP** (laptop, phone and studio mic of the same takes; 7 beginners; CC BY 4.0) [V C29].
4. **Everything large is NC, ND, custom or unclear, so research and eval only:**
   - HumTrans, CHAD hums, CSD, GTSinger, M4Singer, Opencpop, DALI, MedleyDB: NC/ND [V]
   - DAMP: Smule research licence [V]
   - MLEnd: "Unknown" licence [V]
   - MIR-QBSH, IOACAS, MIR-1K, MIR-ST500: no licence stated [V]
   - Molina: NC and no redistribution [V]
5. **Best humming eval:** HumTrans (corrected test subset; report octave-aware *and* octave-invariant). Add MIR-QBSH and MIR-1K for frame f0 on amateurs (no official host at present). **Best whistling material:** MLEnd (1,801 whistles), but it has **no labels**. No whistling dataset with f0 or note GT exists that I could find, and none for children's singing beyond Molina's 14 clips, which are currently unavailable.
6. **Best amateur note-level eval:** vocadito, which has a human ceiling of COnPOff F = 0.64 and COnP F = 0.74 between its two annotators [V C16]. Molina 2014 (children plus untrained adults, laptop mic) if the authors can supply it.
7. **Rhythm/grid evaluation:**
   - CSD: tempo and time signature metadata, plus audio-aligned notes from a singer who sang along with backing tracks [V C18]
   - HumTrans: score MIDI with BPM 52–156 [V C1]
   - Dagstuhl ChoirSet: manual beat annotations [V C31]
   - DAMP-S-AG: one backing-track MIDI for 17.6k phone performances [V C28]
   - MIR-QBT: 890 amateur tap-onset sequences [V]
8. **Link rot is real.** As of 2026-10-05 [V]:
   - the MIR Lab corpora page (`mirlab.org/dataset/public/`: MIR-QBSH, IOACAS, MIR-1K, MIR-QBT, MIR-ST500 zip) returns 404
   - Molina's site redirects away, and its toolbox archive is not in the Wayback Machine
   - the Opencpop site returns 404

   Wayback copies exist for MIR-QBSH (.rar, 2015), IOACAS (2017), MIR-1K (2023), MIR-QBT and MIR-ST500 annotations (2026-08). Mirror anything we rely on, within its licence.

## Master table

| Dataset | Type | Size | Speakers | Annotation | GT method / alignment | Licence (as stated) | Class | URL |
|---|---|---|---|---|---|---|---|---|
| **HumTrans** (2023/ICASSP'24) | Hum on "da-da-da", along with melody playback, 3 s beep count-in | 14,614 clips, 56.22 h; 14.7 GB | 10 students (5 M/5 F), music majors or instrumentalists; C2–C6 | Note MIDI (from score), split, octave-shift suffixes | **Prompt MIDI** ("self-labeled"); onsets/offsets **not well aligned**. Gupta et al. re-aligned 52% train / 57% test | **CC BY-NC 4.0** (HF card) | b | huggingface.co/datasets/dadinghh2/HumTrans |
| **MIR-QBSH** | Sing **and** hum QBH queries, from song start | 4,431 clips (~8 s) / 48 song MIDIs | Taiwanese students (118 for the 2,797-clip v.) [R] | **Manual frame pitch vectors** (.pv) + song MIDI | PV manual; song MIDI *not* aligned to query | **None stated** | b / c (official URL 404) | mirlab.org/dataset/public (Wayback) |
| **IOACAS-QBH** / ThinkIT | Sing/hum queries | 759 q / 298 MIDIs (ThinkIT: 355 q / 106 MIDIs) | unverified | Song MIDI only | Not aligned; not from song start | Unverified | b / c | MIREX QBSH wiki; Wayback |
| **MTG-QBH** | Sing from memory, with or without lyrics, no reference tone | 118 recs, 11–98 s (~53 min); 223 MB | **17 (9 F/8 M), none-to-amateur**; **laptop mic** | Song ID only | none | **CC BY 4.0** | **a** (audio) | zenodo.org/records/1290712 |
| **Molina 2014** (ISMIR) | Sing | 38 melodies, 1,154 s | **8 children (5–11)** + 13 untrained adults (8 M/5 F; MTG-QBH) | Notes (on/off, pitch in cents) | Manual: 2 experts to agreement | **NC only, no redistribution/modification**; toolbox **GPL-3.0** | b + **c** | atic.uma.es/ismir2014singing (Wayback readme) |
| **vocadito** | Solo sing, 7 languages | 40 excerpts (10–40 s); 58 MB | 28–29 volunteers, varied training; **phone/computer mics** | **f0 + 2 independent note annotations** + lyrics | Tony-assisted manual (pYIN corrected) | **CC BY 4.0** | **a** | zenodo.org/records/5578807 |
| **MIR-ST500** | Pop songs (full mix; separate vocals yourself) | 500 songs; 162,929 notes; ~28.9 h vocal span | Commercial artists | Notes [on, off, pitch] | Manual (14 labellers + 6 verifiers) + auto onset refinement | **No licence file**; audio = YouTube links | b / c | github.com/york135/singing_transcription_ICASSP2021 |
| **CSD** | Children's songs, KR + EN | 200 recs (100 songs × 2 keys); 1.85 GB | 1 female professional | Notes (MIDI), syllables, **tempo + meter** metadata | Manual, fine-tuned to audio | **CC BY-NC-SA 4.0** | b | zenodo.org/records/4785016 |
| **VocalSet** | Techniques (incl. breathy, fry, vibrato, trill), scales/arpeggios | 10.1 h, 3,560 files; ~8 GB | 20 professionals | Technique/vowel/singer labels | – | **CC BY 4.0** | **a** | zenodo.org/records/1442513 |
| **Annotated-VocalSet** (+2023 rev.) | (VocalSet) | 412 MB annotations (2.5 GB with audio) | (VocalSet) | f0, note on/off, transitions, MIDI, lyrics | Method unverified; 2023 manual fixes | **CC BY 4.0** | **a** | zenodo.org/records/7061507 ; /10200775 |
| **GTSinger** (NeurIPS'24) | Sing, 9 languages, 6 techniques (incl. glissando, vibrato, breathy) | 80.59 h; ~54 GB | 20 professionals | Score notes (musicxml, regular durations), phoneme alignment, technique labels | Manual alignment | **CC BY-NC-SA 4.0** + indemnity | b | huggingface.co/datasets/AaronZ345/GTSinger |
| **M4Singer** (NeurIPS'22) | Mandarin pop | 700 songs (~29.8 h [R]) | 20 professionals (SATB) | Score notes + phoneme alignment | Manual | **CC BY-NC-SA 4.0** + indemnity | b | github.com/M4Singer/M4Singer |
| **Opencpop** | Mandarin pop | 100 songs, 3,756 utts, 5.2 h | 1 female professional | Note/phoneme boundaries, MIDI | Manual | **CC BY-NC-ND 4.0** | b (site 404) | wenet.org.cn/opencpop (Wayback) |
| **MLEnd Hums & Whistles** | **Hum + whistle** 8 film/pop tunes | **6,611 files (4,810 hum / 1,801 whistle)**, ~29.8 h; 16.5 GB | **236 amateurs** + demographics | Song + hum/whistle label only | – | **"Unknown"** (Kaggle); loader MIT | b | kaggle.com/datasets/jesusrequena/mlend-hums-and-whistles |
| **CHAD hummings** (ISMIR'23) | Crowd hums (Toloka) | 5,314 files / 693 fragments / 311 songs (~15.8 h) | Crowd amateurs | Aligned to original-song fragments | Automatic | **CC BY-NC 4.0** | b | huggingface.co/datasets/amanteur/CHAD_hummings |
| **MIR-1K** | Karaoke singing, vocal on its own channel | 1,000 clips, 133 min (~1 GB) | **19 amateurs (8 F/11 M)** | **Manual semitone pitch contour** (20 ms hop), unvoiced types, lyrics | Manual | None stated (Zenodo copy restricted) | b / c | mirlab.org (Wayback) ; zenodo.org/records/3532216 |
| **TONAS** | Flamenco a cappella | 72 excerpts (~36 min) | Various | Notes + f0 | Manual | Restricted; none stated | b | zenodo.org/records/1290722 |
| **DAMP-S-AG** | Karaoke singing on **phones**, one song | 17,582 performances; ~18 GB | 17,576 amateurs | Backing-track MIDI only | Weak (karaoke sync) | **Smule Research Data License** (no commercial use, no products) | b | zenodo.org/records/3596940 |
| **SingBAP** (2026) | Sung exercises (known intervals), **hummed "mm" octave glissando**, breathy condition | 14 participants; 11.6 GB | **7 beginners**, 5 intermediate, 2 professionals | CREPE f0 (automatic) + exercise metadata | No note GT | **CC BY 4.0** | **a** | zenodo.org/records/20744738 |
| **Dagstuhl ChoirSet** | Amateur choir, close mics incl. **headset** + larynx | 55.5 min, 81 takes; 5.1 GB | 13 amateurs (mixed) | f0 (pYIN/CREPE, partly validated), score-aligned notes, **manual beats** | Semi-automatic | **CC BY 4.0** | **a** | zenodo.org/records/4618287 |
| **ESMUC Choir** | Choir, close mics | 3 pieces; 2.3 GB | 12 vocal-performance students | Manually corrected f0 + notes | Manual-corrected | **CC BY 4.0** | **a** | zenodo.org/records/5848990 |
| **Choral Singing Dataset** | Unison/choir | 3 pieces × 16 singers; 1.07 GB | 16 choir singers | MIDI scores | Score (not perf.) | **CC BY 4.0** | **a** | zenodo.org/records/2649950 |
| **MedleyDB** pitch subset | Monophonic stems incl. vocals | 103 stems | Professionals | **Manual f0** | Manual | **CC BY-NC-SA**, "non-commercial research use only" | b | zenodo.org/records/2620624 |
| **N20EMv2** (TOMM'24) | Singing + lip video | 157 items, 38,857 notes (~7.6 h); 11.5 GB | Unverified | Notes [on, off, MIDI] | Unverified | **CC BY-SA 4.0** | **a** (SA caveat) | zenodo.org/records/10814703 |
| **SingStyle111** | Multi-style singing (incl. "children" style) | 111 songs, 12.8 h | 8 professionals | **Performance MIDI + score**, phoneme alignment, f0 | – | "freely available for research purposes" | b | shuqid.net/singstyle111 |
| **JVS-MuSiC** | Japanese children's songs | 100 singers × 2 songs; 0.6 GB | 100 (JVS speakers) | Key/tempo tags, Melodyne projects | – | Research/personal only; tags CC BY-SA 4.0 | b | sites.google.com/site/shinnosuketakamichi/research-topics/jvs_music |
| **LM-SSD** (larynx-mic) | Sing + guitar | 3.5 h; 5.9 GB | 4 amateurs | Unverified | – | **CC BY 4.0** | **a** | zenodo.org/records/20287765 |
| **DALI** | Pop (YouTube audio) | ~5.4k songs [R] | Professionals | Notes + lyrics | **Automatic** alignment | **CC BY-NC-SA 4.0** (non-commercial research) | b | github.com/gabolsgabs/DALI |
| **MIR-QBT** | **Tapping** (rhythm only) | 890 queries / 136 MIDIs; 27 MB | Students [R] | **Manual tap onsets (ms)** | Manual | None stated | b | mirlab.org (Wayback) |
| HSD (2022) | Pop (YouTube) | 68 songs | Professionals | Notes + lyrics | Score-initialised + manual | Unverified | b / c | arxiv.org/abs/2209.15640 |
| Vocal Imitation Set / VocalSketch | Vocal imitations of *sounds* | Thousands of clips | Crowd | Class labels | – | **CC BY 4.0** | a | zenodo.org/records/1340763 ; /13862 |


## Per-dataset notes

### HumTrans (Liu, Li, Li, Shan — Tencent ARC; arXiv 2309.09623, 2023; published at ICASSP 2024 [V C49])
- **Content** [V C1]: solely hummed melodies, sung on the syllable "Da-Da-Da" (so every note has a consonant onset; this matters because it is *easier* than true closed-mouth "mmm" humming). 500 compositions of different genres and languages, cut into 1000 melody segments (1–4 per piece). Rests were inserted so singers could breathe.
- **Size** [V C1, C2]: 14,614 wav files, 56.22 h, 44.1 kHz. Clips are 4.9–29.9 s (mean 13.9 s). Official split 13,080 / 765 / 769 (train/valid/test, random 90:5:5). On HF, `all_wav.zip` is 14.69 GB and `all_midi.zip` is 5.5 MB.
- **Speakers** [V C1]: 10 college students (5 M, 5 F), "either music majors or proficient in playing at least one musical instrument". They are *trained-ish*, not true amateurs. Combined range is C2–C6, mostly MIDI 57–69 (A3–A4). The filename suffix `_D`, `_DD` (and `_U`) means the singer transposed down one or two octaves (or up) from the prompt. Tempi run 52–156 BPM.
- **Recording** [V C1]: the participant's own device built-in mic via a web recorder; a 3 s beep count-in, then they hummed *along with the prompt melody played over headphones*. Files with DNSMOS < 2.8 were dropped, and participants re-recorded takes they felt were out of tune or off rhythm. This is closer to "laptop mic in a room" than most corpora, a plus for Auralize.
- **Ground truth** [V C1, C3]: the **prompt MIDI** (MuseScore 4 export of web-sourced sheet music), called "self-labeled, eliminating the need for additional manual annotation". It is *not* a transcription of what was hummed. Timing is only as good as the singer's synchronisation with the played melody. Gupta et al. (Dynamic HumTrans, 2024) found the "ground truth onsets and offsets are not well aligned". Their envelope heuristic re-derived onsets and offsets, keeping only clips where the detected note count matched the MIDI note count: 6,827 of 13,080 train clips (52.2%) and 440 of 769 test clips (57%) [V C3]. The corrected onsets/offsets are in their GitHub repo (`heurestic_filtered_onsets_offsets/`, `corrected_onsets_using_librosa/`), which has **no licence file** [V C4]. The octave suffixes mean pitch labels must be octave-shifted per file.
- **Official metric caveat** [V C2, C3]: the official `calc_transcription_eval_metric.py` calls `mir_eval.transcription.precision_recall_f1_overlap` with `pitch_tolerance = 1.0` (i.e. **±1 cent**, versus the 50-cent default) and `offset_ratio=None`, and takes the best octave shift. This explains the absurdly low official baselines (test F1: VOCANO 3.35, Sheet Sage 3.01, MIR-ST500 5.76, JDC-STP 5.67, apparently in %). Under 50 ms onset and default pitch tolerance on the corrected test subset, Gupta et al. report octave-invariant Note+Onset F1 of 0.673 (theirs), 0.604 (MIR-ST500 model), 0.564 (VOCANO), 0.490 (JDC-STP), 0.434 (basic-pitch) and 0.170 (Sheet Sage). Octave-aware F1 is 0.651, 0.361, 0.341, 0.286, 0.268 and 0.161 respectively [V C3]. Off-the-shelf singing transcribers therefore lose about 40% relative when octave-aware, mainly from octave confusion on hums.
- **Licence** [V C2]: HF dataset card `license: cc-by-nc-4.0`. The repo `shansongliu/HumTrans` (eval code and baseline MIDIs) has no licence file [V C5]. Last HF update was 2023-09-26. A mirror, `jax321/HumTrans2` (2026-09-16), is also CC BY-NC 4.0.
- **Class (b)**: eval/research only, and the largest humming corpus. Good for note-level humming eval (octave-aware and octave-invariant), large-scale pre-training experiments (research only), register coverage (C2–C6, M/F) and tempo coverage. For rhythm it is usable *only* via the corrected subset, or after re-aligning the MIDI to audio (e.g. DTW of the MIDI against the pYIN f0). Its grid is known (the MIDI comes from a score with a BPM), which makes it one of the few corpora where **quantised score-level targets** exist for hums.

### MIR-QBSH (Roger Jang, MIR Lab, NTHU/NTU Taiwan; MIREX QBSH 2006–2019)
- **Content** [V C6, C7]: sung *and* hummed queries of 48 songs (children's/folk/pop; 23 of the 48 are Mandarin songs, covering 2,469 clips [V C9]). "All queries are from the beginning of references." MIREX 2006 used 2,797 queries; the later version has **4,431 queries plus 48 ground-truth MIDIs** [V C6]. Clips are about 8 s, recorded by students on Jang's audio-signal-processing course; reported as 8 kHz, 8-bit, 118 subjects for the 2,797-clip version [R, from secondary sources only].
- **Annotation** [V C6, C7]: manually labelled **pitch vectors** (`.pv`; frame size 256 samples at 8 kHz, so about 32 ms hop with no overlap [R]), "Manually labeled pitch for each recording". MIREX 2006 also distributed per-query MIDI "transcribing the pitch vectors" [V C7]. The *song-level* ground truth is the reference MIDI of the song, **not a note transcription of what the singer actually did** (tempo, key and rhythm differ per singer; only the start is anchored).
- **Good for**: frame-level f0 evaluation on amateur singing and humming at telephone-band quality (8 kHz is a hard, low-fidelity case), voicing detection, and QBH-style melodic contour matching. **Not** a note-level onset/offset GT and no rhythm grid. It *could* be turned into one by aligning the reference MIDI to each `.pv` (DTW), but that is semi-automatic.
- **Availability** [V C8]: the official listing `http://mirlab.org/dataset/public/` (MIR-QBSH.zip, MIR-1K.zip, MIR-QBT.zip, MIR-ST500_20201014.zip …) returned **HTTP 404 on 2026-10-05**, although Wayback captures show it live through 2026-06/08. Wayback holds `mir-qbsh-corpus.rar` (2015 capture, ~116 MB) and `IOACAS_QBH.rar` (2017, ~115 MB).
- **Licence**: **no licence or terms statement on the dataset listing page** (current or archived) [V C8]. README terms are unverified (I could not unpack the .rar, having no unrar tool). Treat as **(b) research/eval only, unclear licence**, and currently (c) from the official URL.
- **Related**: **MIR-QBT** (query-by-tapping; "IOI (inter onset interval) detection") is also on the MIR Lab list [V C8]. It is a potentially useful *rhythm-only* amateur-tapping corpus, though I did not verify its contents.

### IOACAS-QBH and ThinkIT (Institute of Acoustics, Chinese Academy of Sciences; MIREX QBSH)
- [V C6, C7]: the **IOACAS** corpus has "759 queries and 298 monophonic ground-truth MIDI files … no 'singing from beginning' guarantee". The **ThinkIT** corpus has "355 queries and 106 monophonic ground-truth midi files" (MIREX 2007/2008 wiki). The MIREX 2019 page also lists 106 IOACAS MIDIs in the database, so the counts are inconsistent across MIREX pages.
- Ground truth is the song MIDI only (no frame or note GT of the query). Queries were recorded at 8 kHz/16-bit per the MIREX contribution format [V C6] (whether IOACAS itself is 8 kHz is unverified).
- **Licence**: unverified (none stated on MIREX pages). The official download link (mirlab.org) is 404 and the Wayback copy is from 2017 [V C8]. **Class (b)/(c)**. Useful only for QBH retrieval or contour evaluation, not for note transcription.

### MTG-QBH (Salamon, Serrà, Gómez 2012/2013; MTG-UPF)
- [V C10]: **118 recordings of sung melodies by 17 subjects (9 F, 8 M), "musical experience ranged from none at all to amateur musicians"**. Sung "with or without lyrics", from memory ("did not listen to the original songs before recording"), "a capella without any accompaniment nor reference tone", recorded on "a basic laptop microphone and no post-processing". Clips run 11–98 s (mean 26.8 s); 44.1 kHz/16-bit mono WAV. Includes metadata (which song each query is) but **no f0 or note annotations**. The original songs are not included.
- **Licence** [V C10]: Zenodo record 10.5281/zenodo.1290712, **CC BY 4.0**, open access, 223 MB zip, v1.0 (published 2012-11-13, record updated 2020-01-24).
- **Class (a)** for audio: commercial use allowed with attribution (ship-safe for training *if we annotate it ourselves*). The audio is the closest public analogue to Auralize's real use case (untrained, laptop mic, no reference tone, so absolute tuning drift is present). Note that 24 of these files, with Molina's annotations, form the adult half of the Molina dataset (below), but Molina's annotations carry NC terms.

### Molina et al. 2014: "Evaluation Framework for Automatic Singing Transcription" (ISMIR 2014, Univ. Málaga ATIC)
- **Content** [V C11 readme]: 38 melodies with manual note-level GT. (a) **14 traditional children's songs (557 s) sung by 8 children aged 5–11** (ATIC recordings). (b) 13 pop melodies (315 s) by 8 **untrained adult male** singers. (c) 11 pop melodies (281 s) by 5 **untrained adult female** singers. Parts (b) and (c) are taken from MTG-QBH (laptop mic), so the total is about 19 min.
- **Annotation** [V C12, paper]: a baseline transcriber's output was corrected by an expert musician (10+ years of training), then checked by a second expert (7 years) until both agreed. Corrections were made while listening to the synthesised transcription and the original audio together. The rules are explicit. Pitch scoops and vibrato are *not* separate notes, and portamento does not create an extra note. Onsets go at the start of voiced segments and at each clear change of pitch or phoneme. For /l m n/ + vowel, the onset is at the vowel. **Pitch is annotated in cents, as perceived, so each note's tuning deviation is kept**. The recordings "are not clean and some background noise is present", with "pitch and the loudness … unstable". The total is 1,154 s. This is the reference set that introduced the **COnPOff / COnP / COn** measures (plus split, merged, spurious and non-detected note categories) [V C12].
- **Licence** [V C11]: the dataset part says "All the .WAV files provided, transcriptions and all the annotations are offered **free of charge for non-commercial use only. You can not redistribute it nor modify them.**" The evaluation toolbox (MATLAB CommandLineTool + GUI) is **GPL-3.0** ("For commercial use of this toolbox, please contact the authors").
- **Availability** [V C11]: the original page `http://www.atic.uma.es/ismir2014singing/` now redirects to the ATIC group homepage. The package `EvaluationFramework_ISMIR2014.rar` is **not in the Wayback Machine**; only `readme.txt`, `MTGQBH_renaming.m`, the paper and the poster are archived. **Class (b) + (c)**: eval-only terms and currently unavailable. Ask the authors, or re-annotate the 24 MTG-QBH clips ourselves (that audio is CC BY 4.0). It remains highly relevant because it is the only public note-GT set with *children* and *untrained adults on laptop mics*.

### CHAD — Covers and Hummings Aligned Dataset (Amatov et al., ISMIR 2023)
- [V C13, C14]: the humming part **H** was crowdsourced via Yandex.Toloka. The HF subset has **5,314 humming wav files in 693 fragments from 311 songs**; the paper reports 5,164 hummings and 15.83 h of humming fragments, 4–20 s each (mean 11.06 s). The rest of CHAD (270 h of "singing/humming" plus 51 h of original fragments) is mostly *cover-song* fragments mined from YouTube, with only IDs and timestamps distributed.
- **Annotation**: hums are *time-aligned to original-song audio fragments* (a group of the same fragment). There are **no note or f0 labels**.
- **Licence** [V C14]: HF `amanteur/CHAD_hummings`, **cc-by-nc-4.0** (last modified 2023-10-08); the metadata and download script are on GitHub `amanteur/CHAD`. **Class (b)**. Good for robustness tests on real crowd-device hums (varied mics and noise, real amateurs), and for self-supervised or consistency checks. Not for supervised note eval.

### vocadito (Bittner, Pasalo, Bosch, Meseguer-Brocal, Rubinstein — Spotify/IRCAM, 2021)
- **Content** [V C15, C16]: 40 short excerpts (10–40 s) of solo monophonic singing in 7 languages (17 English, 10 French, 6 Tagalog, plus Catalan/Valencian, Spanish, Mandarin, Hawaiian, and 1 sung on "la"). From 28 volunteers (the paper says 29 unique singers in its statistics) "with varying singing experience". **"many of the recordings are from cell phone or computer microphones"**. Converted to 44.1 kHz/16-bit mono. Covers bass, tenor and alto well, with few soprano tracks.
- **Annotation** [V C16]: frame f0 (pYIN in Tony, then manually corrected), **two independent note annotations** (Tony-assisted, by different musicians, "notes they would play if they had to reproduce it on the piano"; continuous pitch allowed because singers were not at A440), lyrics (untimed) and metadata.
- **Key numbers** [V C16]: *inter-annotator* agreement F (COnPOff) = 0.64 mean (min 0.34, max 0.88) and Fno (COnP) = 0.74. This is effectively the human ceiling for COnPOff on amateur singing. Naive "round f0 to nearest semitone" notes score F 0.20 and Fno 0.38. VOCANO scores F 0.50 and Fno 0.64 (A_max). CREPE scores RPA 0.98, RCA 0.98, voicing recall 0.89 and voicing false alarm 0.31.
- **Licence** [V C15]: Zenodo 10.5281/zenodo.5578807, **CC BY 4.0**, 58.5 MB zip (published 2021-10-11); a loader is in `mirdata`. **Class (a)**: commercial use permitted with attribution. It is tiny, so better as **eval** (frame f0 and notes, with multi-annotator tolerance) than as training data. The best small public match to "amateur on a phone or laptop mic".

### MIR-ST500 (Wang & Jang, ICASSP 2021; NTU MIR Lab)
- **Content** [V C17]: 500 (mostly Mandarin) **pop songs as full polyphonic mixes**; vocal-part note labels as `[onset, offset, pitch]`. Train #1–400, test #401–500. Labelled by 14 labellers and checked by 6 verifiers (per-song IDs in `metadata.csv`); `adjust_onset/` holds code that refined onset labels automatically. By my count from `MIR-ST500_corrected.json` [V, computed]: **162,929 notes**, about **28.9 h** of vocal span, pitch MIDI 29–83 (median 62), median note length 0.34 s.
- **Audio** [V C17]: **YouTube links only** (`MIR-ST500_link.json`, plus a `get_youtube.py` that moved to yt-dlp in 2026-03). Dead links are expected; the author holds a cache and grants access by e-mail at his discretion. Inputs need source separation (Spleeter in their pipeline).
- **Licence**: the repo has **no licence file** [V C17], and the audio is commercial recordings. **Class (b)/(c)**. Useful as the standard *trained-singer, polyphonic* note-level benchmark (COn/COnP/COnPOff) and pretraining source (research only). Little direct relevance to solo amateur hums; its value is a comparable number against published systems. The annotation zip on mirlab.org is 404 now; GitHub is authoritative.

### Children's Song Dataset — CSD (Choi, Kim, Park, Yong, Nam — KAIST, 2020/21)
- [V C18]: **50 Korean + 50 English children's songs, sung by one Korean female professional pop singer, each in two keys, giving 200 recordings**. Recorded in a soundproof room in a deliberately "plain" style, singing along with backing tracks. Takes were comped from 3–4 per song. 44.1 kHz/16-bit.
- **Annotation** [V C18]: monophonic MIDI with **onsets and offsets manually fine-tuned to the audio** (syllable-aligned), syllable/phoneme lyrics, and CSV of note and syllable timings. The rules are spelled out: pitch scoops are included in the note, the end of the syllable is the offset, vibrato counts as one note, and a melisma is split into notes. `metadata.json` has **tempo and time signature** for each song.
- **Licence** [V C18]: Zenodo 10.5281/zenodo.4785016, **CC BY-NC-SA 4.0**, 1.85 GB (v1.0, 2021-05-25). **Class (b)**. It is *excellent for rhythm/quantisation evaluation*: a known tempo and meter, near-score timing, and audio-aligned notes. That makes it the closest public analogue of "sung against the project tempo". It is a single pro singer with no amateur variability, and it is in `mirdata` [R].

### VocalSet (Wilkins, Seetharaman, Wahl, Pardo — Northwestern, ISMIR 2018) and Annotated-VocalSet
- **VocalSet** [V C19]: 10.1 h of a cappella singing by **20 professional singers**. The paper record says 11 M/9 F, while the data record says 9 M/11 F (inconsistent). Covers 17 techniques, among them vibrato, straight, breathy, vocal fry, trill, belt and lip trill [R for the full list], on 5 vowels, as scales, arpeggios, long tones and excerpts, with 3,560 files. Labels are technique, singer and vowel only. Zenodo 10.5281/zenodo.1442513 (v1.2), **CC BY 4.0**, about 6.0 GB (`VocalSet1-2.zip`) plus 2.1 GB (`VocalSet11.zip`).
- **Annotated-VocalSet** [V C20]: Faghih & Timoney 2022 (Applied Sciences 12(18):9257). Adds f0 contour, note onset/offset, inter-note transitions, note f0, MIDI pitch and lyrics. Zenodo 10.5281/zenodo.7061507, **CC BY 4.0**, 412 MB. A 2023 revision by Donaher (10.5281/zenodo.10200775, CC BY 4.0, 2.49 GB, VocalSet + corrected annotations) fixes missing files and notes. The annotation procedure is unverified (the MDPI page returned 403).
- **Class (a)**: CC BY 4.0, so both may be used to train shipped models (with attribution). Good for **robustness to technique**: breathy, fry, vibrato and trill give stress tests for f0 and segmentation. Scales and arpeggios give clean, regular rhythm for onset tests. These are professional voices, though.

### GTSinger (Zhang et al., Zhejiang Univ., NeurIPS 2024 D&B)
- [V C21]: **80.59 h, 20 professional singers, 9 languages** (zh, en, ja, ko, ru, es, fr, de, it), all four vocal ranges, studio-recorded. **Controlled comparisons of six techniques (mixed voice, falsetto, breathy, pharyngeal, vibrato, glissando)** with phoneme-level technique labels. **"Realistic music scores" with regular note durations** (musicxml), manual phoneme alignment (TextGrid), style labels and 16.16 h of paired speech. 2025-02 update: refined annotations for 7 of 9 languages.
- **Licence** [V C21]: `dataset_license.md` is **CC BY-NC-SA 4.0** plus an indemnity and "authorised by employer" agreement. HF `AaronZ345/GTSinger` is about 54.2 GB (last modified 2025-07-24); there is also Google Drive. **Class (b)**. Useful for testing glissando and vibrato handling against score-level notes, and register coverage (soprano to bass). The score notes are "regular durations", i.e. already quantised, but with alignment, so it gives *score-like* targets.

### M4Singer (Zhang et al., Zhejiang Univ./Huawei, NeurIPS 2022 D&B)
- [V C22]: **20 professional singers (SATB), 700 Chinese pop songs**, studio. "Elaborately annotated musical scores" (manually composed), with phoneme alignment. The total is ~29.8 h [R].
- **Licence** [V C22]: `dataset_license.md` says "**CC BY-NC-SA 4.0 (NonCommercial!)**" plus indemnity and authorisation clauses. Download is a Google Drive link in the README (repo last pushed 2022-12-29). **Class (b)**. Pro Mandarin singing with notes; secondary for Auralize (register coverage and pretraining research).

### Opencpop (Wang et al., Interspeech 2022)
- [V C23]: 100 Mandarin pop songs by **one professional female singer**, studio, 44.1 kHz. 3,756 utterances, ~5.2 h. Annotated with "utterance/note/phoneme boundaries and pitch types" (MIDI note per phoneme).
- **Licence** [V C23, archived licence page]: "available to download for **non-commercial purposes under a CC BY-NC-ND 4.0** License … If want to use it commercially, you are welcome to contact us". Access is via a Google Form and an e-mailed link. **The website `wenet.org.cn/opencpop/` returned 404 on 2026-10-05**, though Wayback has a 2025 capture. **Class (b)** (ND, so we cannot redistribute modified annotations).

### MLEnd Hums and Whistles (Queen Mary Univ. of London, 2022)
- [V C24, C25]: **6,611 recordings: 4,810 hums and 1,801 whistles**, of 8 well-known film/pop tunes (Potter, StarWars, Panther, Rain, Hakuna, Mamma, Showman, Frozen). Made by **236 interpreters** (students and "people like you and me"), with demographics (languages, nationality). HumTrans tallies it at 29.77 h [V C1]. Crowd-recorded on personal devices [R]. Kaggle total is 16.5 GB (v8, 2022-04-22); also downloadable via `pip install mlend`.
- **Annotation**: song label and interpretation type (hum or whistle) only. **No f0 or notes.** The melodies are copyrighted tunes, but the hums themselves are the participants' recordings.
- **Licence**: Kaggle shows **"Unknown"** [V C24]; the GitHub repo `MLEndDatasets/HumsAndWhistles` has no licence file [V]. The `mlend` loader package is MIT [V]. **Class (b)** (unclear). This is **the only sizeable public whistling corpus I found**, so it is the best source for whistle f0/note robustness tests, but GT notes would have to be created by us (e.g. Tony-assisted annotation of a subset for internal eval).

### MIR-1K (Hsu & Jang, NTHU MIR Lab, 2009/2010)
- [V C26]: **1,000 clips (4–13 s; 133 min total) from 110 Chinese karaoke pop songs, sung by 19 lab members (8 F, 11 M), "Most of the singers are amateur and do not have professional music training"**. Voice and accompaniment are on separate stereo channels (16 kHz [R]). **Manual pitch contours in semitones** (40 ms frames, 20 ms hop), unvoiced-frame types (stop, fricative/affricate, /h/, inhale), lyrics and vocal/non-vocal segments, plus spoken versions of the lyrics.
- **Availability/licence**: the official mirlab.org link is 404 (2026-10-05). The Wayback has `MIR-1K.zip` (2023, ~1.02 GB) [V C8]. A Zenodo re-upload (10.5281/zenodo.3532216, by a third party) is **restricted, with no licence** [V C26]. No licence statement found. **Class (b)**. Good for **frame-f0 eval on amateur singers** (isolated vocal channel) and unvoiced/breath detection. Not note-level.

### TONAS (COFLA / MTG-UPF, 2013)
- [V C27]: 72 a cappella flamenco excerpts (16 Deblas, 36 Martinete 1, 20 Martinete 2), about 30 s average. Varied singers and recording conditions, including percussion, clapping, background voices and noise. **Manual melodic (note) transcriptions** by the COFLA team and C. López-Gómez, plus f0 (per vocadito's table [V C16]).
- **Licence/access** [V C27]: Zenodo 10.5281/zenodo.1290722, **restricted access (request), no licence stated**. **Class (b)**. A melismatic and microtonal stress test only, far from Auralize's users.

### DAMP-S-AG: Digital Archive of Mobile Performances, Smule "Amazing Grace" (Smule/Stanford CCRMA, 2015)
- [V C28]: **17,582 solo performances from 17,576 different singers** of *one* song (Amazing Grace), sung on the Smule karaoke app on **mobile devices**, "singers varying in age, gender, geographic location". It ships the backing track (m4a) and **the backing-track MIDI**. Vocals are .m4a, about 18 GB; Zenodo record 10.5281/zenodo.3596940 (v1.0.0).
- **GT**: none per performance. Everyone sang against the *same* backing track and tempo, so the reference MIDI is an *approximate* time-aligned melody target (karaoke singers drift and ornament, and some transpose an octave). Treat it as weak labels.
- **Licence** [V C28 LICENSE.txt]: Smule Research Data License Agreement, which bars any "commercial purpose", incorporating the data "into any product or application", and redistribution. Zenodo tags it `other-nc`. **Class (b)**. The largest public *amateur-on-a-phone* singing corpus with a fixed tempo grid. Useful for zero-shot robustness, octave-choice statistics and tuning-drift statistics in research only. The DAMP family has more sets (e.g. DAMP-MVP, restricted) [V, Zenodo search].

### SingBAP (Häärä & Ramírez-Meléndez, MTG-UPF; Zenodo 2026-06-18)
- [V C29]: **14 participants: 7 inexperienced, 5 intermediate, 2 professional**. Each performance was captured **simultaneously by a 2017 MacBook Air built-in mic, an iPhone 14 Pro mic and a Behringer C-3 condenser**, in a UPF studio room, along with video, EMG, EEG and respiration. The exercises have *known interval patterns*: triad 1–3–5–3–1 on "ma-me-mi-mo-muu"; vowel scale 1–2–1–3–1–5–3–1; legato 1–3–5–8–7–5–4–2–1 on "ruu"; and an **octave glissando on a hummed "mm"**. Each was repeated over several reference pitches, in natural and **directed breathy** phonation. Inexperienced singers were recorded both before and after a short lesson.
- **Annotation**: f0 from CREPE (automatic, *not* GT) and Essentia/openSMILE features. There are no note labels, but targets are implied by the exercise pattern plus the reference pitch.
- **Licence** [V C29]: **CC BY 4.0**, 11.6 GB (v1.0.0). **Class (a)**. A **unique asset for mic-robustness evaluation**: the same take on laptop, phone and studio mics, beginners included, plus breathy and hummed glissando. Note-level GT would need light annotation (the interval patterns make it cheap).

### Dagstuhl ChoirSet (Rosenzweig et al., TISMIR 2020)
- [V C30, C31]: an **amateur vocal ensemble of 13 singers** ("from singers who had never sung in a choir before to a professional singer"). Two pieces (Bruckner *Locus Iste*, Hristov *Tebe Poem*) plus vocal exercises, in full-choir and quartet settings: 55 min 30 s over 81 takes. Per-singer **dynamic, headset (DPA 4066F) and larynx mics**, plus a stereo room mic. Annotations: **f0 from pYIN and CREPE** (automatic; manually validated only for 2 quartet recordings, from larynx-mic signals), **score-aligned MIDI notes** (onset, offset, pitch) and **manual beat annotations** (Sonic Visualiser tap-along, then refined).
- **Licence** [V C30]: Zenodo 10.5281/zenodo.4618287, **CC BY 4.0**, 5.1 GB (v1.2.3). **Class (a)**. Choral bleed on the close mics, but useful for amateur intonation and drift, headset-mic f0, and *beat-referenced* note timing.

### ESMUC Choir Dataset (Cuesta, UPF, 2022) and Choral Singing Dataset (Cuesta et al., ICMPC 2018)
- **ESMUC** [V C32]: 12 singers (undergraduate vocal-performance students), SATB, close-up mic per voice plus two room mics, three pieces (Schütz, Haydn, Heiller). **Manually corrected f0 contours and notes**. **CC BY 4.0**, 2.3 GB. **Class (a)**.
- **Choral Singing Dataset** [V C33]: 16 singers of the Anton Bruckner Choir (Barcelona), recorded in groups of four with individual cardioid close mics. Three pieces (Locus Iste, Niño Dios, El Rossinyol) with associated **MIDI files**. Singers followed a conductor video and could hear a **piano reference over headphones**. **CC BY 4.0**, 1.07 GB. **Class (a)**.
- Both are trained choral voices with bleed. They are mainly useful as permissively licensed *f0 and note training data* (a rare thing), less as amateur eval.

### MedleyDB (Bittner et al., ISMIR 2014) — Pitch Tracking / Melody subsets
- [V C34, C35]: the pitch-tracking subset has **103 solo monophonic stems with manually annotated f0** (including vocal stems). MedleyDB is "offered free of charge for **non-commercial research use only**". Each song is under **CC BY-NC-SA**, and access is by Zenodo permission request. **Class (b)**. A standard frame-f0 benchmark for vocals (professional studio stems).

### N20EM and N20EMv2 (Gu, Ou, Ong, Wang — NUS)
- **N20EMv2** [V C36]: audio plus lip video for "automatic music transcription from multimodal singing" (TOMM 2024). From `annotations.json` [V, computed]: **157 items (123 train / 16 valid / 18 test), 38,857 notes `[onset, offset, MIDI]`**, about 7.6 h of annotated span, pitch MIDI 40–73 (median 59). Zenodo 10.5281/zenodo.10814703, **CC BY-SA 4.0**, 11.5 GB. Code `guxm2021/SVT_SpeechBrain` is **Apache-2.0** [V]. Singer count, demographics, recording conditions and annotation procedure are unverified.
- **N20EM (v1)** [V C37]: audio, video and IMU for lyric transcription. **CC BY-NC-SA 4.0**, with "Commercial usage is strictly prohibited" (5.5 GB). Class (b).
- **N20EMv2 is class (a)**: CC BY-SA allows commercial use. Caveat: ShareAlike may be argued to attach to models trained on it (legally unsettled), so prefer it for eval or treat shipped weights as BY-SA. It is one of very few *note-annotated, commercially usable* solo-singing sets.

### SingStyle111 (Dai, Wu, Chen, Huang, Dannenberg — CMU, ISMIR 2023)
- [V C38]: **111 songs, 8 professional singers, 12.8 h**, English/Chinese/Italian, styles including bel canto, Chinese folk, pop, jazz and "children". Studio-dry mono at 44.1 kHz. Phrase-segmented, with lyrics, **performance MIDI** and scores with phoneme-level alignment, plus extracted f0 and loudness. The abstract says "freely available for research purposes". Download is via https://shuqid.net/singstyle111 (a Wix page whose terms I could not render). **Class (b)** (research-only per the abstract; exact licence unverified). Useful because it has *both* performance MIDI and score, i.e. expressive versus quantised targets.

### JVS-MuSiC (Tamaru, Takamichi, Tanji, Saruwatari — U. Tokyo, 2020)
- [V C39]: **100 singers** (the JVS speech-corpus speakers, i.e. not necessarily trained singers [R]). Each sings a common Japanese children's song ("katatsumuri"), with per-singer and cross-singer pitch- and tempo-normalised versions and the **Melodyne project files** used, plus one other children's song. Studio, 24 kHz, 0.6 GB on Google Drive, with key and tempo tags.
- **Terms** [V C39]: tags are CC BY-SA 4.0. Audio and Melodyne files are for academic research, non-commercial research ("including research conducted within commercial organizations") and personal use, with no redistribution. Commercial licences are offered separately. **Class (b)**. Interesting as **100 voices on one melody**, for octave/register choice and tuning-drift tests.

### Larynx Microphone Singer-Songwriter Dataset (Schwär et al., TISMIR 2024)
- [V C40]: over 3.5 h of popular songs by **4 amateur singers** with guitar; larynx mic plus clean close-up vocal mic plus guitar mics. **CC BY 4.0**, 5.9 GB. **Class (a)**. A larynx-mic track is a near-crosstalk-free f0 reference. Annotations are unverified.

### DALI v1/v2 (Meseguer-Brocal, Cohen-Hadria, Peeters — IRCAM, ISMIR 2018)
- [V C41]: a large set (5,358 songs in v1.0 [R]) of **automatically aligned** karaoke-style vocal notes and lyrics, with audio via YouTube. LICENSE.md is **CC BY-NC-SA 4.0**, and COPYRIGHT.txt says "free of charge for **non-commercial research use only**". **Class (b)**. Weak-label pretraining (research only). vocadito's authors call it unsuitable for evaluation [V C16].

### HSD — Hierarchical Singing annotation Dataset (2022)
- [V C42 abstract]: 68 YouTube pop songs. Note onset/offset/pitch/duration/lyric in an enhanced LRC format, made in two stages (score and lyrics-derived initial labels, then manual calibration against audio). Licence and availability unverified, audio YouTube. **Class (b)/(c)**.

### MIR-QBT (Roger Jang, MIR Lab) — query by *tapping*
- [V, downloaded and inspected from the Wayback copy C8]: **890 tapped queries** (8 kHz/8-bit mono wav) with **human-labelled tap onset times (ms)**, plus **136 reference MIDIs**. "All the queries start at the beginning of the reference midi files." The readme has **no licence statement**. **Class (b)**. A small amateur *rhythm-performance* corpus: it gives distributions of how non-musicians deviate in IOI from the notated rhythm, useful for tuning a quantiser's timing-noise model. It has no count-in or click, so it is not a perfect match.

### Others checked (lower relevance)
- **Vocal Imitation Set v1.1.3** (CC BY 4.0) [V C43], **Fine-grained Vocal Imitation Set** (763 imitations of 108 sound events, CC BY 4.0) [V C43] and **VocalSketch** (v1.0.4 CC BY 4.0; v1.1.2 "other-open") [V C43]: vocal imitations of *sound events*, not melodies. Class (a). More relevant to the Replicate/beatbox research tracks.
- **URSing** (Univ. Rochester; isolated solo vocals plus mix plus video; CC BY 4.0; 16.8 GB) [V C44]: no note labels found. Class (a) audio.
- **NUS-48E** (NUS sung and spoken lyrics; 12 singers × 4 songs, phoneme labels, no notes [R]): the original NUS page is gone (404) [V]. An anonymous 2026 Zenodo upload (10.5281/zenodo.19595152, creator "None") labels it CC BY 4.0 [V], which is **not authoritative**. Treat as (b)/unverified.
- **PopCS** (DiffSinger; Mandarin, single female singer, f0-oriented [R]): the download location and licence are not stated in the DiffSinger docs [V C45]. (b)/unverified.
- **Kiritan / Ofuton P / PJS** and other Japanese single-singer SVS corpora: custom terms, single professional singers [R], not verified. Low relevance.
- **Hum2Song (Zalo AI Challenge 2021)**: a Vietnamese QBH humming competition set, referenced by arXiv:2410.20352 [V C46]. Availability and licence unverified; probably competition-only. **(c)**.
- **AudioSet "Humming" and "Whistling" classes**: YouTube clips with weak labels (HumTrans counts AudioSet humming at about 1.2 h [V C1]). Labels are CC BY 4.0 [R]; audio is YouTube-only. Class (b)/(c); negligible value for notes.
- **SOLEA** ("Singing Onset Labels Extracted Automatically"; Fernández, Kirchhoff, Grosche, Serra, SMC 2025): an automatically score-aligned singing-onset dataset whose release the authors "plan" [V C47]. Release status unverified.
- **Seattle Singing Accuracy Protocol** (OSF aynmv): the project holds only the *stimuli* (model-voice prompts, 284 wavs) and MATLAB code, **not participants' recordings** [V C48]. Not a dataset of amateur singing.
- **Children's singing**: apart from Molina's 14 child recordings (currently unavailable), **I found no public, annotated corpus of children singing**. CSD is an adult professional singing children's songs. DAMP may contain children, but ages are not labelled [R].
- **Whistling**: apart from **MLEnd (1,801 whistles, no notes)** I found no whistling-melody dataset (arXiv, Zenodo and HF searches returned only dolphin/bird whistles) [V]. Whistle GT must be self-made.

## Recommended eval sets and training sets for Auralize

### Evaluation (research-licensed data is fine, since nothing ships)
| Purpose | Use | Notes |
|---|---|---|
| **Note-level, amateur singing** | **vocadito** (40 tracks; score against both annotators and report A1, A2 and A_max as its authors recommend) | Human ceiling: COnPOff F = 0.64, COnP F = 0.74 [V C16]. Phone/laptop mics. CC BY 4.0, so it can also sit in CI. |
| **Note-level, humming** | **HumTrans test**: Gupta et al.'s re-aligned 440-clip subset with *standard* `mir_eval` tolerances (50 ms onset, 50 cents, offset ratio 0.2 for COnPOff), **octave-aware and octave-invariant** | Do not use the official ±1-cent script. Map the `_D/_DD/_U` suffixes to octave shifts. Also report "Notes only" (pitch sequence ignoring timing, e.g. edit distance), because the GT timing is from the prompt. |
| **Note-level, untrained adults + children** | **Molina 2014** (request from the authors; NC) | It defined COn/COnP/COnPOff plus the split/merge/spurious error breakdown. Use its error categories in our reports even if we cannot get the data. |
| **Frame f0 on amateurs** | **MIR-1K** (manual semitone contours, isolated vocal channel) and **MIR-QBSH** pitch vectors (8 kHz sing + hum; Wayback copy), plus vocadito f0 | Report RPA, RCA (50 cents), octave-error rate and voicing recall / false alarm (MIREX melody metrics via `mir_eval.melody`). |
| **Mic robustness** | **SingBAP**: same take on a 2017 MacBook Air mic, an iPhone and a condenser | Use the condenser-mic f0 or notes (after manual checking) as reference and measure the degradation on laptop and phone. Includes beginners, breathy phonation and a hummed "mm" glissando. CC BY 4.0. |
| **Rhythm / grid quantisation** | **CSD** (tempo + meter + aligned notes), the **HumTrans** score MIDI (BPM known), **Dagstuhl ChoirSet** beats; **DAMP-S-AG** (one backing MIDI, 17.6k phone singers) for timing-deviation statistics; **MIR-QBT** tap-onset sequences for amateur IOI noise | Metric: % of notes landing in the correct grid cell after quantisation, plus onset F at 50 ms. Also an "exact Strudel pattern match" rate per bar. |
| **Technique stress tests** | **VocalSet** (breathy, fry, vibrato, trill), **GTSinger** paired technique and control (glissando, vibrato, breathy, falsetto) | Check that vibrato stays one note, glides do not split, and fry does not cause octave drops. |
| **Whistling** | **MLEnd** whistles (1,801) and hums (4,810) | **No labels.** Annotate a 100–200-clip subset in Tony for internal eval (licence "Unknown", so keep it internal). |
| **Unlabelled-hum consistency** | **CHAD** hums (multiple people humming the same fragment), MTG-QBH | Self-consistency: the transcriptions of the same fragment by different hummers should match after key and tempo normalisation. |

### Training models we might ship (licence must allow commercial use)
- **Labelled, CC BY / BY-SA** (all small or mismatched):
  - vocadito: keep as held-out eval rather than train
  - Annotated-VocalSet (professionals; scales and arpeggios give clean onsets)
  - N20EMv2 (about 38.9k notes; BY-SA caveat)
  - ESMUC and Dagstuhl ChoirSet (choral close mics, with bleed)
  - Choral Singing Dataset (score MIDI only)
- **Unlabelled, CC BY**: MTG-QBH (laptop-mic amateurs), SingBAP (laptop, phone and studio; beginners), LM-SSD (amateurs), URSing (isolated vocals) and VocalSet audio. Use them for self-supervised or pseudo-label training, e.g. pYIN/CREPE-based pseudo-notes filtered by agreement, or for augmentation such as noise and room impulse responses.
- **Not shippable** (NC/ND/custom): HumTrans, CHAD, MLEnd, CSD, GTSinger, M4Singer, Opencpop, MIR-ST500, MIR-1K, MIR-QBSH, DALI, MedleyDB, DAMP, JVS-MuSiC, SingStyle111, TONAS. They can still be used for *research* comparisons (e.g. "does fine-tuning on HumTrans help?") to decide what kind of data to collect for ourselves.
- **Practical implication**: a shippable humming/whistling note model probably needs **our own data**:
  - opt-in user corrections (Auralize's calibration loop)
  - owner/volunteer recordings
  - **synthetic** hums and whistles rendered from permissive MIDI melodies with known timing. Rendering means sine/formant hum synthesis with jitter, vibrato, glides, drift and breath noise, plus RIR and mic simulation.

  These all have exact aligned GT, which is exactly what the public hum corpora lack.

### Owner-recorded test set (recommended spec)
- **Who**: the owner plus 3–6 volunteers. Cover a low male voice (≤ E2–A3 range), a female voice and, if consent allows, a child. Include at least one self-described "can't sing" amateur. Use consent forms granting Auralize perpetual use. That makes the set class (a) for us.
- **What**: each phrase in three modes: hum ("mm" closed-mouth *and* "da/doo"), sing ("la" or lyrics) and whistle. The prompt set should be scored public-domain tunes plus targeted probes:
  - repeated same-pitch notes
  - leaps of a fifth or more
  - stepwise runs at fast tempo
  - triplets and swing-eighths
  - legato versus staccato
  - glides and portamento
  - sustained notes with vibrato
  - rests and breaths
  - very low and very high register
- **How**: record in the real Auralize flow, with a count-in at the project tempo (e.g. 80, 100 and 120 BPM), on the target laptop's built-in mic *and* a headset mic, in a normal room. Add one deliberately noisy take (fan or TV) per speaker.
- **GT**:
  1. Start from the prompt score.
  2. Correct onsets, offsets and pitch by hand in Tony or Sonic Visualiser.
  3. Keep *both* the "performed" notes, with continuous pitch in cents (as Molina and vocadito do), and the "intended" quantised score (grid position, scale degree).
  4. Store as JAMS or CSV plus the Strudel target string, so we can score at three levels: frame f0, performed notes (COn/COnP/COnPOff) and quantised pattern (grid-cell accuracy, exact-bar match).
- **Size**: about 30–60 phrases × 3 modes × 5 speakers (roughly 450–900 clips, 1–2 h) is enough to rank pipelines. Keep a frozen 20% as a never-tuned-on hold-out.


## References (Fork C)
- [C1] Liu et al., "HumTrans: A Novel Open-Source Dataset for Humming Melody Transcription and Beyond", arXiv:2309.09623 (v2 Oct 2023). https://arxiv.org/abs/2309.09623
- [C2] HumTrans dataset card (HF, license cc-by-nc-4.0, last modified 2023-09-26). https://huggingface.co/datasets/dadinghh2/HumTrans
- [C3] Gupta et al., "Dynamic HumTrans: Humming Transcription Using CNNs and Dynamic Programming", arXiv:2410.05455 (2024). https://arxiv.org/abs/2410.05455
- [C4] Corrected HumTrans labels + code (no licence file; pushed 2023-12-24). https://github.com/shubham-gupta-30/humming_transcription
- [C5] HumTrans official eval repo (no licence file; pushed 2023-09-26). https://github.com/shansongliu/HumTrans
- [C6] MIREX 2019 Query-by-Singing/Humming task page (corpus descriptions). https://www.music-ir.org/mirex/wiki/2019:Query_by_Singing/Humming
- [C7] MIREX 2006 and 2007 QBSH pages (2797-query version, .pv + .mid; ThinkIT 355/106). https://www.music-ir.org/mirex/wiki/2006:QBSH:_Query-by-Singing/Humming ; https://www.music-ir.org/mirex/wiki/2007:Query_by_Singing/Humming
- [C8] MIR Lab public corpora listing (live URL 404 on 2026-10-05; Wayback capture 2026-06-09) http://mirlab.org/dataset/public/ ; https://web.archive.org/web/20260609012331/http://mirlab.org/dataset/public/ ; Wayback CDX shows mir-qbsh-corpus.rar (2015), IOACAS_QBH.rar (2017), MIR-1K.zip (2023), MIR-QBT.zip and MIR-ST500_20201014.zip (2026-08-29).
- [C9] Wang & Jang, "An Improved QBSH System Using Melody and Lyrics Information", ISMIR 2010. https://ismir2010.ismir.net/proceedings/ismir2010-10.pdf
- [C10] MTG-QBH Zenodo record (CC BY 4.0). https://zenodo.org/records/1290712 ; https://www.upf.edu/web/mtg/mtg-qbh
- [C11] Molina et al. 2014 resources page and readme.txt (archived 2018). https://web.archive.org/web/2016/http://www.atic.uma.es/ismir2014singing/ ; http://web.archive.org/web/20180915102252/http://www.atic.uma.es:80/ismir2014singing/readme.txt
- [C12] Molina, Barbancho, Tardón, Barbancho, "Evaluation Framework for Automatic Singing Transcription", ISMIR 2014 (paper PDF on Zenodo). https://zenodo.org/records/1417729
- [C13] Amatov et al., "A Semi-Supervised Deep Learning Approach to Dataset Collection for Query-by-Humming Task" (CHAD), ISMIR 2023 / arXiv:2312.01092. https://arxiv.org/abs/2312.01092 ; https://github.com/amanteur/CHAD
- [C14] CHAD hummings subset on HF (cc-by-nc-4.0). https://huggingface.co/datasets/amanteur/CHAD_hummings
- [C15] vocadito Zenodo record (CC BY 4.0). https://zenodo.org/records/5578807
- [C16] Bittner et al., "vocadito: A dataset of solo vocals with f0, note, and lyric annotations", arXiv:2110.05580. https://arxiv.org/abs/2110.05580
- [C17] MIR-ST500 repo (no licence file; README + MIR-ST500_20210206/README; pushed 2026-03-05). https://github.com/york135/singing_transcription_ICASSP2021 ; paper: J.-Y. Wang & J.-S. R. Jang, "On the Preparation and Validation of a Large-Scale Dataset of Singing Transcription", ICASSP 2021.
- [C18] CSD: Children's Song Dataset, Zenodo (CC BY-NC-SA 4.0). https://zenodo.org/records/4785016
- [C19] VocalSet, Zenodo data record v1.2 (CC BY 4.0) https://zenodo.org/records/1442513 ; paper record https://zenodo.org/records/1492453
- [C20] Annotated-VocalSet (CC BY 4.0) https://zenodo.org/records/7061507 ; revised VocalSet & Annotated VocalSet (CC BY 4.0) https://zenodo.org/records/10200775 ; paper https://doi.org/10.3390/app12189257
- [C21] GTSinger repo + dataset_license.md (CC BY-NC-SA 4.0) https://github.com/AaronZ345/GTSinger ; HF https://huggingface.co/datasets/AaronZ345/GTSinger ; arXiv:2409.13832 https://arxiv.org/abs/2409.13832
- [C22] M4Singer repo + dataset_license.md (CC BY-NC-SA 4.0) https://github.com/M4Singer/M4Singer ; NeurIPS 2022 D&B abstract https://proceedings.neurips.cc/paper_files/paper/2022/hash/2de60892dd329683ec21877a4e7c3091-Abstract-Datasets_and_Benchmarks.html
- [C23] Opencpop homepage/licence/download (live site 404 on 2026-10-05; Wayback 2025 captures) https://web.archive.org/web/20250804025912/https://wenet.org.cn/opencpop/ ; https://web.archive.org/web/2025/https://wenet.org.cn/opencpop/liscense/
- [C24] MLEnd Hums and Whistles on Kaggle (license "Unknown", 16.5 GB, v8 2022-04-22) https://www.kaggle.com/datasets/jesusrequena/mlend-hums-and-whistles ; site https://mlenddatasets.github.io/hums_whistles/
- [C25] MLEnd HumsAndWhistles GitHub (attributes/demographics CSV; no licence) https://github.com/MLEndDatasets/HumsAndWhistles ; mlend PyPI (MIT) https://pypi.org/project/mlend/
- [C26] MIR-1K description (Zenodo third-party restricted record) https://zenodo.org/records/3532216
- [C27] TONAS Zenodo (restricted) https://zenodo.org/records/1290722 ; https://www.upf.edu/web/mtg/tonas
- [C28] DAMP-S-AG (Smule; README.txt + LICENSE.txt "Research Data License Agreement"; Zenodo other-nc). https://zenodo.org/records/3596940
- [C29] SingBAP (CC BY 4.0; README.md, METHODS.md). https://zenodo.org/records/20744738
- [C30] Dagstuhl ChoirSet (CC BY 4.0). https://zenodo.org/records/4618287
- [C31] Rosenzweig et al., "Dagstuhl ChoirSet: A Multitrack Dataset for MIR Research on Choral Singing", TISMIR 3(1), 2020. https://transactions.ismir.net/articles/10.5334/tismir.48
- [C32] ESMUC Choir Dataset (CC BY 4.0). https://zenodo.org/records/5848990
- [C33] Choral Singing Dataset (CC BY 4.0). https://zenodo.org/records/2649950
- [C34] MedleyDB Pitch Tracking Subset (restricted, Zenodo). https://zenodo.org/records/2620624
- [C35] MedleyDB terms of use ("non-commercial research use only"; CC BY-NC-SA per song). https://medleydb.weebly.com/downloads.html ; https://medleydb.weebly.com/description.html
- [C36] N20EMv2 (CC BY-SA 4.0) https://zenodo.org/records/10814703 ; code (Apache-2.0) https://github.com/guxm2021/SVT_SpeechBrain
- [C37] N20EM v1 (CC BY-NC-SA 4.0; "Commercial usage is strictly prohibited"). https://zenodo.org/records/7545968
- [C38] SingStyle111 paper record (abstract: "freely available for research purposes"). https://zenodo.org/records/10265401 ; https://shuqid.net/singstyle111
- [C39] JVS-MuSiC page (terms of use). https://sites.google.com/site/shinnosuketakamichi/research-topics/jvs_music ; arXiv:2001.07044
- [C40] Larynx Microphone Singer-Songwriter Dataset (CC BY 4.0). https://zenodo.org/records/20287765
- [C41] DALI repo (LICENSE.md CC BY-NC-SA 4.0; COPYRIGHT.txt non-commercial research only). https://github.com/gabolsgabs/DALI
- [C42] HSD: A hierarchical singing annotation dataset, arXiv:2209.15640. https://arxiv.org/abs/2209.15640
- [C43] Vocal Imitation Set https://zenodo.org/records/1340763 ; Fine-grained VIS https://zenodo.org/records/3538534 ; VocalSketch https://zenodo.org/records/13862 , https://zenodo.org/records/1251982
- [C44] URSing (CC BY 4.0). https://zenodo.org/records/6404999
- [C45] DiffSinger PopCS docs. https://github.com/MoonInTheRiver/DiffSinger/blob/master/docs/README-SVS-popcs.md
- [C46] "An approach to hummed-tune and song sequences matching" (Hum2Song Zalo AI Challenge 2021), arXiv:2410.20352. https://arxiv.org/abs/2410.20352
- [C47] Fernández et al., "Refining Audio-to-Score Alignment for Singing Voice Transcription", SMC 2025 (Zenodo paper record). https://zenodo.org/records/15838731
- [C48] Seattle Singing Accuracy Protocol OSF project (stimuli + code only). https://osf.io/aynmv/
- [C49] HumTrans ICASSP 2024 version, DOI 10.1109/ICASSP48485.2024.10445818. https://doi.org/10.1109/icassp48485.2024.10445818
