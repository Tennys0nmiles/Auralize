# A12: How people vocally imitate instruments, and how machines decide which instrument a voice is imitating

Fork A of research topic 03 (instrument choice + presets). Scope: **Part A, items 1–2 only.**
Compiled 2026-10-05.

**Evidence tags used throughout**
- **[V]** I read the primary source myself (PDF, repo or dataset page). The URL is in the references.
- **[S]** Taken from a secondary or metadata source: an abstract via OpenAlex/HAL/arXiv API, or a dataset or model card. The full text was not read.
- **[O]** Our own analysis of released data (scripts were run in this session on the public VocalSketch CSVs).
- **[R]** Recalled or inferred and **not verified** in this session. Treat as a hypothesis.

Process note: the session's shared WebSearch budget (200 calls) ran out partway through. After that, lookups went through the arXiv, OpenAlex, HAL, Zenodo, Hugging Face and GitHub (core) APIs only. Items I could not reach this way are marked **unverified** in §6.

---

## 0. Decision-relevant takeaways (short version)

1. **Identifying the instrument from a voice is hard for humans too.** In VocalSketch, listeners hearing an imitation of one of 40 acoustic instruments picked the right one out of 10 (9 random same-subset distractors) **45%** of the time when the imitator had heard the instrument. When the imitator only got the instrument's *name*, which is the Perform-mode situation, it was **35%**. Chance is 10% [V][1]. Our re-analysis of the released trials gives **59% / 51%** at *family* level. Errors land in the same family about twice as often as chance (26% vs 14%) [O][2].
2. **Some cues survive vocal imitation; others don't.** Pitch and tempo are reproduced in *absolute* terms. Brightness/sharpness is only reproduced *relative to the imitator's own voice*. Onsets are collapsed into about two categories (abrupt vs gradual) [V/S][10]. Sung pitch is biased toward each person's habitual pitch, while whistled pitch is more precise [S][28]. So **register needs per-user normalisation**, and **fine attack time is not a usable cue. Coarse attack class and duration/decay are.**
3. **Imitators keep only a few category-specific features** rather than mimicking the whole sound [V][9]. Typical features are timing of elements for impulsive and repeated sounds, and voicing/F0 for stationary sounds. Articulatory "source types" are robustly detectable from audio:
   - phonation: 96.8% cross-validated accuracy [S][17]
   - supraglottal myoelastic vibration (lip/tongue buzz): 90.8%
   - turbulence: 89.0%
   - Helgason's taxonomy adds whistled and percussive sources [S][18].

   These map naturally onto instrument families (§1.6).
4. **Machines are roughly at human level on the instrument subset, coarsely.** Retrieval within VocalSketch's acoustic-instrument category among 20 candidates:
   - TL-IMINET MRR 0.462
   - AudioSet VGGish features with no imitation training 0.459, rising to **0.545** after one extra positive and one negative imitation from the user [V][33]
   - a 20-way SVM classifier 35.5% top-1 (chance 5%) [V][31]

   The 2024 JKU dual encoder (AudioSet-pretrained MobileNetV3 plus contrastive fine-tuning) reaches MRR 0.631 on coarse VimSketch retrieval [V][34]. In the 2025 QVIM challenge, the eval-set MRR of all entries was 0.21–0.36, and dev-set leaders overfitted badly [V][35].
5. **Zero-shot CLAP for "a person imitating a trumpet" has no published evaluation that I could find.** LAION-CLAP weights are Apache-2.0 and already exist as ONNX for transformers.js. The quantised audio encoder is 34 MB and runs about 63 ms per 10 s window on the target laptop [V][55,56,68], so it is cheap to test. A ready-made apples-to-apples protocol exists: VocalSketch ships every human trial's distractor IDs (§2.7).
6. **Context is a strong, cheap prior.**
   - Track-role prediction (main melody / sub melody / pad / riff / accompaniment / bass) reaches 87% from MIDI and 84% from audio on ComMU [S][48].
   - Assigning instruments to notes from pitch range alone ("zones") gets 57% on 5-instrument pop vs 42.5% majority; an LSTM using context gets 74–77% [V][50].
7. **Personalisation consistently helps.**
   - User-based vocal-percussion classifiers reach 0.83–0.90 accuracy vs 0.725 for a user-agnostic HMM [V][44].
   - Imitation feedback adds +0.05–0.10 MRR [V][33].
   - SynthAssist-style relevance feedback re-weights features [V][41].

   Top-3 suggestions with learned preferences are well supported.
8. **Dataset/use-case mismatch to watch for.** VocalSketch told imitators to **avoid conventional onomatopoeia** ("meow") [V][1], and VocalImitationSet reused that protocol [V][3]. Auralize users will often use "tame" onomatopoeia ("ting ting", "doo", "wah-wah"). Public data under-represents this, so syllable/phoneme cues must come from elsewhere (phoneme recognisers, per-user calibration).
9. **Piano and guitar are among the least recognisable imitations** (10-way: 0.14 and 0.19 when the imitator heard the sound) [O]. Yet they are among the most common presets. For them, rely on priors, context and user choice, not acoustic matching.

---

## 1. Item 1: Human studies

### 1.1 General findings on vocal imitation (non-instrument referents)

| Study | Design | Key result | Tag |
|---|---|---|---|
| Lemaitre & Rocchesso 2014, JASA 135:862–873 [8] | Mechanical and synthesized sounds ranging from identifiable to unidentifiable. Imitations and verbalisations were used as cues in a **9-alternative forced choice** (9AFC) | Verbal descriptions work only when the source is identifiable. **Imitation accuracy does not depend on identifiability** and was "as high as with the best verbalizations". VocalSketch's summary: imitations were "no more effective than descriptive language when the sound source is identifiable by name" but "much more effective" otherwise [1] | S (abstract via HAL) + V (summary in [1]) |
| Lemaitre, Dessein, Susini, Aura 2011, Ecol. Psych. 23(4) [12] | Free categorisation of imitations of 12 kitchen sounds | Listeners categorised imitations like the referents (as summarised in [1] and [9]) | V (as cited in [1]) |
| Lemaitre, Houix, Voisin, Misdariis, Susini 2016, PLoS ONE 11(12):e0168167 [9] | 32 referents (products and mechanical interactions). 10 lay imitators. Yes/no category task against same-morphology distractors (d′) | The best imitations matched the auditory sketches, and sometimes the referents. Examples: an impulsive "switch" imitation reached d′=1.9 (88%) and a stationary interaction d′=2.4 (95%). Complex profiles did poorly. Acoustic distance did not predict success. "Instead of trying to reproduce the referent sound as accurately as vocally possible, vocal imitations focus on a few important features, which depend on each particular sound category." **No single imitator was best at everything** | V (PDF read) |
| Lemaitre, Jabbari, Misdariis, Houix, Susini 2016, JASA 139(1):290–300 [10] | Pure tones and narrowband noises crossing pitch, tempo, sharpness and onset. 2 expert + 2 lay imitators | 1) Pitch and tempo reproduced in **absolute** value. 2) Sharpness **transposed into the imitator's register**: matched either to one formant or to the overall spectral balance. 3) Onsets **categorised into two discrete morphological profiles**; the 2015 abstract says onsets were "ignored or imitated with crescendos". Conclusion: speakers "may not imitate accurately absolute dimensions of timbre" | S (abstracts via OpenAlex and HAL) |
| Lemaitre et al. 2017, PLoS ONE, "Rising tones and rustling noises" [11] | Vocalisations combined with gestures | Vocalisations try to reproduce features faithfully; gestures carry one salient feature metaphorically (pitch maps to height) | S |
| Bordonné et al. 2020, JASA [29] | Imitations of synthesised sounds carrying known "invariants" | Imitators highlight salient elements that partly correspond to the invariants | S |

### 1.2 Imitation of musical instruments specifically

**VocalSketch (Cartwright & Pardo, CHI 2015) [1][2] [V]**

Corpus:
- 240 audio concepts in four subsets: **acoustic instruments (40, "primarily orchestral", single notes on C at an instrument-appropriate octave, from the University of Iowa MIS)**, commercial synthesizers (40 Logic Pro factory presets), single synthesizer (40), everyday (120).
- Two imitation tasks: (a) hear a recording, then imitate; (b) see only a **text label** (for example "trumpet"), imagine the sound, then imitate.
- Imitators were told to avoid conventional onomatopoeia; whistles, clicks and mouth noises were allowed.
- 4,429 included imitations (2,418 recording-stimulus, 2,011 label-stimulus) from 185 MTurk workers.
- Recognition: 9,174 identifications by 329 workers in a **10-way forced choice** (the true item plus 9 random distractors from the same subset; chance 0.10).

Human 10-way accuracy, mean (SD):

| Subset | Imitator heard the recording | Imitator saw only the name |
|---|---|---|
| Acoustic instruments | **0.45 (0.18)** | **0.35 (0.16)** |
| Commercial synthesizers | 0.42 (0.18) | 0.29 (0.19) |
| Single synthesizer | 0.54 (0.22) | n/a |
| Everyday | 0.80 (0.17) | 0.68 (0.20) |

Free-text description accuracy (everyday subset only) was far lower: 0.23 / 0.27. Failures were often "similar or more general" concepts (horn vs boat horn).

**Our re-analysis of the released VocalSketch trials [O]** (`identifications.csv`, acoustic-instrument rows, training trials excluded):
- Recording stimulus: n=831 trials, exact 0.451. Name stimulus: n=842, exact 0.357. These reproduce the paper's numbers.
- **Family-level hit** (chosen item in the target's family, using our 7-family grouping): **0.594** (recording) and **0.513** (name).
- Among errors, a same-family choice occurred in **26.1% / 24.2%** of trials, vs **13.7% / 13.6%** expected from the distractors actually shown.

Family confusion matrix (rows = target family, columns = chosen family). Each cell is observed % with chance % given the options shown in brackets:

| Imitator heard → | brass | wind | bowed | plucked | mallet | metal | wood/shaken | n |
|---|---|---|---|---|---|---|---|---|
| brass | **61** (17) | 17 (13) | 5 (9) | 2 (16) | 4 (14) | 10 (18) | 2 (14) | 84 |
| wind | 22 (9) | **62** (20) | 10 (9) | 2 (15) | 3 (15) | 1 (20) | 1 (11) | 102 |
| bowed | 17 (10) | 15 (12) | **54** (17) | 2 (14) | 7 (14) | 5 (19) | 0 (14) | 82 |
| plucked | 5 (9) | 6 (12) | 6 (11) | **57** (21) | 9 (13) | 9 (21) | 8 (13) | 126 |
| mallet | 6 (9) | 11 (11) | 6 (9) | 13 (15) | **52** (20) | 11 (22) | 0 (13) | 127 |
| metal | 5 (10) | 11 (12) | 8 (10) | 10 (14) | 9 (13) | **52** (28) | 5 (13) | 186 |
| wood/shaken | 1 (9) | 2 (13) | 0 (9) | 4 (13) | 3 (13) | 9 (22) | **81** (22) | 124 |

| Name only → | brass | wind | bowed | plucked | mallet | metal | wood/shaken | n |
|---|---|---|---|---|---|---|---|---|
| brass | **65** (17) | 8 (10) | 5 (8) | 1 (15) | 12 (15) | 8 (21) | 1 (14) | 86 |
| wind | 28 (10) | **41** (19) | 7 (9) | 10 (13) | 6 (14) | 4 (20) | 5 (14) | 107 |
| bowed | 14 (9) | 17 (11) | **31** (16) | 10 (15) | 11 (14) | 12 (20) | 6 (14) | 84 |
| plucked | 5 (10) | 7 (11) | 4 (9) | **56** (22) | 9 (14) | 12 (20) | 6 (13) | 128 |
| mallet | 10 (9) | 8 (12) | 3 (9) | 12 (13) | **42** (21) | 23 (21) | 2 (15) | 125 |
| metal | 3 (9) | 2 (13) | 2 (9) | 5 (14) | 14 (15) | **65** (27) | 9 (14) | 188 |
| wood/shaken | 4 (10) | 4 (11) | 2 (9) | 5 (14) | 15 (15) | 22 (18) | **48** (23) | 124 |

What the matrices show:
- **Sustained families blur into each other.** Wind is mistaken for brass 22–28% of the time, and bowed for brass/wind 14–17%.
- **Struck/plucked families are more separable from sustained ones.**
- **When imitators work from a name only, bowed strings collapse** (31%).

Our 7-family grouping (brass, wind, bowed, plucked incl. piano/guitar, mallet, metal, wood/shaken) is an analysis convenience. It is not a proposed label space; item 3 is the parent's.

Per-instrument human 10-way accuracy [O] (about 20 trials per cell, so the 95% CI is roughly ±0.2):

| Family (our grouping) | Instrument (VocalSketch label) | 10-way acc., heard recording (n) | 10-way acc., name only (n) | Most frequent wrong choice (recording / name) |
|---|---|---|---|---|
| bowed | viola (bowed) | 0.55 (22) | 0.23 (22) | trombone (2) / guitar (2) |
| bowed | violin (bowed) | 0.45 (20) | 0.24 (21) | alto sax (3) / violin (plucked) (2) |
| bowed | cello (bowed) | 0.45 (20) | 0.10 (21) | viola (bowed) (2) / clarinet (3) |
| bowed | bass (bowed) | 0.40 (20) | 0.30 (20) | tuba (4) / tuba (2) |
| brass | trumpet | 0.64 (22) | 0.52 (21) | flute (2) / vibraphone (sustained) (3) |
| brass | tuba | 0.55 (20) | 0.52 (21) | cello (plucked) (2) / trombone (3) |
| brass | trombone | 0.41 (22) | 0.52 (21) | trumpet (3) / violin (bowed) (2) |
| brass | horn | 0.25 (20) | 0.70 (23) | alto sax (4) / trumpet (2) |
| mallet | crotale | 0.64 (22) | 0.19 (21) | guitar (3) / windgong (3) |
| mallet | marimba (hit with a rubber mallet) | 0.57 (21) | 0.29 (21) | thaigong (2) / vibraphone (sustained) (3) |
| mallet | vibraphone (sustained) | 0.38 (21) | 0.33 (21) | flute (4) / tuba (2) |
| mallet | orchestra bells | 0.36 (22) | 0.40 (20) | trumpet (2) / vibraphone (bowed) (2) |
| mallet | vibraphone (bowed) | 0.35 (20) | 0.20 (20) | bass (bowed) (2) / guiro (2) |
| mallet | xylophone | 0.29 (21) | 0.41 (22) | cello (plucked) (3) / trombone (2) |
| metal | hihat | 0.57 (21) | 0.15 (20) | woodblock (2) / tambourine (2) |
| metal | crash cymbal (choked) | 0.50 (20) | 0.40 (20) | hihat (2) / crash cymbal (hit with a stick) (4) |
| metal | crash cymbal (bowed) | 0.50 (20) | 0.38 (21) | viola (bowed) (3) / crash cymbal (hit with a stick) (2) |
| metal | thaigong | 0.38 (21) | 0.59 (22) | flute (2) / guitar (2) |
| metal | crash cymbal (mallet roll) | 0.35 (20) | 0.32 (22) | vibraphone (bowed) (2) / crash cymbal (choked) (3) |
| metal | windgong | 0.25 (20) | 0.35 (20) | cello (plucked) (3) / horn (2) |
| metal | chinese cymbal (hit with a stick) | 0.22 (23) | 0.50 (22) | piano (2) / crash cymbal (choked) (2) |
| metal | triangle | 0.20 (20) | 0.29 (21) | crash cymbal (hit with a stick) (2) / orchestra bells (5) |
| metal | crash cymbal (hit with a stick) | 0.14 (21) | 0.40 (20) | chinese cymbal (hit with a stick) (4) / crash cymbal (choked) (4) |
| plucked | viola (plucked) | 0.60 (20) | 0.35 (20) | bass (plucked) (2) / guitar (2) |
| plucked | violin (plucked) | 0.55 (22) | 0.30 (20) | woodblock (3) / cello (plucked) (3) |
| plucked | cello (plucked) | 0.50 (20) | 0.43 (21) | crash cymbal (hit with a stick) (2) / bassoon (2) |
| plucked | bass (plucked) | 0.41 (22) | 0.58 (24) | cello (plucked) (5) / crash cymbal (mallet roll) (2) |
| plucked | guitar | 0.19 (21) | 0.26 (23) | horn (3) / cello (plucked) (4) |
| plucked | piano | 0.14 (21) | 0.30 (20) | cello (plucked) (5) / violin (plucked) (3) |
| wind | alto sax | 0.45 (20) | 0.27 (22) | flute (3) / piano (2) |
| wind | bassoon | 0.43 (21) | 0.15 (20) | trumpet (3) / tuba (3) |
| wind | oboe | 0.43 (21) | 0.25 (20) | flute (3) / horn (3) |
| wind | clarinet | 0.40 (20) | 0.38 (24) | trumpet (4) / trombone (3) |
| wind | flute | 0.40 (20) | 0.67 (21) | alto sax (3) / horn (2) |
| wood/shaken | castanet | 1.00 (20) | 0.38 (21) | - / marimba (hit with a rubber mallet) (2) |
| wood/shaken | tambourine (shake roll) | 0.86 (21) | 0.40 (20) | crash cymbal (choked) (1) / crash cymbal (hit with a stick) (2) |
| wood/shaken | guiro | 0.64 (22) | 0.20 (20) | woodblock (2) / marimba (hit with a rubber mallet) (3) |
| wood/shaken | woodblock | 0.60 (20) | 0.71 (21) | clave (3) / violin (plucked) (1) |
| wood/shaken | clave | 0.55 (20) | 0.10 (20) | woodblock (2) / marimba (hit with a rubber mallet) (3) |
| wood/shaken | tambourine | 0.52 (21) | 0.14 (22) | crash cymbal (choked) (2) / chinese cymbal (hit with a stick) (4) |

Observations [O]:
- **Easy:** castanet, tambourine roll, trumpet, guiro, woodblock and the pizzicato strings are most recognisable from imitations of heard recordings.
- **Hardest:** **piano (0.14)**, **guitar (0.19)**, struck crash cymbal, triangle and horn.
- **Imitating from the name helps a few instruments with strong conventions:** horn 0.70, woodblock 0.71, flute 0.67, thai gong 0.59, plucked bass 0.58. This plausibly reflects conventional vocal stereotypes ("toot", "doo-doo" bass) [R: interpretation].
- **Name-only imitation hurts others:** bowed cello 0.10, clave 0.10, tambourine 0.14, hi-hat 0.15, bassoon 0.15.

**VocalImitationSet (Kim, Ghei, Pardo, Duan, DCASE 2018) [3][4] [V]**
- 11,242 recordings, of which 5,601 are quality-vetted imitations, covering 302 AudioSet classes.
- References are Freesound clips, about 10 per class (one imitated), recording stimulus only, same MTurk protocol as VocalSketch.
- Experts rated each imitation 0–100 for similarity (mean 60.3).
- **Music: 65 classes, 1,247 vetted imitations, 646 originals.** [O, counting from the released tables:]
  - percussion 329, plucked strings 210, woodwind 118, keyboard 114, brass 100, bells 95, bowed 77
  - plus orchestra, bagpipes, harmonica, theremin, choir, singing bowl, ensemble, accordion, didgeridoo, scratching, harp.
- **Classes include** electric guitar, bass guitar, acoustic guitar, strum, steel/slide guitar, guitar tapping, electric piano, Hammond and electronic organ, Mellotron, sampler, drum machine, cowbell, crash, hi-hat, bass drum, snare roll, rimshot, tabla, timpani, glockenspiel, marimba/xylophone, vibraphone, tubular bells, ukulele, banjo, mandolin, sitar and zither.
- The paper reports no human recognition test, only quality ratings.

**Mehrabi, Dixon, Sandler 2017, JASA 141(2):783–796 [13] [S]**
- 19 experienced musicians/producers imitated 44 synthesised sounds carrying ramp or 2/5 Hz modulation envelopes on pitch, loudness and spectral centroid, singly or in pairs.
- "Experienced musicians can imitate pitch, loudness, and spectral centroid accurately", and accuracy was largely preserved when two features were combined.
- Data on Zenodo (CC BY 4.0) [13].
- Caveat: participants were musicians, not amateurs.

**Mehrabi, Dixon, Sandler 2019, PLoS ONE (percussion) [14] [S]**
- 14 musicians imitated 30 drum sounds in 5 categories (cymbals, hats, kicks, snares, toms).
- The imitated sound got the highest similarity rating for **16 of 30**. For snares and toms, some sounds were judged most similar regardless of which one was imitated.
- An auditory-image similarity measure predicted ratings better than purely temporal or spectral features.
- Earlier: a dataset of 420 imitations of 30 drum samples (Mehrabi et al. 2016, AES IMP workshop, as cited in [3]) [V: citation only].

### 1.3 Articulatory and phonetic primitives (SkAT-VG and related)

SkAT-VG ("Sketching Audio Technologies using Vocalizations and Gestures") was an EU FP7 FET project, Jan 2014 – Dec 2016. Partners: IUAV Venice (coordinator), IRCAM, KTH, Genesis [S][23].
- **Helgason 2014** (KTH, SkAT-VG) [S][18] classified imitation productions by **sound source type: turbulent, myoelastic, whistled, percussive**, crossed with **initiation**: pulmonic, glottalic or velaric, each egressive or ingressive.
- **Friberg, Lindeberg, …, Lemaitre, Ternström 2018, JASA** [S][17] predicted three articulatory categories from audio, using 84 features and an MLP ensemble. Data: 4 professional imitators and 4 lay speakers, annotated by phoneticians. Cross-validated accuracy: **phonation 96.8%, supraglottal myoelastic vibration 90.8%, turbulence 89.0%**. A reduced set of 22 features gave similar results.
- **Marchetto & Peeters 2015, DAFx** [S][19] estimated 6 morphological categories (up, down, up/down, impulse, repetition, stable) from imitations of synthesiser sounds. Accuracy: 55.1% for an HMM on standard descriptors, 70.8% for a discrete HMM on slope symbols, and **83.6%** for compact morphological descriptors. The figure of 1,329 samples drawn from an 8,000-imitation SkAT-VG database comes from a search snippet and was not seen in the abstract [S/unverified count].
- A 2017 CMMR follow-up (SI-PLCA + HMM primitives for sound categories) was not readable via HAL. **Results unverified** [20].
- **Rocchesso, Mauro, Drioli 2016, JAES** [S][21] showed that prototype vocal sounds can organise a synthesiser's sonic space in 2-D while staying perceptually distinct.
- **Del Piccolo & Rocchesso 2016** [S][22] catalogue non-speech-voice interfaces for retrieval, synthesis control and sound design.
- Released corpus: Lemaitre's PLoS imitations, CC0, 146 MB [V][9].

**Beatboxing production.** Proctor et al. 2013 (JASA, real-time MRI) [S][27]: a beatboxer used **ejectives and clicks absent from his native languages**, alongside many speech mechanisms. The authors propose a unified phonetic-musical formalism. Stowell & Plumbley's 2008 beatboxing-style report is **unverified** (not found via OpenAlex).

### 1.4 Syllables, vocables and sound symbolism for instruments

- **Tabla bols.** Patel & Iversen 2003, ICPhS [V][24]. Eight vocables and their strokes were recorded from 6 professional players. Acoustic properties of the strokes are mirrored in the vocables:
  - spectral centroid ↔ formant centroid (Tin vs Tun)
  - amplitude decay rate
  - timing between consonant releases (Tra/Kra)
  - F0
  - aspiration shifting low/high energy balance (Ta vs Dha)

  **7 naive non-Hindi listeners** matched vocables to strokes above chance for 3 of 4 pairs (p<0.0001). The exception, Tra–Kra, differed only in inter-impact timing.
- **Guitar timbre and vowels.** Traube & Lavoie 2008, JASA [S][25]: guitar tones are "consistently associated with different types of vowels" depending on plucking position and angle. Timbre words such as open, round, thin, nasal and hollow derive from these phonetic gestures, via a comb-filter spectral envelope emphasising formant regions. So **vowel quality is a credible proxy for the brightness of plucked strings**.
- **Scat / nonsense-syllable singing.** Sundberg 1994, Phonetica [S][26]: 11 orchestra musicians singing instrumental themes chose syllables with phonetic coherence ("duda duda dudaa"). Syllable choice "is used for conveying information about grouping": articulation such as slurs, staccato and micropauses. Implication: **consonant choice encodes articulation (legato vs detached), not necessarily instrument identity.**
- **Cross-linguistic ideophones.** Iwasaki et al. 2007, cited in [9]: English and Japanese listeners rated Japanese ideophones similarly. [V: citation only]
- **"Tame" vs "wild" imitations** (Rhodes 1994, cited in [9]). Onomatopoeia are constrained by a language's phonology, while wild imitations are not. The public QBV datasets deliberately collect *wild* imitations [1].
- **Not found / unverified:** studies of Japanese onomatopoeia for instrument timbre; empirical studies of a cappella "mouth trumpet" / "vocal bass" technique; any study measuring which instrument people *intend* when they hum a melody in a production context. **The last is the largest gap for Auralize.**

### 1.5 Pitch and register precision of amateur voices

- **Belyk, Johnson, Kotz 2018, R. Soc. Open Sci.** [S][28]:
  - Sung notes are **systematically biased toward each individual's habitual pitch**.
  - Whistled imitations are **more precise** than sung ones.
  - People who sing more precisely also whistle more precisely.
- Lemaitre et al. 2016 [10]: pitch is reproduced in absolute terms by both experts and lay imitators (experts more accurately).
- Implication [R, design inference]: a hummed "bass line" may be sung only modestly lower than the same user's melodies. Register must therefore be judged **relative to the user's comfortable range** (calibrate by asking for the lowest and highest comfortable notes) and to the other tracks. Octave placement of the output should be decided by role, not by sung pitch.

### 1.6 Cue-by-cue synthesis (what can carry instrument identity)

| Cue | What the evidence says | Usable as an identity cue? | Implementation note |
|---|---|---|---|
| **Register / pitch** | Pitch reproduced absolutely [10][13]. Sung pitch biased to habitual range; whistling more precise [28] | **Yes, relative to the user's range.** It separates bass/low-brass/low-string roles from lead roles; within a user's range it is a weak family cue | Normalise against per-user calibration. Combine with role and context priors (§2.5) |
| **Attack / onset sharpness** | Onsets imitated least faithfully: "ignored or imitated with crescendos", or binarised into two profiles [10]. Morphological profile classes are automatically recognisable at 83.6% [19] | **Only as a 2–3-way class** (impulsive/plucked vs swelling/sustained) | Derive from consonant onset (plosive /t k p d/ vs nasal/vowel onset) and envelope slope. Do not regress fine attack time |
| **Sustain / decay, note length** | Decay rate mirrored in tabla vocables [24]. Duration and timing of elements are critical for impulsive and repeated sounds [9] | **Yes, strong for struck/plucked vs blown/bowed** | Short "dit/ting/plink" notes → plucked/mallet/bell. Long "aah/ooh/mmm" → pad/strings/winds/organ |
| **Brightness / sharpness / centroid** | Transposed into the imitator's register (relative only) [10]. Musicians follow centroid *changes* accurately [13]. Vowel ↔ guitar timbre [25]. Formant centroid tracks drum brightness [24] | **Relative only** | Use vowel formants (F2, centroid) z-scored within the user's own vowel space. "ee/i" bright vs "oo/u" dark |
| **Articulation (syllables, consonants)** | Syllables convey grouping and articulation [26]. Syllable-level labels give the most informative embeddings for vocal-percussion classification [44] | **Yes for articulation; moderate for identity.** Beatbox phonemes are strongly tied to drum classes (kick /b p/, snare /k ts pf/, hat /t ts/ — boxeme conventions per [44]; specific mappings [R]) | A small phoneme/syllable recogniser is a valuable front end. Expect per-user variation (§2.6) |
| **Source type** (phonation / myoelastic / turbulence / whistle / clicks) | Robustly classifiable, 89–97% [17]. Helgason's 4 source types [18]. Clicks and ejectives in beatboxing [27] | **Yes, likely the strongest family cue** [R, inference] | Lip buzz/raspberry ("bwaaa", "brrr") → brass/growl synth. Turbulence (hiss, "tss", "shh") → hats/shakers/breathy flute/noise pads. Whistle → flute/piccolo/sine-ish lead. Clicks/pops → percussion/plucks. Voiced hum (nasal "mmm") → organ/pad/soft lead |
| **Vibrato / modulation** | Musicians reproduce 2–5 Hz pitch/loudness/centroid modulation [13]. No study isolates vibrato as an identity cue | **Weak** [R]: more an expression parameter to carry through. Possibly suggests strings, voice or sax | Detect and render as an expression parameter. Do not lean on it for identity |
| **Nasality** | No verified study. AudioSet defines "Humming" as sound emerging from the nose [61] | **Unknown** [R] (folk mapping: kazoo, oboe, muted trumpet) | Treat as a weak learned feature. Validate on user data |
| **Pitch glides ("wah-wah", "weeoo")** | Glides and siren-like time variation make imitations *more* recognisable; the single-synthesizer subset with strong modulation scored highest of the synth subsets [1] | **Yes for "special" timbres** (slide guitar, trombone glissando, theremin, synth lead with portamento, wah effect) [R] | Use F0 contour features. A "wah" (formant sweep at constant F0) is distinct from a pitch glide |

---

## 2. Item 2: Computational approaches to "which instrument is this voice imitating?"

### 2.1 Classifiers trained on vocal-imitation data

| System | Data / protocol | Result | Tag |
|---|---|---|---|
| Zhang & Duan (MLSP 2015; JAES 2016) | VocalSketch, recording-stimulus imitations. Half the concepts train the stacked autoencoder; the other half are used for 20-way classification within category (10 imitations/concept, 10-fold CV). Method: stacked autoencoder features + RBF SVM | **Acoustic instruments: 35.5% top-1**, MRR 0.544 (chance 5%). Commercial synths 23.5%. Single synth 43.0%. Everyday 27.5% (60-way) | V (thesis Table 3.2) [31] |
| Same setup, Timbre Toolbox (472 descriptors) + SVM, after Blancas & Janer 2014 | same | Acoustic instruments **27.0%**, MRR 0.511 | V [31] |
| Pishdadian, Kim, Seetharaman, Pardo (DCASE 2019) | VimSketch: 542 references, 12,543 imitations. kNN / cosine retrieval over representations | **2DFT-of-CQT and scale-rate features beat all deep representations** (VGGish, M-VGGish, TL-IMINET) at every database size, even at their worst settings | V [7] |
| Marchetto & Peeters (DAFx 2015) | SkAT-VG imitations, 6 morphological classes | 83.6% | S [19] |
| Friberg et al. (JASA 2018) | 3 articulatory categories | 89.0–96.8% | S [17] |
| Greif et al. (DCASE 2024), auxiliary step | Supervised class pretraining of MN on VimSketch imitations | Raised fine-grained MRR (0.476 → 0.513) but slightly hurt coarse retrieval | V [34] |
| Delgado et al. (SMC 2022): beatbox → 4 drum classes | AVP (28 participants, 9,778 boxemes) + LVT (20 participants, 841). **User-based** kNN on learned embeddings | Participant-wise accuracy **0.899** (syllable-supervised CNN embeddings) vs 0.812 (instrument-supervised) vs **0.725 for a user-agnostic GMM-HMM speech-recognition baseline** | V [44] |

No public classifier is trained specifically to output *instrument family from a vocal imitation*. The closest are VocalSketch-trained models evaluated per category [31] and VimSketch-trained retrieval encoders [34][35].

### 2.2 Query-by-vocal-imitation (QBV) retrieval

| System | Train → test, protocol | MRR (and R@k) | Tag |
|---|---|---|---|
| IMISOUND (Zhang & Duan, ICASSP 2016) | VocalSketch, unsupervised SAE features + DTW/KL. Within category, 20 candidates | Acoustic instruments **0.425** (thesis Table 4.1); best unsupervised variant 0.437 | V [31] |
| SYMM-IMINET (WASPAA 2017) / **TL-IMINET** (TASLP 2019) | VocalSketch, half the concepts for training. Within category, 20 candidates. TL-IMINET pretrains the imitation tower on language ID and the reference tower on UrbanSound8K | **TL-IMINET acoustic instruments 0.462**, commercial synths 0.349, everyday 0.246, single synth 0.390 (paper numbers as tabulated in [33]). Fusion with IMISOUND up to about 0.53 (thesis Table 4.1; garbled PDF extraction, so read with care) | V [33], V* [31] |
| TL-IMINET on VocalImitationSet, fine-grained (within class, about 10 candidates) | trained on VocalSketch | MRR 0.356, R@1 0.151, R@2 0.278 (chance MRR ≈ 0.18) | V [3] |
| **M-VGGish** (Kim & Pardo, ICASSP 2019): AudioSet VGGish intermediate layers, **no imitation training** | VocalSketch test half, within category | Acoustic instruments 0.409–0.459 (VGGish-2s best) | V [33] |
| M-VGGish + **one positive and one negative feedback imitation** | same | Acoustic instruments **0.545** (+0.087). All categories improve by +0.08 to +0.10 | V [33] |
| CR-IMINET (Vroom!, CHIIR 2020) | VimSketch, 10-fold, about 52 candidates | 0.348 | V [32][34] |
| 2DFT of CQT (handcrafted) | VimSketch coarse / VIS fine | 0.309 / 0.489 | V [34] |
| **Greif et al. 2024**: dual MobileNetV3 (EfficientAT mn10_as) + NT-Xent | VimSketch coarse, 10-fold (about 52 candidates) | **0.631 ± 0.027**, R@1 0.479. Without any imitation training (AudioSet embeddings + cosine): 0.295 | V [34] |
| same | VocalSketch → VocalImitationSet fine-grained | **0.513** (with supervised pretraining), R@1 0.313 | V [34] |
| **QVIM 2025 baseline** (= Greif et al.) | trained on VimSketch; QVIM DEV (20 SFX classes) | README: MRR 0.2726, NDCG 0.6463 (random 0.0444; 2DFT 0.1262) | V [35] |

**QVIM 2025** (AES AIMLA, London, 8–10 Sep 2025) [V][35]:
- Task: query sound effects by vocal imitation. The DEV/EVAL data was released afterwards as "MR20VI" on Zenodo (CC BY-SA 4.0). DEV has 20 SFX classes (DogBarks, CarHorn, Rip, Footsteps, …) and **no musical instruments**; 985 imitations, 121 references [V][36].
- Final ranking was by **subjective** evaluation on a larger set.
- Official results (images on the challenge site):

| Team (alphabetical in objective table) | MRR dev | MRR eval | NDCG dev | NDCG eval | Subjective MOS | Subjective MRR | Rank |
|---|---|---|---|---|---|---|---|
| MobileNet baseline | 0.282 | 0.326 | 0.646 | 0.658 | 62.5 | 0.468 | – |
| Aalto University | 0.303 | 0.345 | 0.660 | 0.664 | 54.7 | 0.382 | 3 |
| Chung (individual) | 0.310 | **0.359** | 0.653 | 0.660 | 61.8 | 0.435 | 2 |
| Fraunhofer IDMT | 0.960 | 0.206 | 0.723 | 0.517 | 49.8 | 0.313 | 5 |
| HEAD acoustics | 0.975 | 0.335 | 0.949 | 0.712 | 52.3 | 0.351 | 4 |
| JKU Linz | 0.265 | 0.282 | 0.632 | 0.613 | 46.5 | 0.290 | 7 |
| Passion Lab / U. Piraeus | 0.595 | 0.256 | 0.803 | 0.646 | 45.0 | 0.299 | 6 |
| **QMUL (winner)** | 0.299 | 0.348 | 0.646 | 0.643 | **68.5** | **0.549** | 1 |

Lessons:
- **Dev-set MRRs near 0.96–0.98 collapsed on eval** (overfitting to the small dev set).
- The simple baseline's MOS (62.5) beat 5 of 7 entries.
- Improvements over a well-pretrained encoder are small. The winner, Bhattacharjee, Plachouras, Chang, Benetos (QMUL; tech report arXiv 2608.19174, Aug 2026), used a **shared MobileNetV3 with joint contrastive + semi-hard-negative triplet loss**; the negatives were drawn from VocalSketch's *excluded* imitations. Its reported dev MRR is 0.2932. A frozen CED-base + linear head reached 0.2876 [S][37]. The system is deployed at thatsoundslike.me [S].
- Aalto's class-aware mixture-of-experts (MobileNetV3 + PANNs + PaSST + BEATs) reports MRR 0.3191 in its own write-up; the protocol likely differs from the official 0.303 dev [S][38].

Precursors:
- Blancas & Janer 2014 (AES 53rd): Freesound retrieval from voice imitations via clustering and SVM [S][39].
- Roma & Serra 2015 (WAC): a browser microphone query demo for Freesound [S][40].

### 2.3 Zero-shot text–audio models

- **No published evaluation found** of CLAP (or similar) on vocal-imitation datasets, or with prompts like "a person imitating a trumpet with their voice". QVIM lists CLAP as an allowed pretrained model, but no CLAP result appears in the materials I could access [V: absence within checked sources only]. **Treat zero-shot CLAP accuracy on imitations as unknown.**
- Candidate models and licences (details in §3): LAION-CLAP (`clap-htsat-unfused`, `larger_clap_music_and_speech`, `larger_clap_music`), Apache-2.0 weights on HF, with **ONNX conversions for transformers.js** (Xenova). MS-CLAP: code MIT, but weights licensing is inconsistent (MS-PL on HF vs CC-BY-3.0-US on Zenodo).
- Engineering notes [V for sizes/runtimes, R for design]:
  - Prompts are fixed (one per preset or family, plus "imitation" paraphrases), so their **text embeddings can be precomputed offline**. Only the audio encoder ships (34 MB q8 / 118 MB fp32).
  - Measured on the target laptop by a sibling agent: **~63 ms per 10-s window (q8, 4 threads)**, ~77 ms fp32 [68].
  - Text prompts may help most when phrased as **target-instrument** text matched against audio ("trumpet") rather than "imitation of trumpet". Whether the voice-to-instrument domain gap defeats this must be measured (§2.7).
- **AudioSet taggers as "imitation-mode" detectors.** AudioSet has classes for Humming (/m/02fxyj), Whistling (/m/01w250), Beatboxing (/m/02cz_7), Singing, Yodeling and others [V][61]. AudioSet-trained taggers (EfficientAT MIT, PANNs, CED Apache-2.0) can therefore route a take: beatbox → drum pipeline, whistle → high-register lead/flute candidates, hum → sustained-voice candidates. They will mostly *not* say "trumpet" for a voice [R].

### 2.4 Rule- and descriptor-based approaches

- Evidence that simple descriptors are competitive: 2DFT/scale-rate beats deep embeddings for kNN QBV [7]; the 2DFT reaches 0.489 fine-grained MRR vs 0.513 for the best deep system [34]; Timbre-Toolbox+SVM gets 27% vs 35.5% for learned features [31].
- **SynthAssist** (Cartwright & Pardo, NIME 2014) [V][41]:
  - 7 features (pitch, loudness, inharmonicity, clarity, spectral centroid, spread, kurtosis), each as an absolute and a self-standardised time series (14 total)
  - weighted DTW distance
  - **relevance feedback that re-weights features** (inverse std of rated items) and averages relevant examples (prioritised shape averaging)

  This is a direct template for "descriptor time series + DTW + learn the weights from the user".
- Lemaitre's results (§1.6) imply weighting **relative** spectral features, onset *class*, and timing/decay patterns over absolute timbre.

### 2.5 Musical-context cues (role, register, other tracks)

| Work | What it does | Result | Licence / asset | Tag |
|---|---|---|---|---|
| Track Role Prediction of Single-Instrumental Sequences (Han, Lee, Ko; ISMIR 2023 LBD; arXiv 2404.13286) | 6 roles (main melody, sub melody, pad, riff, accompaniment, bass) from one track | **MusicBERT-base 87.1% (symbolic); PANNs + AFF 84.3% (audio)**, ComMU balanced 500/role | ComMU dataset **CC BY-NC-SA 4.0** (research only); ComMU code MIT | S [48][49] |
| Automatic instrumentation by part separation (Dong, Donahue, Berg-Kirkpatrick, McAuley; ISMIR 2021) | Assign each note of a keyboard "mixture" to an instrument | Pop (Lakh MIDI, 5 instruments: piano, guitar, bass, strings, brass): **zone/pitch-range baseline 57.1%**, online LSTM 74.1%, offline BiLSTM 77.2% (majority class guitar 42.5%). Game (NES) 50–65% | code MIT (salu133445/arranger, last push 2023-06) | V [50] |
| MMM (Ens & Pasquier 2020) | Track-level and bar-level infilling with instrument control | no instrument-prediction metric | official code not located; Apache-2.0 reimplementation (AI-Guru/MMM-JSB) | S [51] |
| Multitrack Music Transformer (Dong et al., ICASSP 2023) | Multitrack generation with instrument tokens | could score P(instrument \| other tracks) [R: our idea] | MIT | S [52] |
| Composer's Assistant (Malandro, ISMIR 2023) | T5-like multitrack MIDI infilling in REAPER; "trained only on permissively-licensed MIDI files" | – | MIT, last push 2025-06 | S [53] |
| SampleMatch (Lattner 2022) | Rank drum samples by fit to a partial mix (contrastive) | listening test agreed with scores (details not read) | code/licence unverified | S [54] |

Implication [R, design]: even without any timbre evidence, **role (from register relative to other tracks, note density, polyphony, rhythmic regularity) narrows the choice a lot**. Bass role → acoustic/electric/synth bass. Pad role → strings/pad/organ. Main melody → lead family chosen by imitation cues. ComMU-style role labels map naturally onto Strudel sound categories (the parent's item 3).

### 2.6 User-in-the-loop suggestions and preference learning

- **Imitation feedback** (Kim & Pardo 2019) [V][33]: a second positive imitation plus a "not like this" imitation of the top wrong result raises MRR by 0.05–0.10 in every category. Using the *raw* wrong result as the negative (instead of an imitation of it) **hurts** (−0.03 to −0.07).
- **Relevance-feedback weighting** (SynthAssist) [V][41]. Not quantitatively evaluated in the NIME paper.
- **Vroom! user study** (CHIIR 2020) [V][32]: 100 MTurk workers per engine.
  - QBV had significantly better ease of use than text search (p=0.032).
  - Satisfaction was higher for hard-to-describe categories: synth p≈8e-10, also musical sounds, nature and tools at p<0.1.
  - Satisfaction was *lower* than text for animals, human sounds and office sounds.
  - Users needed fewer search trials but played more candidates.
- **Per-user models** (Delgado 2022/2023) [V][44][46]: "user-based algorithms are essential to better model individual differences in vocalisation styles". User-based 0.83–0.90 vs user-agnostic 0.725 (participant-wise, 4 drum classes).
- **Interactive ML tooling.** Wekinator (Fiebrink) trains mappings from a few user examples: GPL-2.0, last push 2024-01 [V][67]. Social-EQ (Cartwright & Pardo, ISMIR 2013) crowdsourced a map from descriptor words to EQ curves [S][42], a precedent for learning word→timbre mappings.
- **Commercial reference.** Vochlea Dubler 2 converts voice to MIDI in real time and lets users **"train Dubler 2 to trigger samples or drum racks, based on your own percussive input sounds"**. It outputs MIDI; the user picks instruments in the DAW. One-time price $99 [V][66].

### 2.7 A cheap, apples-to-apples machine evaluation that the public data already supports

`identifications.csv` in VocalSketch stores, for every human trial, the **9 distractor IDs actually shown** [V][2]. Any scorer can therefore be run on exactly the same 10-way trials as the humans:
- CLAP zero-shot (text-to-audio or imitation-to-reference)
- a QVIM/Greif-style encoder
- descriptor rules

It can then be reported against the human 0.45 (recording stimulus) and 0.35 (name stimulus), at instrument and family level. The **name-stimulus imitations (403 for acoustic instruments) are the closest public analogue to Perform mode** (an imitator voicing an intended instrument from its name). The parent's item 4 may want to adopt this. Licences: VocalSketch CC BY 4.0 [V][2]. Iowa MIS references are redistributed by VocalSketch [V][2]; the Iowa licence is a Part B question.

### 2.8 Generative and other recent work (adjacent; mostly relevant to Replicate mode)

- **Sketching With Your Voice** (Caren et al., SIGGRAPH Asia 2024) [S][62]: a vocal-tract model plus Rational Speech Acts reasoning generates human-like imitations.
  - Human-likeness: preferred over a feature-matching baseline; preferred over real human imitations about 25% of the time.
  - Phonetic-feature correlation with humans: r²=0.81.
  - Scope excludes music. Repo has no licence.
- **Sketch2Sound** (Adobe/Northwestern 2024) [S][63]: DiT conditioned on loudness, brightness and pitch curves from a vocal imitation plus text. No code found.
- **TRIA** (O'Reilly et al., ISMIR 2025) [S][64]: beatbox/tapping → drum audio in a chosen kit timbre. Code MIT, weights in repo. The paper's models were trained on a MUSDB18-HQ subset; the licence implications for weights are unverified [R].
- **DDSP / Tone Transfer** (Magenta; code Apache-2.0) [V][65]: timbre transfer from voice to a trained instrument model. The specific Tone Transfer instrument list is unverified [R].

---

## 3. Reusable assets (Part A scope)

| Asset | Type | Licence (as stated by source) | Last release / commit | Size | CPU runtime | ONNX / JS / WASM | Ship? |
|---|---|---|---|---|---|---|---|
| VocalSketch v1.0.4 [2] | dataset: 40 acoustic-instrument + 40 synth-preset + 40 single-synth + 120 everyday references; ~4.4k vetted imitations + set2 (401 more acoustic-instrument imitations); human identification trials | **CC BY 4.0** (Zenodo). GitHub repo has no licence file | Zenodo 2015-01-09; GitHub push 2018-05-23 | 2.0 GB | n/a | n/a | Eval/training OK with attribution. References: Iowa MIS + Logic presets (redistributed "with permission"); everyday references not included |
| VocalImitationSet v1.1.3 [4] | dataset: 302 AudioSet classes, 5,601 vetted imitations, 2,985 Freesound refs; **65 music classes / 1,247 imitations** | **CC BY 4.0** (Zenodo). GitHub "Other". Freesound refs keep **per-file licences** (credit CSV has no licence column) | 2018-08-06 | 7.6 GB | n/a | n/a | Imitations OK. **References: check each Freesound licence** (some may be NC) |
| VimSketch [5] | VocalSketch + VIS combined: 542 refs, 12,543 imitations | **CC BY 4.0** | 2019-03-18 | 4.5 GB | n/a | n/a | as above |
| Fine-grained VIS [6] | 763 imitations of 108 events (multiple refs per class) | CC BY 4.0 | 2019-11-12 | 419 MB | n/a | n/a | eval |
| MR20VI (QVIM 2025 DEV/EVAL) [36] | 20 SFX classes; DEV 985 imitations / 121 refs; EVAL | **CC BY-SA 4.0** | 2025-10-27 | 240 + 210 MB | n/a | n/a | Eval. ShareAlike implications for trained weights unclear |
| Lemaitre PLoS imitations [9] | 320 imitations of 32 product/interaction sounds | **CC0** | 2016-07-12 | 146 MB | n/a | n/a | yes |
| Mehrabi synthesized-feature imitations [13] | 19 musicians × 44 stimuli + features | CC BY 4.0 | 2017-02-06 | 21 MB | n/a | n/a | eval |
| AVP dataset [45] | 28 participants, 9,778 boxemes, 4 drum classes | CC BY 4.0 | 2021-06-28 | 231 MB | n/a | n/a | yes (drum side) |
| QVIM baseline code [35] | PyTorch Lightning dual-MN training | **No licence file** | 2025-05-11 | small | – | – | No (ask authors) |
| Greif et al. QBV code + **checkpoints** [34] | code + 13 checkpoints (MN, 10 coarse folds, fine-grained, VocalSketch120) | **No licence file** | release v1.0.0 2024-08-28; push 2025-09-05 | ~36–40 MB each | MN10 backbone; see EfficientAT | not provided (PyTorch; exportable [R]) | **Research only, with permission** |
| EfficientAT (mn04…mn20, dymn) [59] | AudioSet-pretrained CNN taggers/encoders | **MIT** | weights v0.0.1 2022-11-17; push 2024-11-20 | mn10_as 19.7 MB (4.88 M params, 0.54 GMAC/10 s); mn04 4.1 MB | not measured here [R: tens of ms/10 s] | none shipped; plain CNN, ONNX export expected to work [R] | Yes |
| CED tiny/mini/small/base [58] | AudioSet taggers (ViT, ensemble distillation) | HF weights **Apache-2.0**; GitHub code **GPL-3.0** | HF 2026-03-30; GitHub 2026-03-20 | ONNX: tiny 6.7 MB, mini 10.9 MB, base 86.9 MB | target laptop, ORT 4 threads, 10 s clip: **tiny ~25 ms, mini ~30 ms, small ~53 ms, base ~179 ms** [68] | **ONNX on HF** | Yes (Apache weights; GPL code fine under AGPL) |
| PANNs [60] | AudioSet CNNs | code MIT; weights **CC BY 4.0** (Zenodo) | weights 2019-12-15 | Cnn14 327 MB | – | community ONNX [R] | Yes (attribution) |
| LAION-CLAP [55][56] | text–audio contrastive | code **CC0-1.0**; HF weights **Apache-2.0** | repo push 2025-05-15; HF 2023 | Xenova ONNX audio encoder 34 MB (q8) / 118 MB; text 127 MB (q8); larger_clap_music_and_speech audio 78 MB (q8) | **~63 ms / 10 s (q8), ~77 ms fp32**, 4 threads, target laptop [68] | **ONNX + transformers.js** (Xenova) | Yes |
| MS-CLAP [57] | text–audio contrastive | code **MIT** (repo archived 2024-09-18); weights **MS-PL on HF but CC-BY-3.0-US on Zenodo** (inconsistent) | weights 2023-09-25 | 2023 weights 690 MB | – | none | **Caution**: licence inconsistent; MS-PL is reportedly GPL-incompatible [R] |
| M-VGGish [33] | QBV via VGGish intermediate layers | code MIT; VGGish weights Apache-2.0 [R] | 2020-07-10 | – | – | – | Yes (historical baseline) |
| TL-IMINET / CR-IMINET | Siamese QBV | TL-IMINET trained model "not publicly available" [V][33]; CR-IMINET code unverified | – | – | – | – | No |
| SynthAssist [41] | method (features + DTW + relevance feedback) | paper only | 2014 | – | trivial | reimplement in JS | method reuse |
| arranger (automatic instrumentation) [50] | LSTM/Transformer part separation | MIT | 2023-06-26 | – | small LSTM [R] | – | Yes (pop model trained on Lakh MIDI; Lakh licence is a separate question [R]) |
| MMT [52] / Composer's Assistant [53] | multitrack symbolic models | MIT / MIT | 2024-03 / 2025-06 | – | – | – | Yes (code); check training-data terms |
| ComMU [49] | role-labelled MIDI dataset | **CC BY-NC-SA 4.0** | 2023-04 | – | – | – | **Research/eval only** |
| Wekinator [67] | interactive ML tool | GPL-2.0 | 2024-01-15 | – | – | Java | Concept reuse |
| TRIA [64] | beatbox → drum audio | code MIT; weights in repo (training-data licence unverified) | 2026-06-05 | – | GPU-oriented [R] | – | Check weights licence |
| DDSP [65] | timbre transfer | Apache-2.0 | 2026-09-29 | – | – | DDSP-VST exists | (Replicate-mode adjacent) |
| AudioSet ontology [61] | class list (Humming, Whistling, Beatboxing, …) | unverified (I believe CC BY-SA 4.0 [R]) | – | small | – | – | yes |

---

## 4. Implications for Auralize's Perform mode (input to the parent's items 3–4)

**Recommended scoring pipeline.** A design proposal; the components are evidenced above, the combination is ours.
1. **Mode routing.** An AudioSet tagger (CED-tiny ONNX, ~25 ms) decides humming / whistling / beatboxing / singing-with-syllables. Beatbox goes to the drum pipeline (user-calibrated per [44]); the rest go to pitched-instrument choice.
2. **Interpretable cue features** per note and per phrase (§1.6):
   - source type (phonation / myoelastic / turbulence / whistle / click)
   - onset class (plosive vs soft)
   - note duration and decay
   - relative brightness (vowel F2/centroid z-scored per user)
   - register relative to the user's calibrated range
   - glide/vibrato presence
   - syllable identity (small phoneme recogniser) for "tame" onomatopoeia ("ting", "doo", "wah", "bwa")
3. **Render-and-compare QBV score** [R, our idea]. Notes and timing are already transcribed, so each candidate preset can be rendered *playing the same notes* (Strudel/superdough offline). The imitation is then compared with each rendering in a QBV embedding space: a Greif/QVIM-style dual encoder, or failing that AudioSet embeddings, which already give MRR ≈0.30–0.46 without imitation training [33][34]. This removes melody mismatch from the comparison and mirrors VocalSketch's "same pitch" references.
4. **Zero-shot CLAP score.** Text embeddings for every preset/family are precomputed and the quantised audio encoder runs at ~63 ms/10 s. Its value is **unknown until measured** (§2.7).
5. **Context prior.** The role classifier (bass / main melody / pad / riff / accompaniment) uses register relative to other tracks, note density and the project's existing instrumentation. Pitch-range zones alone give +15 points over the majority class [50]; role prediction reaches 84–87% [48].
6. **User prior.** Accepted and rejected suggestions update per-user weights: Bayesian/logistic re-weighting à la SynthAssist [41]. An optional "not like this" re-imitation can be used as negative feedback, which works better than labelling the wrong result [33].
7. **Output.** Show the **top-3 families or presets**. Human data suggest the right *instrument* is top-1 only about 35–45% of the time even for people, but family-level is substantially better and top-3 is the realistic target [1][O].

**Expected failure cases (evidence-based)**
- **Sustained blown/bowed/brass confusion.** Wind→brass 22–28%, bowed→brass/wind [O]. Expect "doo" melodies to land arbitrarily among flute, sax, strings and trumpet unless the user expresses a buzz (myoelastic → brass), breath (turbulence → flute) or a bow-like swell.
- **Piano and guitar** are barely recognisable from imitations (0.14–0.30) [O]. Choose them from role, genre or project context and from user defaults.
- **Register compression.** Users sing near their habitual pitch [28], so "low" relative to the absolute scale is unreliable without calibration.
- **Attack detail is lost** [10]. Plucked vs struck vs bowed onsets cannot be distinguished finely; only impulsive vs gradual.
- **Synth timbres.** Commercial-synth imitations are the hardest category for humans and models (0.42/0.29 human; 23.5% classifier) [1][31]. "Bwaaa" could mean a brass section, a sawtooth lead or a growl bass. Use context and top-3.
- **Distribution shift.** Datasets of "wild" imitations collected under "avoid onomatopoeia" instructions [1] vs users' conventional onomatopoeia. Crowd-worker mics resemble our users' setups (a positive), but no dataset covers *intended-instrument melodic phrases* recorded against a beat.
- **Personal idiosyncrasy.** Different imitators excel at different sounds [9]; user-agnostic models underperform user-based ones [44].
- **Small-set overfitting.** QVIM dev-set "wins" of 0.96 MRR fell to 0.21–0.34 on eval [35]. Keep a held-out user set.

---

## 5. Open questions (Part A scope)

1. Zero-shot CLAP accuracy on VocalSketch acoustic-instrument imitations under the human 10-way protocol (§2.7). Cheap to run on CPU; not yet done.
2. Is there any dataset of people voicing *melodies* for an *intended instrument*, as opposed to imitating a single note of a heard recording? None found. Auralize may need to collect one (prompted protocol: "hum this as a trumpet / as a bass / as a pad").
3. Can models trained on VimSketch (whose Freesound references carry mixed per-file licences, possibly including NC) ship in a commercial-OK app? Weights-as-derivative is legally unsettled. Filtering references to CC0/CC-BY via Freesound API lookups would be the conservative route.
4. How much does a phoneme/syllable recogniser add for "tame" onomatopoeia ("ting", "wah", "doo")? Not studied in the instrument context. Delgado's results for drums suggest a lot [44].
5. Do role/context priors (from the other tracks in the user's project) dominate acoustic cues in practice? This needs a user study with real projects.

---

## 6. Verified vs recalled / unverified (summary)

**Verified from primary source [V]:**
- VocalSketch paper numbers and dataset contents (plus our own re-analysis [O])
- VocalImitationSet paper and data tables
- Greif et al. 2024 tables
- the Zhang thesis tables (Table 4.1 extraction is garbled; read with care)
- Kim & Pardo 2019 tables
- Vroom! paper basics
- QVIM site, baseline README and official result images
- MR20VI contents
- Patel & Iversen 2003
- Lemaitre 2016 PLoS
- SynthAssist features
- Dong et al. 2021 table
- Delgado 2022 table
- all GitHub/HF/Zenodo licences, dates and sizes listed in §3

**Secondary (abstract/metadata) [S]:** Lemaitre & Rocchesso 2014; Lemaitre 2016 JASA; Lemaitre 2017; Mehrabi 2017/2019; Friberg 2018; Helgason 2014; Marchetto & Peeters 2015; Traube & Lavoie 2008; Sundberg 1994; Proctor 2013; Belyk 2018; Bordonné 2020; Track Role Prediction; ComMU; MMM; MMT; Composer's Assistant; SampleMatch; Sketch2Sound; TRIA; Sketching With Your Voice; Bhattacharjee 2026 (numbers from the arXiv HTML via fetch); Aalto ensemble (Zenodo).

**Unverified / recalled [R]:**
- Stowell & Plumbley 2008
- SkAT-VG CMMR 2017 results; the 1,329-sample count in Marchetto & Peeters
- Japanese onomatopoeia-for-instrument studies
- a cappella instrument-imitation studies
- Humtap; the Tone Transfer instrument list
- CR-IMINET code availability
- VGGish weight licence
- AudioSet ontology licence
- ONNX exportability of EfficientAT/PANNs
- licence status of TRIA weights
- the GPL-incompatibility of MS-PL
- all "implication" rows marked [R]

---

## 7. References

1. Cartwright, M., Pardo, B. "VocalSketch: Vocally Imitating Audio Concepts." CHI 2015, pp. 43–46. doi:10.1145/2702123.2702387. PDF: https://interactiveaudiolab.github.io/assets/papers/cartwright_pardo_chi2015.pdf
2. VocalSketch Data Set v1.0.4. Zenodo https://zenodo.org/records/13862 (CC BY 4.0); GitHub https://github.com/interactiveaudiolab/VocalSketchDataSet
3. Kim, B., Ghei, M., Pardo, B., Duan, Z. "Vocal Imitation Set: a dataset of vocally imitated sound events using the AudioSet ontology." DCASE 2018 Workshop. https://interactiveaudiolab.github.io/assets/papers/DCASE2018_Kim.pdf
4. Vocal Imitation Set v1.1.3. Zenodo https://zenodo.org/records/1340763 (CC BY 4.0); GitHub https://github.com/interactiveaudiolab/VocalImitationSet
5. VimSketch Dataset. Zenodo https://zenodo.org/records/2596911 (CC BY 4.0); https://interactiveaudiolab.github.io/resources/datasets/vimsketch.html
6. Fine-grained Vocal Imitation Set. Zenodo https://zenodo.org/records/3538534 (CC BY 4.0)
7. Pishdadian, F., Kim, B., Seetharaman, P., Pardo, B. "Classifying Non-speech Vocals: Deep vs Signal Processing Representations." DCASE 2019. https://dcase.community/documents/workshop2019/proceedings/DCASE2019Workshop_Pishdadian_51.pdf
8. Lemaitre, G., Rocchesso, D. "On the effectiveness of vocal imitations and verbal descriptions of sounds." JASA 135(2):862–873, 2014. doi:10.1121/1.4861245. HAL: https://hal.science/hal-01448925v1
9. Lemaitre, G., Houix, O., Voisin, F., Misdariis, N., Susini, P. "Vocal Imitations of Non-Vocal Sounds." PLoS ONE 11(12):e0168167, 2016. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0168167 ; data (CC0): https://zenodo.org/record/57468
10. Lemaitre, G., Jabbari, A., Misdariis, N., Houix, O., Susini, P. "Vocal imitations of basic auditory features." JASA 139(1):290–300, 2016. doi:10.1121/1.4939738 (abstract via https://api.openalex.org/works/doi:10.1121/1.4939738). Earlier ASA abstract: JASA 137:2268 (2015), https://hal.science/hal-01256126v1
11. Lemaitre, G., Scurto, H., Françoise, J., Bevilacqua, F., Houix, O., Susini, P. "Rising tones and rustling noises: Metaphors in gestural depictions of sounds." PLoS ONE 2017. doi:10.1371/journal.pone.0181786
12. Lemaitre, G., Dessein, A., Susini, P., Aura, K. "Vocal imitations and the identification of sound events." Ecological Psychology 23(4):267–307, 2011. https://inria.hal.science/hal-00717963v1
13. Mehrabi, A., Dixon, S., Sandler, M. "Vocal imitation of synthesised sounds varying in pitch, loudness and spectral centroid." JASA 141(2):783–796, 2017. doi:10.1121/1.4974825 ; data https://zenodo.org/record/1215802
14. Mehrabi, A., Dixon, S., Sandler, M. "Vocal imitation of percussion sounds: On the perceptual similarity between imitations and imitated sounds." PLoS ONE 2019. doi:10.1371/journal.pone.0219955
15. Mehrabi, A., Dixon, S., Sandler, M. et al. "Towards a comprehensive dataset of vocal imitations of drum sounds." 2nd AES Workshop on Intelligent Music Production, 2016 (cited in [3]; not retrieved)
16. Mehrabi, A., Choi, K., Dixon, S., Sandler, M. "Similarity measures for vocal-based drum sample retrieval using deep convolutional auto-encoders." ICASSP 2018. https://arxiv.org/abs/1802.05178
17. Friberg, A., Lindeberg, T., Hellwagner, M., Helgason, P., Salomão, G.L., Elowsson, A., Lemaitre, G., Ternström, S. "Prediction of three articulatory categories in vocal sound imitations using models for auditory receptive fields." JASA 144(3), 2018. doi:10.1121/1.5052438
18. Helgason, P. "Sound initiation and source types in human imitations of sounds." FONETIK 2014. https://openalex.org/W2181302403
19. Marchetto, E., Peeters, G. "A set of audio features for the morphological description of vocal imitations." DAFx 2015. https://hal.science/hal-01253651
20. Marchetto, E., Peeters, G. "Automatic recognition of sound categories from their vocal imitation using audio primitives automatically derived by SI-PLCA and HMM." CMMR 2017. https://hal.science/hal-01581122 (results not read)
21. Rocchesso, D., Mauro, D.A., Drioli, C. "Organizing a sonic space through vocal imitations." JAES 64(7/8):474–483, 2016. doi:10.17743/jaes.2016.0026
22. Del Piccolo, A., Rocchesso, D. "Non-speech voice for sonic interaction: a catalogue." J. Multimodal User Interfaces, 2016. doi:10.1007/s12193-016-0227-6
23. SkAT-VG project, CORDIS: https://cordis.europa.eu/project/id/618067
24. Patel, A.D., Iversen, J.R. "Acoustic and perceptual comparison of speech and drum sounds in the North Indian tabla tradition: an empirical study of sound symbolism." ICPhS 2003, pp. 925–928. https://www.internationalphoneticassociation.org/icphs-proceedings/ICPhS2003/papers/p15_0925.pdf
25. Traube, C., Lavoie, M. "The guitar as an extension of the voice – Phonetic gestures underlying guitar timbre perception and description." JASA 2008. doi:10.1121/1.2934963
26. Sundberg, J. "Musical significance of musicians' syllable choice in improvised nonsense text singing: a preliminary study." Phonetica, 1994. doi:10.1159/000261965
27. Proctor, M., Bresch, E., Byrd, D., Nayak, K., Narayanan, S. "Paralinguistic mechanisms of production in human 'beatboxing': A real-time magnetic resonance imaging study." JASA 2013. doi:10.1121/1.4773865
28. Belyk, M., Johnson, J.F., Kotz, S.A. "Poor neuro-motor tuning of the human larynx: a comparison of sung and whistled pitch imitation." R. Soc. Open Sci. 2018. doi:10.1098/rsos.171544
29. Bordonné, T., Kronland-Martinet, R., Ystad, S., Derrien, O., Aramaki, M. "Exploring sound perception through vocal imitations." JASA 2020. doi:10.1121/10.0001224
30. Zhang, Y., Duan, Z. and co-authors: MLSP 2015 ("Retrieving sounds by vocal imitation recognition"), ICASSP 2016 (IMISOUND, https://labsites.rochester.edu/air/publications/zhang2016imisound.pdf), JAES 2016, WASPAA 2017 (IMINET), ICASSP 2018 (visualisation), TASLP 27(2):429–441, 2019 (Siamese/TL-IMINET). List: https://labsites.rochester.edu/air/projects/vroom/publications.html
31. Zhang, Y. "Sound Search by Vocal Imitation." PhD thesis, University of Rochester. https://urresearch.rochester.edu/fileDownloadForInstitutionalItem.action?itemId=36258&itemFileId=189480
32. Zhang, Y., Hu, J., Zhang, Y., Pardo, B., Duan, Z. "Vroom!: A Search Engine for Sounds by Vocal Imitation Queries." CHIIR 2020. https://interactiveaudiolab.github.io/assets/papers/zhang-et-al-2020.pdf ; also arXiv:1907.08661
33. Kim, B., Pardo, B. "Improving Content-based Audio Retrieval by Vocal Imitation Feedback." ICASSP 2019. https://interactiveaudiolab.github.io/assets/papers/icassp19_Kim.pdf ; code https://github.com/bongjun/M-VGGish (MIT)
34. Greif, J., Schmid, F., Primus, P., Widmer, G. "Improving Query-By-Vocal Imitation with Contrastive Learning and Audio Pretraining." DCASE 2024, pp. 51–55. https://arxiv.org/abs/2408.11638 ; code/checkpoints https://github.com/Jonathan-Greif/QBV
35. QVIM, AES AIMLA Challenge 2025: https://qvim-aes.github.io/ ; baseline https://github.com/qvim-aes/qvim-baseline ; submission kit https://github.com/qvim-aes/qvim-submission ; result images https://qvim-aes.github.io/images/Objective_eva.jpg , https://qvim-aes.github.io/images/subjective_eva.jpg , https://qvim-aes.github.io/images/winners.jpg
36. MR20VI (QVIM DEV/EVAL datasets). Zenodo https://zenodo.org/records/17453307 (CC BY-SA 4.0)
37. Bhattacharjee, A., Plachouras, C., Chang, S., Benetos, E. "Finetuning Strategies for Querying Sounds by Vocal Imitation." arXiv:2608.19174, Aug 2026. https://arxiv.org/abs/2608.19174 ; demo https://thatsoundslike.me
38. Peter, R., Mohan, V. "Class-Aware Hybrid Ensemble for Query-by-Vocal Imitation." AES AIMLA 2025 LBD. Zenodo https://zenodo.org/records/18289124
39. Blancas, D.S., Janer, J. "Sound retrieval from voice imitation queries in collaborative databases." AES 53rd Int. Conf., 2014. https://openalex.org/W1532076566
40. Roma, G., Serra, X. "Querying Freesound with a microphone." Web Audio Conference 2015. https://openalex.org/W604354567
41. Cartwright, M., Pardo, B. "SynthAssist: Querying an Audio Synthesizer by Vocal Imitation." NIME 2014. https://interactiveaudiolab.github.io/assets/papers/cartwright_pardo_nime2014.pdf
42. Cartwright, M., Pardo, B. "Social-EQ: Crowdsourcing an Equalization Descriptor Map." ISMIR 2013. doi:10.5281/zenodo.1415791
43. Kim, B., Pardo, B. "A human-in-the-loop system for sound event detection and annotation." ACM TiiS, 2018. https://interactiveaudiolab.github.io/assets/papers/kim_pardo_tiis_2018.pdf (not read)
44. Delgado, A., Demirel, E., Subramanian, V., Saitis, C., Sandler, M. "Deep Embeddings for Robust User-Based Amateur Vocal Percussion Classification." SMC 2022. https://arxiv.org/abs/2204.04646 ; PDF https://zenodo.org/records/6797666
45. Amateur Vocal Percussion Dataset. Zenodo https://zenodo.org/records/5036529 (CC BY 4.0); paper arXiv:2009.11737
46. Delgado Luezas, A. "Data-Driven Query by Vocal Percussion." PhD thesis, QMUL, 2023. doi:10.5281/zenodo.8211826
47. Delgado, A., McDonald, S., Xu, N., Saitis, C., Sandler, M. "Learning Models for Query by Vocal Percussion: A Comparative Study." ICMC 2021. https://arxiv.org/abs/2110.09223
48. Han, C., Lee, S., Ko, M. "Track Role Prediction of Single-Instrumental Sequences." ISMIR 2023 LBD; arXiv:2404.13286. https://arxiv.org/abs/2404.13286
49. Lee, H. et al. "ComMU: Dataset for Combinatorial Music Generation." NeurIPS 2022 D&B; arXiv:2211.09385 ; code/data https://github.com/pozalabs/ComMU-code (code MIT; dataset CC BY-NC-SA 4.0)
50. Dong, H.-W., Donahue, C., Berg-Kirkpatrick, T., McAuley, J. "Towards Automatic Instrumentation by Learning to Separate Parts in Symbolic Multitrack Music." ISMIR 2021. https://arxiv.org/abs/2107.05916 ; https://github.com/salu133445/arranger (MIT)
51. Ens, J., Pasquier, P. "MMM: Exploring Conditional Multi-Track Music Generation with the Transformer." arXiv:2008.06048 ; reimplementation https://github.com/AI-Guru/MMM-JSB (Apache-2.0)
52. Dong, H.-W., Chen, K., Dubnov, S., McAuley, J., Berg-Kirkpatrick, T. "Multitrack Music Transformer." ICASSP 2023. https://arxiv.org/abs/2207.06983 ; https://github.com/salu133445/mmt (MIT)
53. Malandro, M.E. "Composer's Assistant: An Interactive Transformer for Multi-Track MIDI Infilling." ISMIR 2023. https://arxiv.org/abs/2301.12525 ; https://github.com/m-malandro/composers-assistant-REAPER (MIT)
54. Lattner, S. "SampleMatch: Drum Sample Retrieval by Musical Context." ISMIR 2022; arXiv:2208.01141
55. LAION-CLAP: https://github.com/LAION-AI/CLAP (CC0-1.0); weights https://huggingface.co/laion/clap-htsat-unfused , https://huggingface.co/laion/larger_clap_music_and_speech , https://huggingface.co/laion/larger_clap_music (Apache-2.0)
56. Xenova ONNX conversions for transformers.js: https://huggingface.co/Xenova/clap-htsat-unfused , https://huggingface.co/Xenova/larger_clap_music_and_speech , https://huggingface.co/Xenova/larger_clap_general
57. MS-CLAP: https://github.com/microsoft/CLAP (MIT, archived) ; https://huggingface.co/microsoft/msclap (license: ms-pl) ; https://zenodo.org/record/8378278 (cc-by-3.0-us)
58. CED: https://github.com/RicherMans/CED (GPL-3.0) ; https://huggingface.co/mispeech/ced-tiny , …/ced-mini , …/ced-base (Apache-2.0, ONNX)
59. EfficientAT: https://github.com/fschmid56/EfficientAT (MIT; weights in release v0.0.1)
60. PANNs: https://github.com/qiuqiangkong/audioset_tagging_cnn (MIT) ; weights https://zenodo.org/records/3987831 (CC BY 4.0)
61. AudioSet ontology: https://github.com/audioset/ontology (ontology.json)
62. Caren, M., Chandra, K., Tenenbaum, J.B., Ragan-Kelley, J., Ma, K. "Sketching With Your Voice: 'Non-Phonorealistic' Rendering of Sounds via Vocal Imitation." SIGGRAPH Asia 2024. https://arxiv.org/abs/2409.13507 ; https://github.com/matthewcaren/vocal-imitation (no licence)
63. Flores García, H., Nieto, O., Salamon, J., Pardo, B., Seetharaman, P. "Sketch2Sound." arXiv:2412.08550
64. O'Reilly, P. et al. "The Rhythm In Anything: Audio-Prompted Drums Generation with Masked Language Modeling." ISMIR 2025. https://arxiv.org/abs/2509.15625 ; https://github.com/interactiveaudiolab/tria (MIT)
65. DDSP: https://github.com/magenta/ddsp (Apache-2.0) ; DDSP-VST https://github.com/magenta/ddsp-vst (Apache-2.0, archived)
66. Vochlea Dubler 2: https://vochlea.com/
67. Wekinator: https://github.com/fiebrink1/wekinator (GPL-2.0)
68. Sibling-agent CPU benchmark on the target laptop (i5-13420H), ONNX Runtime CPU, random input: `/mnt/data/Auralize/models/emb/bench/results_4.json` (4 threads) and `results_8_1.json`. Local file, in progress; not a publication.
