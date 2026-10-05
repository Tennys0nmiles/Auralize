## A3. Proposed label space and mapping to concrete presets

Tags in this section: **[V]** checked against a primary source or released data; **[C]** computed by the parent agent from released data or code (method given); **[R]** recalled, not checked; **[P]** design proposal. Cross-references such as "A1.2" or "B5.3" point to other sections of this document. In-text numbered citations use the per-part reference lists at the end: [A#] Part A1–A2, [B#] Parts B5/B7, [C#] Part B6, [D#] Parts A3–A4.

### A3.1 Design principles [P, grounded in V/C evidence]

1. **Commit coarse, suggest fine.**
   - **Humans do no better than this.** Listeners identify an imitated instrument at only about 35–45% top-1 in a 10-way choice. They do better at family level: about 51–59% against about 14–21% chance, depending on grouping. That comes from the VocalSketch re-analysis in A1.2 [A1][A2].
   - **An independent re-analysis agrees.** The parent agent used an 8-family grouping that keeps piano separate: 57.5% (imitator heard the recording) and 50.4% (imitator saw only the name), against 20.8% per-trial chance [C, D1].
   - **What the system should do:**
     - auto-commit at role or family level only;
     - offer a top-3 that spans families when unsure;
     - let musical context and the user's history break ties.
2. **Pick piano and guitar from context, not acoustics.** Their imitations are barely recognisable to humans (10-way accuracy 0.14 and 0.19 when the imitator heard the recording) [A1.2]. They should be chosen from role, genre and project context, or from the user's default for "plucky/keyboard" roles.
3. **Three label levels plus tags.**
   - **Levels:**
     - **Role:** bass / lead / pad / pluck-arp / FX / drums.
     - **Family:** about 15 classes, aligned with GM families.
     - **Preset:** a Strudel `s` name plus an `n` variant plus a default parameter bundle.
   - **Articulation and effect tags** sit beside the levels: vibrato, glide, staccato/legato, wah (formant sweep), growl, tremolo, fall/doit. They map to Strudel parameters, not to instrument identity.
   - **Syllables often encode articulation or effect rather than instrument.**
     - Sundberg found that musicians' nonsense syllables mark grouping and articulation [A26].
     - "Wah-wah" is by definition a vowel-quality spectral glide. Brass makes it with a harmon or plunger mute, electric instruments with a pedal [D2].
4. **Use the cues that survive imitation [A1.6]:**
   - **source type**, likely the strongest family cue [A17][A18]:
     - lip/tongue buzz suggests brass;
     - turbulence (breath, hiss) suggests flute, shaker or hats;
     - whistle suggests flute, piccolo or a sine lead;
     - voiced hum suggests organ, pad or soft lead;
     - clicks suggest percussion or plucks.
   - **onset class**, impulsive vs gradual only [A10];
   - **duration and decay** [A9][A24];
   - **brightness relative to the user's own vowel space** [A10];
   - **register relative to the user's range** [A28];
   - **syllable identity**, from a phoneme/syllable recogniser for tame onomatopoeia like "ting", "doo" or "bwa". Public datasets under-represent these, because imitators were told to avoid onomatopoeia [A1].
5. **Align with General MIDI.** That keeps MIDI export trivial and matches Strudel's `gm_*` names. GM Level 1 groups its 128 programs into 16 families of 8, from Piano 1–8 to Sound Effects 121–128 [D3].
6. **Keep the vocabulary open.** Every user pack and hosted library is tagged into the same role/family space (A3.9), so one ranker handles all sources.
7. **Licence-aware defaults.** Any default Auralize writes into code must resolve to a shippable source (B5.3, B6). For `gm_*` this means an explicit `n`, or a self-hosted vetted map.

### A3.2 What Strudel offers, in label-space terms [V; details in B5]

- **`gm_*`.** There are 125 keys in `packages/soundfonts/gm.mjs`, the 128 GM programs with programs 1–4 merged into `gm_piano`. Full table with licence-safe `n` per key: B5.3.5.
  - **Entries.** The arrays hold 870 entries: 868 unique names plus a duplicate and one empty string. Two names are typos that return 404: `gm_electric_bass_finger` n=1 and `gm_slap_bass_2` n=2. That leaves 866 loadable presets, 144.05 MB in total [B17] [C, D4].
  - **Variant choice.** `n` picks the variant: `round(n) mod len` [V, `superdough/util.mjs`]. With `n` omitted (`n=0`), JCLive plays for 66 keys, Aspirin for 37, FluidR3 for 19, Chaos for 2 and "Acoustic_Guitar" for 1 [B, C].
  - **Licence problem.** JCLive's embedded licence forbids commercial use (B5.3.3).
  - **So:** Auralize must always emit `.n(k)` that selects a FluidR3_GM (MIT) or GeneralUser GS variant, or host its own vetted map.
- **VCSL (CC0).** 128 names, of which 73 are pitched note-keyed maps and 55 are unpitched lists. Each map note has a single file, so there are no velocity layers; dynamics appear as separate names such as `xylophone_soft_pp` vs `xylophone_hard_ff` [C, D5].
  - Sampled key ranges per map, which feed the range-fit term (A3.5):

| Group | VCSL map | Sampled range |
|---|---|---|
| Woodwinds and free reeds | `sax` | G#1–E5 |
| | `saxello` | A#2–E5 |
| | `recorder_soprano_sus` | C4–C6 |
| | `recorder_alto_sus` | F3–E5 |
| | `recorder_tenor_sus` | C3–C5 |
| | `recorder_bass_sus` | F#2–E4 |
| | `ocarina` | A3–C#5 |
| | `ocarina_small` | A#4–B5 |
| | `harmonica` | C3–C6 |
| Mallets and bells | `glockenspiel` | G4–C7 |
| | `xylophone_*` | G3–C7 |
| | `marimba` | F1–C6 |
| | `vibraphone` | F2–E5 |
| | `tubularbells` | C3–E4 |
| | `tubularbells2` | C4–F5 |
| | `kalimba` | B2–B4 |
| | `kalimba2` | G1–C#6 |
| Plucked strings | `harp` | E1–F7 |
| | `folkharp` | C1–G#5 |
| | `strumstick` | D2–A4 |
| | `dantranh` | B1–B4 |
| Keyboards and organs | `steinway` | A#0–G#7 |
| | `kawai` | C0–C7 |
| | `pipeorgan_loud` | C1–C6 |
| | `organ_full` | C1–E5 |

- **Piano.** `piano` is Salamander Grand V3, CC BY 3.0, with Alexander Holm credited. Strudel maps only the v8 velocity layer, sampled every minor third from A0 to C8 [B8] [V].
- **Drums.**
  - `tidal-drum-machines`: 683 keys over 71 bank prefixes in the JSON, and 66 machine aliases. The types are bd, sd, hh, oh, cp, rim, lt, mt, ht, cr, rd, sh, cb, tb, perc, misc and fx. **No licence or provenance** [B10].
  - `uzu-drumkit`: 16 types, Unlicense [B11].
  - `mridangam`: 13 strokes, CC BY-SA [B13].
  - Dirt-Samples: 218 names, provenance "largely unknown" [B14].
- **Synths** (superdough code, AGPL; no sample-licence issue). These are the cleanest defaults for synth bass, leads, pads and FX:
  - oscillators: `sine`/`sin`, `square`/`sqr`, `triangle`/`tri`, `sawtooth`/`saw`, `supersaw`, `pulse`, `user`, `one`
  - other generators: `sbd`, `bytebeat`
  - noise: `white`, `pink`, `brown`, `crackle`
  - ZzFX: `zzfx`, `z_*`
  - wavetables: `wt_*`. Note that `wt_digital` has no licence and `wt_vgame` is AKWF CC0 [B12].
- **Articulation and effect controls** in `packages/core/controls.mjs` [V]:

| Kind | Controls |
|---|---|
| Envelope and level | `attack`, `decay`, `sustain`, `release`; `clip`/`legato`; `velocity` (gain only, B5.4.5); `gain` |
| Filters | `lpf` (+`resonance`, `lpenv`, `lpattack`…), `hpf`, `bpf` (+`bpenv`); `vowel` (formant filter) |
| Pitch modulation | vibrato `vib`/`vibmod`; pitch envelope `penv`, `pattack`, `pdecay`, `prelease`, `pcurve` |
| FM and voicing | `fm`/`fmi`, `fmh`, `fmenv`; `detune`, `unison`, `spread` |
| Effects | `tremolo`, `distort`, `shape`, `crush`, `room`, `delay` |
| Sample playback | `loop`, `loopBegin`, `begin`, `end`, `speed` |

### A3.3 Level 1: roles [P]

| Role | Typical evidence in a take | Prior / context notes |
|---|---|---|
| **bass** | Low for *this user* (e.g. take median F0 below the user's 25th-percentile F0); notes ≤ 1 beat; root-like leaps (4ths, 5ths, octaves); repeats per bar; voiced plosive + nasal syllables ("dum", "doo", "bm") | Is there already a bass track? Is the track named "bass"? Pitch-range zones alone beat the majority class by about 15 points on pop instrumentation (57.1% vs 42.5%) [A50]. Role from single-track MIDI or audio reaches 84–87% on ComMU [A48] (CC BY-NC-SA data, research only) |
| **lead / melody** | Mid–high for the user; stepwise contour; varied rhythm | Default when nothing else fires |
| **pad / sustain** | Very long notes (≥ 1 bar), fade-in onsets without consonants ("mmm", "ooh"), steady loudness | One voice cannot sing chords; "chordify" would be a separate feature |
| **pluck / arp** | Short, impulsive notes with fast decay ("plink", "tik", "ding"); repeated 8th/16th figures | Overlaps keys, mallets, guitar and pizz; decide by register and context |
| **fx** | Big glides ("peeow", "zoom"), noise bursts ("kssh"), unstable pitch | |
| **drums** | Unpitched beatbox syllables | Separate pipeline; user-calibrated classifiers do much better: 0.83–0.90 vs 0.725 user-agnostic [A44] |

### A3.4 Level 2: families, cue hypotheses and Strudel presets [P; cue evidence A1.6]

"Cues" are working hypotheses to validate in E1/E2 (A4). Each row names the **source type** where relevant, since it is the most robust cue class [A17].

| # | Family (GM programs) | Cue hypotheses | Strudel built-ins (`gm_*`; licence-safe `n` in B5.3.5) | VCSL / synth built-ins | Default tags / params |
|---|---|---|---|---|---|
| F1 | **Keys**: piano, e-piano, harpsichord, clav (1–8) | Impulsive onset, natural decay ("plink", "dong", "bing"); EP: soft round "dow"; clav: "wacka"/"chk". **Weak acoustic identifiability: rely on context** | `gm_piano`, `gm_epiano1`, `gm_epiano2`, `gm_harpsichord`, `gm_clavinet` | `piano` (Salamander), `steinway`, `kawai`, `piano1`, `fmpiano`, `clavisynth` | clip 1, release 0.3–1 |
| F2 | **Mallets and bells** (9–16, 109, 113, 115) | Impulsive, high, "ting"/"ding"/"tink" (/t d/ + /i/); "-ng" tail means long decay; woody "tok" suggests marimba/xylophone; sustained "ding" with amplitude tremolo suggests vibes; low "dong" suggests tubular bells | `gm_glockenspiel`, `gm_celesta`, `gm_music_box`, `gm_vibraphone`, `gm_marimba`, `gm_xylophone`, `gm_tubular_bells`, `gm_dulcimer`, `gm_kalimba`, `gm_tinkle_bell`, `gm_steel_drums` | `glockenspiel`, `vibraphone(_soft/_bowed)`, `marimba`, `xylophone_*`, `tubularbells(2)`, `handchimes`, `handbells`, `kalimba…kalimba5`, `balafon*`, `wineglass*`, `belltree`, `marktrees` | let ring; +12/+24 for glock, celesta, music box |
| F3 | **Organ and free reeds** (17–24) | Voiced hum or steady "ooo" with flat loudness, abrupt on/off; harmonica: breathy, bends, hand-wah; accordion: nasal reedy "eee" | `gm_drawbar_organ`, `gm_percussive_organ`, `gm_rock_organ`, `gm_church_organ`, `gm_reed_organ`, `gm_accordion`, `gm_harmonica`, `gm_bandoneon` | `organ_4inch/8inch/full`, `pipeorgan_loud/quiet(_pedal)`, `harmonica(_soft/_vib)`, `super64(_acc/_vib)` | `vib` for harmonica |
| F4 | **Guitar and plucked** (25–32, 47, 105–108) | Impulsive "twang"/"dang"/"dun" with nasal decay; strum "chk-a-chk"; muted: very short "chk"; distortion: buzzy growl "bzzz", "neeow" bends; sitar: nasal "twaang"; harp: arpeggios. **Guitar barely identifiable acoustically: use context** | `gm_acoustic_guitar_nylon/steel`, `gm_electric_guitar_jazz/clean/muted`, `gm_overdriven_guitar`, `gm_distortion_guitar`, `gm_guitar_harmonics`, `gm_orchestral_harp`, `gm_banjo`, `gm_sitar`, `gm_shamisen`, `gm_koto` | `harp`, `folkharp`, `strumstick`, `dantranh(_tremolo/_vibrato)`, `psaltery_pluck` | wah tag: `bpf`/`lpf` modulation |
| F5 | **Bass** (33–40 + synth) | Low for the user; "doo"/"dum"/"bm"/"bom"; upright: soft decaying "doom", walking quarters; pick: brighter "dak"; slap: "thup"/"pop"; fretless: "mwah" slides; synth bass: sustained buzz "bwow"/"wub"/"zzz", glides, filter-vowel sweeps; sub: pure low "oom" | `gm_acoustic_bass`, `gm_electric_bass_finger`, `gm_electric_bass_pick`, `gm_fretless_bass`, `gm_slap_bass_1/2`, `gm_synth_bass_1/2`, `gm_lead_8_bass_lead` | `sawtooth`/`square`/`supersaw` + `lpf` + `lpenv`; `sine` (sub) | transpose into E1–G3; glide via pitch slides |
| F6 | **Bowed strings, solo** (41–45, 111) | Voiced legato ("nyaa", "naa", "mmm"), swells, vibrato, portamento; violin high, cello/viola mid-low; tremolo: rolled "rrrr". **Collapses when imitators work from a name only (0.31)** [A1.2] | `gm_violin`, `gm_viola`, `gm_cello`, `gm_contrabass`, `gm_fiddle`, `gm_tremolo_strings` | `psaltery_bow` | `attack` 0.05–0.2, `vib` |
| F7 | **Ensemble / orchestral** (46, 48–52, 56) | Long swells from silence suggest ensemble; pizz: short "pip"/"plip"; "BWAH!" stab suggests orchestra hit | `gm_string_ensemble_1/2`, `gm_synth_strings_1/2`, `gm_pizzicato_strings`, `gm_orchestra_hit`, `gm_timpani` | `timpani*` (unpitched lists) | slow `attack` |
| F8 | **Brass** (57–64) | **Lip buzz (myoelastic)**: "bwaa", "pah", "ba-da"; bright, loud, marcato; falls and doits; trombone slides; tuba "oom-pah"; horn mellow "oh"; muted: thin nasal or "wah-wah"; section: short "BAP!" stabs | `gm_trumpet`, `gm_trombone`, `gm_tuba`, `gm_muted_trumpet`, `gm_french_horn`, `gm_brass_section`, `gm_synth_brass_1/2` | – | fall via pitch envelope |
| F9 | **Reeds** (65–72, 110, 112) | Sax: "doo-dah"/"dwee", bends, growl, breathy subtone, vibrato; clarinet: hollow "oo"; oboe: thin nasal "nee"; bassoon: low staccato "bup". **Confused with brass about 22–28%** [A1.2] | `gm_soprano/alto/tenor/baritone_sax`, `gm_clarinet`, `gm_oboe`, `gm_english_horn`, `gm_bassoon`, `gm_shanai`, `gm_bagpipe` | `sax(_stacc/_vib)`, `saxello(_stacc/_vib)` | `vib`; growl: `distort`/`shape` |
| F10 | **Flutes and pipes** (73–80) | **Whistle** (near-sinusoidal, high; more pitch-accurate than singing [A28]) suggests flute, piccolo, whistle, ocarina or recorder; **breathy turbulence** "hoo"/"foo" suggests pan flute, shakuhachi or blown bottle; tongued "tu-tu" suggests staccato flute | `gm_flute`, `gm_piccolo`, `gm_recorder`, `gm_pan_flute`, `gm_blown_bottle`, `gm_shakuhachi`, `gm_whistle`, `gm_ocarina` | `recorder_{soprano,alto,tenor,bass}_{stacc,vib,sus}`, `ocarina(_vib)`, `ocarina_small(_stacc)` | `vib` |
| F11 | **Voice and choir** (53–55, 86, 92) | Sung vowels ("aah", "ooh", "la") with clear formants. Chosen when the user wants a vocal timbre in Perform mode; otherwise Replicate mode fits | `gm_choir_aahs`, `gm_voice_oohs`, `gm_synth_choir`, `gm_lead_6_voice`, `gm_pad_choir` | synth + `vowel` | |
| F12 | **Synth lead** (81–88 + oscillators) | Steady, no natural decay; glides ("weee"); hollow "oo-oo" suggests square; buzzy "eee"/"zzz" suggests saw; chiptune "bip-bip" | `gm_lead_1_square` … `gm_lead_7_fifths` | `square`, `sawtooth`, `triangle`, `pulse`, `supersaw`, FM, `z_*` | `lpf`, `vib`, `detune`/`unison` |
| F13 | **Synth pad / atmosphere** (89–100) | Very long notes, fade-in onsets, steady or slowly evolving | `gm_pad_*`, `gm_fx_atmosphere`, `gm_fx_soundtrack`, `gm_fx_crystal`, `gm_fx_echoes` | `supersaw`/`sawtooth` + slow `attack`, long `release`, `lpf` | `attack` 0.3–1, `release` 1–3, `room` |
| F14 | **FX** (97–104, 120–128) | "pew", "zoom", "whoosh", "kssh"; sweeps; noise | `gm_fx_sci_fi`, `gm_fx_goblins`, `gm_fx_brightness`, `gm_fx_rain`, `gm_reverse_cymbal`, `gm_seashore`, `gm_bird_tweet`, `gm_telephone`, `gm_helicopter`, `gm_applause`, `gm_gunshot`, `gm_breath_noise`, `gm_guitar_fret_noise` | `siren`, `trainwhistle`, `ballwhistle`, `flexatone`, `vibraslap`, `ratchet`; noise + `penv`; `zzfx` | |
| F15 | **Drums and percussion** (unpitched; 114, 116–119) | Beatbox: kick "b"/"boom", snare "pf"/"psh"/"k", hats "ts"/"t", open hat "tss" (conventions per [A44]; per-user) | `gm_taiko_drum`, `gm_melodic_tom`, `gm_synth_drum`, `gm_woodblock`, `gm_agogo` | **Clean:** `uzu-drumkit` (Unlicense), VCSL percussion (CC0), `sbd` synth kick. **Licence unknown:** `bank("RolandTR808")` etc. (tidal-drum-machines), Dirt-Samples | separate pipeline |

**Your five examples** [P; cue rationale validated against A1 where possible]:

| Vocalisation | Most plausible family | Within-family choice | Top-3 alternates |
|---|---|---|---|
| "doo-doo-doo", low | **F5 bass** (role = bass) | Upright or finger bass (`gm_acoustic_bass:n1`, `gm_electric_bass_finger:n3`) if soft-decaying; synth bass (`sawtooth`+`lpf`+`lpenv`, or `gm_synth_bass_1:n1`) if sustained or buzzy, or in an electronic project | F8 tuba (legato "oom-pah"), F6/F7 cello or pizz |
| whistle | **F10 flutes** (whistle source type) | `gm_flute:n2` mid register; `gm_piccolo:n2` / `gm_whistle:n0` very high; VCSL `recorder_*` / `ocarina` for simple tunes | F12 sine/square lead; F2 glockenspiel if staccato |
| "bwaaa" | **F8 brass** (lip buzz + /b/ + open /a/) | `gm_trumpet:n0` mid-high; `gm_trombone:n2` low with slides; `gm_brass_section:n3` for stabs; `gm_synth_brass_1:n1` in synth context | F9 sax (bends, growl); F12 saw lead or growl bass |
| "ting ting" | **F2 mallets/bells** (impulsive /t/ + /i/ + "-ng" ring) | VCSL `glockenspiel` (CC0), `gm_celesta:n3`, `gm_music_box:n3`; `vibraphone` if sustained; if unpitched, VCSL `triangles` / `fingercymbal` | F1 piano high; F4 guitar harmonics; `kalimba` |
| "wah-wah" | **Effect tag (formant sweep)** on a host family | Muted brass (`gm_muted_trumpet:n3`) if brassy mid-high; wah guitar (`gm_electric_guitar_clean:n2` + modulated `bpf`/`lpf`) for funk rhythm; filter-envelope synth (`sawtooth` + `lpenv`, or `vowel`) in electronic context | harmonica (hand-wah) |

### A3.5 Within-family preset choice [P]

Score each candidate preset *p* in the chosen family on six terms.

1. **Range fit after the best octave shift.** Choose *k* ∈ {−3…+3} octaves to minimise the share of notes outside p's idiomatic range, plus a penalty λ|k|. Sources for the range, in order of preference:
   - The sampled ranges above [C].
   - Typical sounding ranges [R]:

| Instrument | Typical sounding range |
|---|---|
| Flute | C4–C7 |
| Piccolo | D5–C8 |
| Clarinet | D3–B♭6 |
| Oboe | B♭3–A6 |
| Bassoon | B♭1–E5 |
| Trumpet | E3–B♭5 |
| Horn | B1–F5 |
| Trombone | E2–F5 |
| Tuba | D1–F4 |
| Violin | G3–A7 |
| Cello | C2–A5 |
| Contrabass and bass guitar | E1–G4 |
| Guitar | E2–E6 |

   - Better still, per-program percentile ranges computed from Lakh MIDI (A4.7).
2. **Articulation match.**
   - Staccato points to pizz, marimba or muted.
   - Legato with vibrato points to arco strings, sax or flute.
   - Long fades point to pads.
3. **Style prior** from project tempo, genre and existing tracks.
4. **Licence class.** Order: CC0/MIT/Unlicense, then CC BY, then CC BY-SA, then "unknown". Unknown sources are never a default.
5. **Availability.** Is it installed, cached or hosted?
6. **Per-user preference bias.**

### A3.6 Default preset per family, licence-aware [P, combining B5 and B6]

| Family | Built-in default, licence-safe | Hosted upgrade (B6 Tier A/B) | Gap / fallback |
|---|---|---|---|
| F1 Keys | `piano` (Salamander v8, CC BY 3.0) or VCSL `steinway`/`kawai` (CC0); EP: `gm_epiano1:n1` (FluidR3) / VCSL `fmpiano`; `gm_harpsichord:n1`; `gm_clavinet:n1` | Full Salamander V3 (16 layers, CC BY 3.0); VCSL Keys (CC0); Upright Piano KW (CC0); Greg Sullivan EPs (CC BY 3.0 [S]) | Rhodes (jRhodes not hostable) → FM EP or GM banks; clavinet: GM banks |
| F2 Mallets | VCSL `glockenspiel`, `vibraphone`, `marimba`, `xylophone_*`, `tubularbells`, `kalimba*` (CC0); `gm_celesta:n3`, `gm_music_box:n3` | VSCO-2 CE mallets (CC0) | Celesta, music box → GM banks (FluidR3 / MS Basic) |
| F3 Organ | VCSL `organ_*`, `pipeorgan_*`, `harmonica*` (CC0); `gm_drawbar_organ:n3`, `gm_accordion:n1` | FreePats organ emulations and Button Accordion (CC0) | – |
| F4 Guitar | `gm_acoustic_guitar_nylon:n3`, `gm_acoustic_guitar_steel:n3` (avoid n=0 "Acoustic_Guitar", a possible sample-CD rip), `gm_electric_guitar_clean:n2`, `gm_electric_guitar_muted:n7`, `gm_overdriven_guitar:n0`, `gm_distortion_guitar:n0` | FreePats Spanish classical and FSBS electric guitars (CC0); Karoryfer guitars (CC0) | Muted and harmonics: partial |
| F5 Bass | Superdough synth bass (no sample licence); `gm_acoustic_bass:n1`, `gm_electric_bass_finger:n3` (GU; n=1 is broken), `gm_electric_bass_pick:n1`, `gm_synth_bass_1:n1`, `gm_slap_bass_1:n2` | Karoryfer basses (CC0); FreePats Bass Guitar YR and synth basses (CC0) | `gm_fretless_bass` has no clean variant → Karoryfer Ergo or finger bass; slap bass: GM banks |
| F6 Bowed solo | `gm_violin:n3`, `gm_viola:n1`, `gm_cello:n1`, `gm_contrabass:n2` (GU), `gm_fiddle:n3` | VSCO-2 CE strings (CC0); Karoryfer x Bigcat cello (CC0); TinySOL (CC BY 4.0) | – |
| F7 Ensemble | `gm_string_ensemble_1:n2`, `gm_pizzicato_strings:n2`, `gm_tremolo_strings:n2` (GU), `gm_timpani:n2`; VCSL `timpani*` | VSCO-2 CE sections (CC0) | Orchestra hit: build from VSCO-2 |
| F8 Brass | `gm_trumpet:n0`, `gm_trombone:n2`, `gm_tuba:n0`, `gm_french_horn:n1`, `gm_muted_trumpet:n3`, `gm_brass_section:n3`, `gm_synth_brass_1:n1` (all FluidR3) | VSCO-2 CE brass (CC0); Karoryfer War Tuba (CC0) | Muted trumpet: GM banks |
| F9 Reeds | VCSL `sax*`, `saxello*` (CC0); `gm_alto_sax:n2`, `gm_tenor_sax:n3` (GU), `gm_soprano_sax:n3`, `gm_baritone_sax:n3`, `gm_clarinet:n3`, `gm_oboe:n2`, `gm_bassoon:n1`, `gm_english_horn:n2` | VSCO-2 CE woodwinds (CC0); Karoryfer Bear Sax and Weresax (CC0); MTG Solo Sax (CC BY 4.0 [S]) | English horn: GM banks |
| F10 Flutes | VCSL `recorder_*`, `ocarina*` (CC0); `gm_flute:n2`, `gm_piccolo:n2`, `gm_pan_flute:n1`, `gm_whistle:n0`, `gm_ocarina:n0`, `gm_shakuhachi:n1` | VSCO-2 CE flute and piccolo (CC0); Ixox Flute (CC BY 4.0 [S]) | Pan flute, shakuhachi, whistle: GM banks or sine + breath-noise synth |
| F11 Voice | `gm_choir_aahs:n2` (avoid n=5, 7, 8 = E-mu "Soul Ahhs"), `gm_voice_oohs:n2`, `gm_synth_choir:n2` | – (no clean acoustic choir found) | GM banks (FluidR3 / MS Basic choir); FreePats synth choir pad (CC0) |
| F12 Synth lead | Superdough oscillators / FM; `gm_lead_*` at FluidR3 / GU `n` | FreePats synth leads (CC0) | – |
| F13 Pad | Superdough supersaw/saw with slow ADSR; `gm_pad_*` at FluidR3 / GU `n` | FreePats pads (CC0) | – |
| F14 FX | Superdough noise + `penv`; `gm_fx_sci_fi:n0`, `gm_fx_goblins:n0`; VCSL FX (CC0) | Sonic Pi samples (CC0); curated Freesound CC0 / CC BY | – |
| F15 Drums | `uzu-drumkit` (Unlicense), VCSL percussion (CC0), `sbd` | Karoryfer kits and Virtuosity Drums (CC0); DrumGizmo / MuldjordKit (CC BY 4.0) | Classic drum-machine sounds: synthesise. tidal-drum-machines and Dirt-Samples are licence-unknown: opt-in only, never bundled |

### A3.7 Register normalisation and octave placement [P; evidence A1.5]

- **Why it is needed.** Sung pitch is biased toward each person's habitual pitch, and whistling is more precise [A28]. So:
  - judge the **role** from register relative to the user's range;
  - set the **output octave** from role and preset range, not from sung pitch.
- **Calibration options:**
  - (a) a 20-second calibration: lowest and highest comfortable sung note, plus a spoken phrase for habitual pitch;
  - (b) a running percentile over the user's own takes;
  - (c) population defaults, zero-shot. Rough adult singing ranges run from E2–E4 for basses to C4–C6 for sopranos [R].
- **Whistles** sit far above singing range, roughly 0.5–3+ kHz [R]. Detect them by source type, not by "very high melody".
- **Code output.** The chosen octave shift is written explicitly into the generated `note(...)` values, which keeps the code the source of truth.

### A3.8 Scoring and learning model [P]

```
s(p) = w_ac·log P_ac(fam(p) | take)      # cue features ⊕ render-and-compare similarity ⊕ optional CLAP
     + w_role·log P(role(p) | reg_norm, rhythm, context)
     + w_fit·rangefit(p, notes)          # best octave shift (A3.5)
     + w_sty·log P(p | genre/style, other tracks)
     + w_art·artic_match(p, tags)
     + b_user(p) + b_user(fam(p))        # learned per-user biases
```

1. **Route the take.** An AudioSet tagger (e.g. CED-tiny ONNX, Apache-2.0 weights, about 25 ms per 10 s on the target laptop [A58][A68]) labels it hum, whistle, beatbox or sung syllables.
2. **Extract cue features** (A1.6), including a small syllable/phoneme recogniser.
3. **Render-and-compare.** Fork A proposed the same thing independently [A §4].
   - **Method.** Render the transcribed notes with each candidate preset. Embed the take and each render with an imitation↔sound encoder and use cosine similarity. It works unchanged for user packs.
   - **Evidence.** Off-the-shelf AudioSet embeddings already give MRR 0.30–0.46 without imitation training [A33][A34]. A contrastively fine-tuned dual MobileNet reaches 0.631 on coarse VimSketch [A34]. The published QBV checkpoints have **no licence** [A34], so the encoder would have to be trained ourselves; see the open questions on training-data licences.
   - **Feasibility [V].** Strudel has an offline renderer, `renderPatternAudio(pattern, cps, begin, end, sampleRate, maxPolyphony, multiChannelOrbits, downloadName)` in `packages/webaudio/webaudio.mjs` [D6].
     - It uses an `OfflineAudioContext` and renders in 1-cycle chunks; the chunking landed 2026-08-04 (`0a0afcf73f`) and a Firefox fix 2026-08-13.
     - As shipped, it swaps the global audio context and triggers a WAV download. Auralize needs a variant that returns the `AudioBuffer` and runs in a hidden renderer window, so playback is undisturbed. (Inference: `OfflineAudioContext` is a main-thread API, so it cannot run in a Web Worker.)
4. **Zero-shot CLAP.** Text embeddings for every preset or family are precomputed; the q8 audio encoder (34 MB) runs about 63 ms per 10 s [A55][A56][A68]. **Its accuracy on imitations is unknown; measure it before trusting it (A4.2).**
5. **Fuse.**
   - **Zero-shot:** hand-set weights.
   - **Later:** fit the weights on E1 data with a small CPU ranking model (logistic or pairwise hinge).
6. **Present a diverse top-3.** Pick the arg-max, then re-rank the rest as `s(p) − μ·[fam(p) already shown]`.
   - Auto-commit only above a calibrated confidence threshold, e.g. one tuned to 90% precision on E1.
   - Otherwise preselect top-1 and show the chips.
7. **Personalise from corrections.**
   - **Feedback signals**, weakest to strongest:
     - accept without change: weak positive;
     - swap to suggestion #2 or #3: strong positive for the pick, negative for the reject;
     - browse and pick something else: strongest signal;
     - an optional "not like this" re-imitation, which beats labelling the wrong result as a negative [A33].
   - **Update rules**, any of:
     - online logistic updates of `b_user`;
     - a Dirichlet-smoothed count model per cue cluster, `P_u(f|k) = (n_ukf + β·P_glob(f|k)) / (n_uk + β)`;
     - a kNN over the user's own labelled takes, blended in with weight n/(n+n₀).
   - **Precedents:** user-based models beat user-agnostic ones for vocal percussion (0.83–0.90 vs 0.725 [A44]), and SynthAssist re-weights features from relevance feedback [A41].
8. **Explain.** Show cue chips ("low register", "lip buzz", "whistle", "long decay") and a short cheat-sheet ("say *bwaa* for brass, whistle for flute"). This turns syllables into a learnable soft control vocabulary, like tabla bols [A24] or scat syllables [A26].

### A3.9 Mapping user packs and hosted libraries into the label space [P]

- **SF2/SF3/DLS.** Use the preset's GM bank/program when present, which gives family directly. Otherwise parse preset names with a keyword lexicon ("bass", "pad", "brass", "str", "flute", …).
- **SFZ / DecentSampler.** Group and file names plus key ranges.
- **WAV folders.** Folder names, f0 per file and key range.
- **Fallback.** Auto-tag a rendered C-major test phrase with an instrument tagger, or with the retrieval embedding.
- **Storage.** Write `{role, family, range, style, licence}` into the pack's sidecar (B7.4).

---

## A4. Evaluation design

### A4.1 What to measure [P]

1. **Family and role accuracy versus the imitator's intent:** top-1, top-3, macro (balanced) accuracy, MRR over the family ranking, and confusion matrices.
2. **Preset-level plausible@1 and plausible@3** against an *acceptable set* defined by listener ratings (A4.4). Many presets are legitimately plausible for one take.
3. **Calibration:** ECE of the top-1 probability, and coverage at a fixed precision (the share auto-committed at ≥ 90% precision).
4. **Personalisation curve:** accuracy after k = 0, 1, 3, 5, 10 corrections, replayed chronologically per participant.
5. **Human ceiling and agreement:** human family identification on the same takes, Cohen's κ between system and humans, and system accuracy as a fraction of human accuracy.
6. **Robustness slices:**
   - mic type: built-in laptop, headset or phone;
   - measured SNR;
   - voice range;
   - musical experience;
   - first language, since onomatopoeia conventions differ;
   - take length.

### A4.2 E0: offline benchmark on existing data (first, cheap) [P on V data]

- **Same-trials protocol** [A §2.7]. VocalSketch's `identifications.csv` stores the 9 distractor IDs each human saw [V].
  - Run every scorer on exactly those 10-way trials: descriptor rules, CLAP text and audio, render-and-compare, QBV encoders.
  - Report instrument- and family-level accuracy against humans: 0.45 / 0.35 instrument level, and 0.59 / 0.51 family level on Fork A's 7-family grouping.
  - The 403 name-prompted acoustic-instrument imitations in set 1 are the closest public stand-in for Perform mode [A1][A2]. Set 2 adds 401 more acoustic-instrument imitations, but all are recording-prompted [C: counted from `vocal_imitaitons_set2.csv`, a filename misspelt upstream].
- **VocalImitationSet music subset:** 65 AudioSet music classes and 1,247 vetted imitations from 236 participants, with expert 0–100 quality ratings [A4] [C, D7]. Map classes to F1–F15 and report family top-1/top-3.
- **Fine-grained VocalImitationSet:** 763 imitations of 108 classes with several references per class. It tests generalisation across recordings of the same instrument [D8].
- **Protocol:**
  - participant-disjoint folds;
  - 95% bootstrap CIs resampled over participants;
  - never tune on the test participants. QVIM dev-set "wins" of 0.96 MRR collapsed to 0.21–0.34 on eval [A35].
- **Caveat.** These are single notes or short gestures recorded under "avoid onomatopoeia" instructions, not melodic phrases. E0 under-tests syllable cues and context.

### A4.3 E1: prompted-imitation corpus ("Auralize-Imitate"), the main benchmark [P]

The biggest gap Fork A found is that no public dataset has people voicing **melodies** for an **intended instrument** [A §5].

- **Participants and setup:**
  - 30–40 amateurs, balanced across voice types, genders and several first languages.
  - Own laptops or headsets, own rooms.
  - A browser recorder built on jsPsych (MIT; last push 2026-09-28) [D9], with a count-in at a fixed project tempo, matching the app.
- **Consent:** CC BY 4.0 release, so the corpus can be used for training and published as a benchmark.
- **Stimuli:** about 24 target presets, about 2 per family F1–F14, rendered by Strudel itself, so the ground truth is exact. Each is crossed with three phrase types: bass riff, lead melody, sustained line.
- **Conditions** (within-subject, counterbalanced). They mirror VocalSketch's `stimulus_type` design (recording vs label) [V]:
  - **C1, audio-prompted:** hear the instrument play the phrase, then imitate it.
  - **C2, name-prompted:** "play this melody as a *trumpet*", with a neutral sine guide for the notes.
  - **C3, free choice:** pick any family, perform your own phrase, and state the intended instrument.
- **Load:** about 40 takes per participant (20–25 min), so about 1,200–1,600 takes in total.
- **Power:**
  - At p ≈ 0.6, 40 takes per participant and an assumed ICC of 0.05, the design effect is ≈ 3. With 1,200 takes the effective n is ≈ 400, so the 95% CI half-width is about ±4.8 pp overall and ±10–15 pp per family.
  - Compare systems on the same takes with McNemar tests.
  - Analyse with a mixed-effects logistic model: random intercepts for participant and target preset; fixed effects for condition, family and mic type.
- **Also collect:** a 20-second range calibration, per-take self-rated satisfaction (as VocalSketch did), and a background survey.

### A4.4 E2: perceptual plausibility ratings [P]

- **Stimuli per test take:** the take, then the transcribed phrase rendered with four presets, loudness-matched and in random order:
  - (a) the system's top-1;
  - (b) the intended preset;
  - (c) a random preset with the same role but a different family;
  - (d) an anchor with a different role and family.
- **Question:** "How well does this instrument fit what the person was imitating?" Two equivalent formats:
  - ACR 1–5 (ITU-T P.800 style) [D10];
  - a 0–100 slider on a multi-stimulus page, MUSHRA-like but without a hidden reference (ITU-R BS.1534) [D11].
- **Pairwise alternative:** "which fits better?", analysed with Bradley–Terry (`choix`, MIT) [D12].
- **Tools:**
  - webMUSHRA: Fraunhofer licence with redistribution conditions, including making source available for binary redistributions; GitHub reports NOASSERTION; last push 2026-05-20 [D13];
  - BeaqleJS: GPL-3.0, last push 2019 [D14].
- **Raters and checks:**
  - at least 5 raters per take; for example 200 takes × 4 renders × 5 = 4,000 judgements, about 20 raters × 30 min;
  - a headphone screen (Woods et al. 2017, *Atten. Percept. Psychophys.* 79:2064–2072; code BSD-2-Clause) [D15];
  - anchor-based attention checks.
- **Analysis:**
  - cumulative-link mixed models (R `ordinal`, GPL-2|3) [D16];
  - participant-bootstrap CIs;
  - the win rate of system top-1 against the intended preset. Near 50% means the system's choices are as plausible as the imitator's own intent.
- **Acceptable set:** presets with mean ≥ 3.5/5, or win rate ≥ 0.4 against the intended preset. This feeds plausible@k.

### A4.5 E3: human ceiling on E1 takes [P]

- Listeners hear the takes alone and choose one of the 15 families, with a confidence rating.
- This replicates VocalSketch's identification task in our label space.
- It yields the human top-1 per family, κ between system and humans, and the takes on which humans disagree. Those should be shown as a top-3 rather than auto-committed.

### A4.6 E4: in-app ecological metrics (opt-in, local logging) [P]

- Top-1 acceptance rate.
- Share of picks taken from the top-3 versus browsing.
- Time to accept, and swaps per take.
- An A/B comparison of context priors and personalisation among consenting beta users.

### A4.7 Datasets that could serve (licences as stated by source)

| Dataset | Use here | Licence (source) | Date | Size | Notes |
|---|---|---|---|---|---|
| VocalSketch v1.0.4 (Zenodo 13862) | E0 + human ceiling | CC BY 4.0 (Zenodo) [V] | 2015-01-09 | 2.0 GB | 40 acoustic-instrument concepts: 403 label-prompted + 400 recording-prompted included imitations from 123 participants in set 1 [C]; human 10-way identifications [V] |
| VocalSketch v1.1.2 (Zenodo 1251982 / GitHub) | adds set 2 (401 more acoustic-instrument imitations, all recording-prompted [C]) | Zenodo "other-open"; no GitHub licence file [V] | 2018-05-23 | 4.6 GB | References redistributed for all but "everyday" [V] |
| VocalImitationSet v1.1.3 (Zenodo 1340763) | E0 | CC BY 4.0 [V]. References are Freesound clips with per-file licences (credit CSV, no licence column) [V] | 2018-08-06 | 7.6 GB | 5,601 vetted imitations, 302 classes; 65 music classes / 1,247 imitations [C] |
| Fine-grained VIS (Zenodo 3538534) | E0 generalisation | CC BY 4.0 [V] | 2019-11-12 | 419 MB | 763 imitations, 108 classes |
| VimSketch (Zenodo 2596911) | train or eval QBV encoders | CC BY 4.0 [V] | 2019-03-18 | 4.5 GB | VocalSketch + VIS |
| MR20VI (QVIM 2025 DEV/EVAL, Zenodo 17453307) | QBV sanity check (no instruments) | CC BY-SA 4.0 [A36] | 2025-10-27 | 240 + 210 MB | 20 SFX classes |
| Lemaitre PLoS imitations (Zenodo 57468) | cue-fidelity studies | CC0 [A9] | 2016 | 146 MB | 32 product/interaction sounds |
| Mehrabi 2017 data (Zenodo 1215802) | pitch/loudness/centroid fidelity | CC BY 4.0 [A13] | 2017 | 21 MB | 19 musicians, 44 stimuli |
| AVP (Zenodo 5036529) | drum branch, per-user calibration | CC BY 4.0 [V] | 2021-06-28 | 231 MB | 28 participants, 9,778 boxemes [A44] |
| MTG-QBH (Zenodo 1290712) | melody robustness, laptop-mic singing | CC BY 4.0 (Zenodo record) [V] | 2012-11-13 | 223 MB | 118 a cappella queries, basic laptop mic, no post-processing [V] |
| MLEnd Hums & Whistles (Kaggle) | hum vs whistle; amateur melodies | Kaggle licence field "Unknown" [V]: evaluation only once clarified | 2022-04-22 (v8) | ≈ 12–16.5 GB | 8 songs, 235 interpreters [V] |
| HumTrans (HF dadinghh2/HumTrans) | humming transcription robustness | **CC BY-NC 4.0** [V], research/eval only | 2023-09-26 | 14.7 GB | 56.22 h, 10 music students |
| vocadito (Zenodo 5578807) | f0/note robustness across devices | CC BY 4.0 [V] | 2021-10-11 | 58.5 MB | 40 solo-singing excerpts, 7 languages |
| Lakh MIDI v0.1 | role and program priors, per-program pitch ranges | "distributed with a CC-BY 4.0 license" [V]. The MIDI files are crowd transcriptions, so use derived statistics only | – | 176,581 files (LMD-matched 45,129) [V] | P(program ∣ register percentile, note density, role) |
| Slakh2100 (Zenodo 4599666) / BabySlakh (4603870) | context-role models | CC BY 4.0 [V] | 2019-10-20 | 104 GB / 0.88 GB | Rendered from Lakh MIDI |
| ComMU | role labels (bass / pad / riff / melody…) | **CC BY-NC-SA 4.0** [A49], research only | 2023 | – | Track-role baseline 84–87% [A48] |
| NSynth / TinySOL / Good-sounds | reference timbres for prompts or auto-tagging | CC BY 4.0 [C59][C60][C62] | 2017–2020 | 73 GiB / 1.03 GB / 13.9 GB | Prompts are better rendered from the actual presets |

### A4.8 Minimum viable evaluation order [P]

1. E0 on VocalSketch using the same-trials protocol, plus the VocalImitationSet music subset. About a day; no new data.
2. Pilot E1 with 5 people.
3. Full E1 + E3.
4. E2 on 200 held-out takes for the two best system variants.
5. E4 in beta.
