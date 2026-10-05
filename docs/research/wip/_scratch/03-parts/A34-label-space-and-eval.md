# A3–A4. Label space, preset mapping, evaluation design (parent agent's draft)

Status tags used below: **[V]** checked against a primary source or released data in this session (URL or file given); **[C]** my own computation on released data (method given, reproducible); **[R]** recalled or general knowledge, not checked this session; **[P]** a proposal (design, not a fact).

---

## A3. Proposed label space and mapping to concrete presets

### A3.1 Design principles [P, grounded in V/C]

1. **Commit coarse, suggest fine.** Human listeners identify an instrument from someone's vocal imitation poorly at the instrument level and moderately at the family level. We re-analysed the released VocalSketch identification data (Cartwright & Pardo, CHI 2015; `identifications.csv`; 10-way forced choice: target plus 9 distractors from the same subset; chance 10%) **[C]**:
   - **Instrument level, 40 acoustic-instrument concepts:** listeners picked the right concept 45.1% of the time (375/831) when the imitation had been prompted by a recording and the options were recordings. When the prompt was a text label and the options were labels, they managed 35.7% (301/842). For comparison, everyday sounds scored 79.8% and 67.8%.
   - **Family level:** we mapped the 40 concepts to 8 families. Choosing a concept from the right family happened 57.5% (recording) and 50.4% (label) of the time, against a per-trial chance of 20.8%.
   - **Per family (recording / label prompt):**

     | Family | Recording prompt | Label prompt |
     |---|---|---|
     | brass | 0.61 | 0.65 |
     | woodwind | 0.62 | 0.41 |
     | plucked strings | 0.56 | 0.54 |
     | bowed strings | 0.54 | 0.31 |
     | mallet/bell | 0.52 | 0.42 |
     | small percussion | 0.74 | 0.47 |
     | cymbal/gong | 0.52 | 0.68 |
     | piano | 0.14 | 0.30 (n≈20) |

   - **Most common confusion:** woodwind heard as brass (22/102 recording-prompted; 30/107 label-prompted). Bowed strings also drift to brass and woodwind. Mallets are confused with cymbals and small percussion, and piano with plucked strings.

   This sets the ceiling for a voice-only decision. Commit automatically at the role and family level. At the preset level, offer a top-3 drawn from different families when uncertain, and lean on musical context.
2. **Three levels plus tags.**
   - **Role:** bass / lead / pad / pluck-arp / FX / drums.
   - **Family:** about 15 classes aligned with GM families.
   - **Preset:** a Strudel `s` name plus `n` variant plus a default parameter bundle.
   - **Separate articulation and effect tags:** vibrato, glide, staccato/legato, wah (formant sweep), growl, tremolo, fall/doit. These map to Strudel parameters, not to instrument identity. Some syllables encode an effect rather than an instrument. The canonical case is "wah-wah", which is by definition a vowel-quality spectral glide, made on brass with a harmon or plunger mute and on electric instruments with a pedal (Wikipedia "Wah-wah (music)", https://en.wikipedia.org/wiki/Wah-wah_(music)) **[V]**.
3. **GM alignment** keeps MIDI export trivial: every family maps to GM program numbers. The labels also line up with Strudel's `gm_*` names. GM Level 1 groups its 128 programs into 16 families of 8, from Piano 1–8 to Sound Effects 121–128 (https://en.wikipedia.org/wiki/General_MIDI; spec RP-003 at https://midi.org/general-midi-level-1) **[V]**.
4. **Open vocabulary.** Any user pack or new library is placed into the same role/family space, either from metadata (GM program in SF2 presets, SFZ/DS names) or by audio auto-tagging of a rendered test phrase. That lets the same decision logic rank it.
5. **Register is relative to the user.** "Low" means low for *this* voice. An amateur's hummed bass line typically sits an octave or more above the instrument, so the role decision uses register normalised to the user's range. Instrument placement uses free octave transposition (A3.7).

### A3.2 What Strudel actually offers (verified inventory)

- **`gm_*` soundfont instruments:** 125 active keys in `packages/soundfonts/gm.mjs` on Codeberg (HEAD `0a6d61e14a`, 2026-10-04; the file was last changed 2025-07-07 in `a6ad58a375`) **[V]**.
  - They are the 128 GM programs with the four acoustic-piano programs merged into `gm_piano`. The commented names `gm_acoustic_piano`, `gm_bright_acoustic_piano`, `gm_electric_grand_piano` and `gm_honky_tonk_piano` are folded in.
  - The 125 keys point to 868 webaudiofont preset files.
  - Source banks by file count: GeneralUserGS 235, FluidR3_GM 210 (+1 "FluidR3_GM_fible"), Aspirin 175, JCLive 123, Chaos 101, plus a few guitar and choir specialty banks: Stratocaster 6, LesPaul 5, SBAWE32 4, Acoustic_Guitar 3, Soul_Ahhs 3, LK_Godin_Nylon 1, LK_AcousticSteel 1 **[C from V file]**.
  - Variants are chosen by `n`. In `superdough/util.mjs`, `getSoundIndex = _mod(round(n), numSounds)` **[V]**, so the default `n=0` is often a JCLive or Aspirin variant. Licence provenance of the banks is in Part B §5.
  - The table in A3.6 gives, for each key, the `n` indices that point to FluidR3_GM or GeneralUser GS variants. Three keys have neither: `gm_fretless_bass`, `gm_bagpipe` and `gm_tinkle_bell` **[C]**.
  - Presets are fetched at runtime from `https://felixroos.github.io/webaudiofontdata/sound/<name>.js` (`fontloader.mjs`, `defaultSoundfontUrl`), and `setSoundfontUrl()` exists to repoint them **[V]**.
  - Commit `a6ad58a375` removed the first `gm_synth_bass_1` variant "as it doesn't work in safari" **[V]**. This matters if Auralize ships on a WebKit webview (Tauri on macOS or Linux).
- **VCSL:** 128 names in `https://strudel.b-cdn.net/vcsl.json` (prebake comment: "LICENSE: CC0 general-purpose", source `github.com/sgossner/VCSL`) **[V]**.
  - 73 entries are note-keyed pitched multisample maps; the rest are unpitched one-shot lists.
  - Every note in these maps has a single file. Dynamics appear as separate names (e.g. `xylophone_soft_pp` vs `xylophone_hard_ff`), and there are no velocity layers or round-robins in the map **[C]**.
- **Piano:** `https://strudel.b-cdn.net/piano.json`, key `piano`, sampled every minor third from A0 to C8. Its base is `https://raw.githubusercontent.com/felixroos/dough-samples/main/piano/`. The prebake comment says Salamander Grand Piano V3, "License: CC-by … Author: Alexander Holm" **[V]**.
- **Drum machines:** `tidal-drum-machines.json` has 683 keys in 71 banks (AkaiLinn … YamahaTG33, including RolandTR808 and RolandTR909). The sound types are bd, sd, hh, oh, cp, rim, lt, mt, ht, cr, rd, sh, cb, tb, perc, misc and fx. `uzu-drumkit` has 16 types and `mridangam` 13 strokes **[V]**.
- **Dirt-Samples:** 218 names in its `strudel.json` **[V]**. These are mostly one-shots and loops. Pitched or instrument-like ones include `bass`, `bass0–3`, `jvbass`, `jungbass`, `moog`, `juno`, `pad`, `padlong`, `pluck`, `sax`, `sitar`, `gtr`, `arpy`, `casio`, `stab`, `hoover`, `trump` **[V list; contents inferred from names only, not auditioned]**. Provenance and licence are in Part B §5.
- **Synths (superdough):**
  - Oscillators: `sine`/`sin`, `square`/`sqr`, `triangle`/`tri`, `sawtooth`/`saw`, `user`, `one`, `supersaw`, `pulse`, `bytebeat`, `sbd` (synth bass drum).
  - Noise: `white`, `pink`, `brown` (plus crackle in noise.mjs).
  - ZzFX: `zzfx`, `z_sine`, `z_sawtooth`, `z_triangle`, `z_square`, `z_tan`, `z_noise`.
  - Wavetables: `wt_digital*`, `wt_vgame` (`uzu-wavetables.json`) **[V]**.
- **Controls usable as articulation and effect tags** (`packages/core/controls.mjs`) **[V]**:
  - envelope: `attack`, `decay`, `sustain`, `release`; `clip`/`legato`; `velocity`, `gain`
  - filters: `lpf` (+`resonance`, `lpenv`, `lpattack` …), `hpf`, `bpf` (+`bpenv`); `vowel` (formant filter)
  - pitch modulation: `vib`/`vibmod`; pitch envelope `penv`, `pattack`, `pdecay`, `prelease`, `pcurve`
  - synthesis: FM `fm`/`fmi`, `fmh`, `fmenv`; `detune`, `unison`, `spread`
  - effects: `tremolo`, `distort`, `shape`, `crush`, `room`, `delay`
  - sample playback: `loop`, `loopBegin`, `begin`, `end`, `speed`

### A3.3 Level 1: roles [P]

| Role | Typical evidence in a take | Notes |
|---|---|---|
| **bass** | Low for the user (e.g. below the user's 25th F0 percentile); notes ≤ 1 beat; root-like leaps (4ths/5ths/octaves); repetition per bar; voiced plosive+nasal syllables ("dum", "doo", "bm") | Strong context prior: is there already a bass track? Is the track named or tagged "bass"? |
| **lead / melody** | Mid–high for the user; stepwise motion with varied rhythm; phrase-length contours | Default when nothing else fires |
| **pad / sustain** | Very long notes (≥ 1 bar), slow onsets with no consonant ("mmm", "ooh"), steady loudness, low note rate | A single voice cannot sing chords; an optional "chordify" step is a separate feature |
| **pluck / arp** | Short notes with sharp attack and fast decay ("plink", "tik", "ding"); repeated patterns, often 8ths/16ths | Overlaps with mallets, keys, guitar and pizzicato |
| **fx** | Non-musical gestures: big glides ("peeow", "zoom"), noise bursts ("kssh"), unstable pitch | |
| **drums** | Unpitched, noisy, percussive syllables (beatbox) | Separate transcription pipeline; maps to `bank()` kits |

### A3.4 Level 2: families, cues and Strudel presets [P; cue column R/literature-informed, see Part A §1]

The cue column states hypotheses to be tested in E1/E2 (A4). Cue literature, e.g. pitch, loudness, centroid and onset fidelity in imitations, is summarised in Part A §1.

| # | Family (GM programs, 1-based) | Typical imitation cues (hypotheses) | Strudel presets: built-in `gm_*` | VCSL / other built-ins | Default tags / params |
|---|---|---|---|---|---|
| F1 | **Keys**: piano, e-piano, harpsichord, clav (1–8) | Percussive onset + natural decay ("plink", "dong", "bing"); Rhodes: soft round "dow"/"bwow"; clav: funky "wacka"/"chk" | `gm_piano`, `gm_epiano1`, `gm_epiano2`, `gm_harpsichord`, `gm_clavinet` | `piano` (Salamander), `steinway`, `kawai`, `piano1`, `fmpiano`, `clavisynth` | clip 1, release 0.3–1 |
| F2 | **Mallets and bells** (9–16, 109 kalimba, 113 tinkle bell, 115 steel drums) | "ting", "ding", "tink" (/t/,/d/ + /i/), high, very sharp attack; ringing "-ng" tail means long decay; marimba/xylo: woody "tok"/"dok"; vibes: sustained "ding" + amplitude tremolo; tubular bells: low "dong"/"bong" | `gm_glockenspiel`, `gm_celesta`, `gm_music_box`, `gm_vibraphone`, `gm_marimba`, `gm_xylophone`, `gm_tubular_bells`, `gm_dulcimer`, `gm_kalimba`, `gm_tinkle_bell`, `gm_steel_drums` | `glockenspiel`, `vibraphone(_soft/_bowed)`, `marimba`, `xylophone_*`, `tubularbells(2)`, `handchimes`, `handbells`, `kalimba…kalimba5`, `balafon*`, `wineglass*`, `belltree`, `marktrees` | Let ring; transpose up 1–2 octaves for glock/celesta/music box |
| F3 | **Organ and free reeds** (17–24) | Flat sustained loudness, abrupt on/off, no decay ("hmmm"); harmonica: breathy, bends, hand-"wah"; accordion: nasal reedy "eee" with bellows swells | `gm_drawbar_organ`, `gm_percussive_organ`, `gm_rock_organ`, `gm_church_organ`, `gm_reed_organ`, `gm_accordion`, `gm_harmonica`, `gm_bandoneon` | `organ_4inch/8inch/full`, `pipeorgan_loud/quiet(_pedal)`, `harmonica(_soft/_vib)`, `super64(_acc/_vib)` | `vib` for harmonica vibrato |
| F4 | **Guitar and plucked** (25–32, 47 harp, 105–108 sitar/banjo/shamisen/koto) | "twang", "dang", "jang", "dun" with nasal decay; strums "chk-a-chk"; muted: very short "chk"/"tik"; distortion: buzzy growl "bzzz"/"rrr", "neeow" bends; harmonics: high "ping"; sitar: nasal "twaang" + bends; harp: glissando arpeggios | `gm_acoustic_guitar_nylon/steel`, `gm_electric_guitar_jazz/clean/muted`, `gm_overdriven_guitar`, `gm_distortion_guitar`, `gm_guitar_harmonics`, `gm_orchestral_harp`, `gm_banjo`, `gm_sitar`, `gm_shamisen`, `gm_koto` | `harp`, `folkharp`, `strumstick`, `dantranh(_tremolo/_vibrato)`, `psaltery_pluck`; Dirt `gtr`, `sitar` | wah tag maps to `bpf`/`lpf` modulation |
| F5 | **Bass** (33–40 + synth) | Low for user; "doo", "dum", "bm", "bom"; short notes; acoustic/upright: soft "doom" with decay, walking quarters; pick: brighter "dak"; slap: percussive "thup"/"pop" with octave pops; fretless: "mwah" slides; synth bass: "bwow"/"wub"/"vvv"/"zzz", sustained, glides, filter-sweep vowels; sub: pure low "oom" | `gm_acoustic_bass`, `gm_electric_bass_finger`, `gm_electric_bass_pick`, `gm_fretless_bass`, `gm_slap_bass_1/2`, `gm_synth_bass_1/2`, `gm_lead_8_bass_lead` | Synth: `sawtooth`/`square`/`supersaw` + `lpf`+`lpenv`; `sine` for sub; Dirt `jvbass`, `bass*`, `moog` | Transpose into E1–G3; glide tag maps to `penv`-style slides or note glides |
| F6 | **Bowed strings, solo** (41–45, 111 fiddle) | Legato connected notes ("nyaa", "naa", "mmm"), swells within a note, vibrato ≈ 5–7 Hz, portamento between notes; violin high; viola/cello mid-low "mmm"/"vvv"; contrabass very low; tremolo: rolled "rrrr" | `gm_violin`, `gm_viola`, `gm_cello`, `gm_contrabass`, `gm_fiddle`, `gm_tremolo_strings` | `psaltery_bow` | `attack` 0.05–0.2, `vib` |
| F7 | **Ensemble / orchestral** (46 pizz, 48 timpani, 49–52, 56 orchestra hit) | Long swells from silence ("mmmAAH") suggest ensemble; pizz: short "pip"/"plip"; hit: "BWAH!" stab | `gm_string_ensemble_1/2`, `gm_synth_strings_1/2`, `gm_pizzicato_strings`, `gm_orchestra_hit`, `gm_timpani` | `timpani*` (VCSL, unpitched lists) | slow `attack` for ensembles |
| F8 | **Brass** (57–64) | "bwaa", "pah", "taa", "ba-da-da"; bright, buzzy (lip-buzz), loud, marcato; falls/doits at note ends; trumpet mid-high; trombone low-mid with slides; tuba very low "oom-pah"; horn mellow "oh"/"ooh"; muted: thin nasal "nyee" or "wah-wah"; section: short "BAP!" stabs; synth brass: sustained "bwaa" + filter swell | `gm_trumpet`, `gm_trombone`, `gm_tuba`, `gm_muted_trumpet`, `gm_french_horn`, `gm_brass_section`, `gm_synth_brass_1/2` | Dirt `trump` | fall tag maps to a pitch envelope |
| F9 | **Reeds** (65–72, 110 bagpipe, 112 shanai) | Sax: "doo-dah"/"dwee"/"bwee", blues bends, growl, breathy subtone, vibrato; clarinet: hollow "oo"/"doo"; oboe: thin nasal "nee"; bassoon: low comic staccato "bup"; register picks soprano/alto/tenor/bari | `gm_soprano_sax`, `gm_alto_sax`, `gm_tenor_sax`, `gm_baritone_sax`, `gm_clarinet`, `gm_oboe`, `gm_english_horn`, `gm_bassoon`, `gm_shanai`, `gm_bagpipe` | `sax(_stacc/_vib)`, `saxello(_stacc/_vib)`; Dirt `sax` | `vib`; growl tag maps to `distort`/`shape` |
| F10 | **Flutes and pipes** (73–80) | **Whistling**: near-sinusoidal, F0 typically above ~500 Hz, weak harmonics, no formants; suggests flute, piccolo, whistle, ocarina or recorder. Breathy "hoo"/"foo" with air noise suggests pan flute, shakuhachi or blown bottle; tongued "tu-tu" suggests flute or recorder staccato | `gm_flute`, `gm_piccolo`, `gm_recorder`, `gm_pan_flute`, `gm_blown_bottle`, `gm_shakuhachi`, `gm_whistle`, `gm_ocarina` | `recorder_{soprano,alto,tenor,bass}_{stacc,vib,sus}`, `ocarina(_vib)`, `ocarina_small(_stacc)` | `vib` |
| F11 | **Voice and choir** (53–55, 86 voice lead, 92 choir pad) | Sung vowels "aah"/"ooh"/"la" with clear formants and singing vibrato. In Perform mode this is chosen when the user wants a vocal-ish timbre; otherwise Replicate mode is the better fit | `gm_choir_aahs`, `gm_voice_oohs`, `gm_synth_choir`, `gm_lead_6_voice`, `gm_pad_choir` | synth + `vowel` | |
| F12 | **Synth lead** (81–88 + oscillators) | Steady, no natural decay, robotic; glides/portamento ("weee", "neee"); hollow "oo-oo" suggests square; buzzy "eee"/"zzz" suggests saw; chiptune "bip-bip" arpeggios | `gm_lead_1_square`, `gm_lead_2_sawtooth`, `gm_lead_3_calliope`, `gm_lead_4_chiff`, `gm_lead_5_charang`, `gm_lead_7_fifths` | `square`, `sawtooth`, `triangle`, `pulse`, `supersaw`, FM (`fm`,`fmh`), `wt_*`, `z_*` | `lpf`, `vib`, `detune`/`unison` |
| F13 | **Synth pad / atmosphere** (89–96, 97–104 partly) | Very long notes, fade-in onsets, steady or slowly evolving | `gm_pad_new_age`, `gm_pad_warm`, `gm_pad_poly`, `gm_pad_choir`, `gm_pad_bowed`, `gm_pad_metallic`, `gm_pad_halo`, `gm_pad_sweep`, `gm_fx_atmosphere`, `gm_fx_soundtrack`, `gm_fx_crystal`, `gm_fx_echoes` | `supersaw`/`sawtooth` + slow `attack`, long `release`, `lpf`; Dirt `pad`, `padlong` | `attack` 0.3–1, `release` 1–3, `room` |
| F14 | **FX** (97–104 partly, 120–128) | "pew", "zoom", "whoosh", "kssh", rising/falling sweeps, noise | `gm_fx_sci_fi`, `gm_fx_goblins`, `gm_fx_brightness`, `gm_fx_rain`, `gm_reverse_cymbal`, `gm_seashore`, `gm_bird_tweet`, `gm_telephone`, `gm_helicopter`, `gm_applause`, `gm_gunshot`, `gm_breath_noise`, `gm_guitar_fret_noise` | `siren`, `trainwhistle`, `ballwhistle`, `flexatone`, `vibraslap`, `ratchet`; `white`/`pink`/`brown` + `penv`; `zzfx` | |
| F15 | **Drums and percussion** (unpitched; 114 agogo, 116–119) | Beatbox: kick "b"/"boom"/"puh", snare "pf"/"psh"/"k", hats "ts"/"t", open hat "tss" | `gm_taiko_drum`, `gm_melodic_tom`, `gm_synth_drum`, `gm_woodblock`, `gm_agogo` | `bank("RolandTR808")` etc. (71 banks), `uzu-drumkit`; VCSL `bongo`, `conga`, `cajon`, `darbuka`, `framedrum`, `tambourine`, `shaker_*`, `clave`, `cowbell`, `triangles`, `guiro`, `woodblock`, …; `mridangam_*` | Separate pipeline |

**Your five examples** (cue rationale; to be validated in E1/E2) [P]:

| Vocalisation | Most plausible family | Within-family choice | Other candidates for the top-3 |
|---|---|---|---|
| "doo-doo-doo", low | F5 bass (role = bass) | Upright/finger bass (`gm_acoustic_bass`, `gm_electric_bass_finger`) if notes are soft-decaying; synth bass (`sawtooth`+`lpf`, `gm_synth_bass_1`) if sustained/buzzy or EDM context | F8 tuba/trombone (very legato, "oom-pah" rhythm), F6 cello pizz/arco |
| whistle | F10 flutes (whistling is near-sinusoidal) | `gm_flute` in mid register; `gm_piccolo` or `gm_whistle` when very high; `gm_ocarina`/`recorder_*` for simple tunes | F12 sine/square lead, F2 glockenspiel (if staccato) |
| "bwaaa" | F8 brass (plosive /b/ + open /a/ + bright buzz) | `gm_trumpet` mid-high; `gm_trombone` low with slides; `gm_brass_section` for short stabs; `gm_synth_brass_1` in synth context | F9 sax (bends/growl), F12 saw lead |
| "ting ting" | F2 mallets/bells (/t/ + /i/ + ringing "-ng") | `gm_glockenspiel`/`gm_celesta`/`gm_music_box` high; `gm_vibraphone` if sustained; if unpitched, VCSL `triangles`/`fingercymbal` | F1 piano high, F4 guitar harmonics, kalimba |
| "wah-wah" | An **effect tag** (formant sweep) plus a host family | Muted brass (`gm_muted_trumpet`) if brassy and mid-high; wah guitar (`gm_electric_guitar_clean` + modulated `bpf`/`lpf`) if rhythmic funk; filter-envelope synth (`sawtooth` + `lpenv`, or `vowel`) in electronic context | Harmonica (hand wah) |

### A3.5 Within-family preset choice [P]

Score each candidate preset *p* in the chosen family on the following.

- **(i) Range fit after the best octave shift.** Find *k* ∈ {−3…+3} octaves that minimises the share of notes outside p's idiomatic range, plus a penalty of λ|k|.
  - Use the sampled key ranges where known, e.g. VCSL maps:
    - `sax` G#1–E5, `glockenspiel` G4–C7, `marimba` F1–C6, `vibraphone` F2–E5, `tubularbells` C3–E4, `harp` E1–F7, `recorder_soprano_sus` C4–C6, `ocarina` A3–C#5, `kalimba` B2–B4
    - note names as given by the Strudel maps' keys **[C]**
  - Use typical sounding ranges for the rest **[R]**:
    - woodwinds and brass: flute C4–C7, piccolo D5–C8, clarinet D3–B♭6, oboe B♭3–A6, bassoon B♭1–E5, trumpet E3–B♭5, horn B1–F5, trombone E2–F5, tuba D1–F4
    - strings: violin G3–A7, cello C2–A5, contrabass and bass guitar E1–G4, guitar E2–E6
  - Better still, derive per-program percentile ranges from Lakh MIDI (A4.7).
- **(ii) Articulation match.** Staccato points to pizz, marimba or muted. Legato and vibrato point to arco strings, sax or flute. Long fades point to pads.
- **(iii) Style/genre prior** from project tempo and existing tracks (e.g. EDM favours synth bass, jazz favours upright).
- **(iv) Availability and licence-safety of the variant** (A3.6).
- **(v) Per-user preference bias.**

### A3.6 Licence-safe `n` variants for `gm_*` presets [C from gm.mjs; licence verdicts in Part B]

`n` indices that select FluidR3_GM or GeneralUser GS variants, with each key's GM program (1-based) and total variant count. Everything else comes from JCLive, Aspirin, Chaos or specialty banks; see Part B §5 for their licence status.

| key | GM | n range | FluidR3 n | GeneralUser n |
|---|---|---|---|---|
| gm_piano | 1–4 | 0–31 | 1,5,9,13,18,26,30 | 4,6,10,14,15,19,22,27,31 |
| gm_epiano1 | 5 | 0–10 | 1,5 | 4,6,7,8,9,10 |
| gm_epiano2 | 6 | 0–8 | 1,5 | 4,6,7,8 |
| gm_harpsichord | 7 | 0–7 | 1 | 4,6,7 |
| gm_clavinet | 8 | 0–3 | 1 | – |
| gm_celesta | 9 | 0–5 | 3,5 | 4 |
| gm_glockenspiel | 10 | 0–4 | 3 | 4 |
| gm_music_box | 11 | 0–4 | 3 | 4 |
| gm_vibraphone | 12 | 0–5 | 3,5 | 4 |
| gm_marimba | 13 | 0–6 | 3,5 | 4,6 |
| gm_xylophone | 14 | 0–5 | 3,5 | 4 |
| gm_tubular_bells | 15 | 0–5 | 2,4 | 3,5 |
| gm_dulcimer | 16 | 0–4 | 2,4 | 3 |
| gm_drawbar_organ | 17 | 0–6 | 3,6 | 4 |
| gm_percussive_organ | 18 | 0–5 | 3,4,5 | – |
| gm_rock_organ | 19 | 0–4 | 3 | 4 |
| gm_church_organ | 20 | 0–4 | 3 | 4 |
| gm_reed_organ | 21 | 0–7 | 3,6 | 4,7 |
| gm_accordion | 22 | 0–6 | 1,4 | 2,5,6 |
| gm_harmonica | 23 | 0–5 | 0,5 | 4 |
| gm_bandoneon | 24 | 0–9 | 3,5,8,9 | 4,6 |
| gm_acoustic_guitar_nylon | 25 | 0–8 | 3 | 4 |
| gm_acoustic_guitar_steel | 26 | 0–9 | 3 | 4,7,9 |
| gm_electric_guitar_jazz | 27 | 0–8 | 3 | 4,6 |
| gm_electric_guitar_clean | 28 | 0–8 | 2 | 3,6 |
| gm_electric_guitar_muted | 29 | 0–9 | 7,9 | 2,8 |
| gm_overdriven_guitar | 30 | 0–9 | 0 | 3 |
| gm_distortion_guitar | 31 | 0–6 | 0 | 3 |
| gm_guitar_harmonics | 32 | 0–2 | 1 | – |
| gm_acoustic_bass | 33 | 0–3 | 1 | – |
| gm_electric_bass_finger | 34 | 0–3 | 1 is **broken**: it references `0330_FluidR3_GM_sf2_fible`, which returns HTTP 404. The real `0330_FluidR3_GM_sf2_file` exists but is unreferenced | 3 |
| gm_electric_bass_pick | 35 | 0–4 | 1 | 3 |
| gm_fretless_bass | 36 | 0–1 | – | – |
| gm_slap_bass_1 | 37 | 0–3 | 2 | – |
| gm_slap_bass_2 | 38 | 0–2 | 1 | – |
| gm_synth_bass_1 | 39 | 0–8 | 1,3 | 4,5,6,7,8 |
| gm_synth_bass_2 | 40 | 0–6 | 1,4,5 | 2,6 |
| gm_violin | 41 | 0–8 | 3,6 | 4,7,8 |
| gm_viola | 42 | 0–4 | 1,4 | 2 |
| gm_cello | 43 | 0–5 | 1,4 | 2,5 |
| gm_contrabass | 44 | 0–2 | – | 2 |
| gm_tremolo_strings | 45 | 0–5 | – | 2,4,5 |
| gm_pizzicato_strings | 46 | 0–5 | 2,5 | 3 |
| gm_orchestral_harp | 47 | 0–4 | 1,4 | 2 |
| gm_timpani | 48 | 0–5 | 2,4 | 3,5 |
| gm_string_ensemble_1 | 49 | 0–10 | 2,6 | 3,7,9,10 |
| gm_string_ensemble_2 | 50 | 0–6 | 2 | 3,5,6 |
| gm_synth_strings_1 | 51 | 0–6 | 3,5,6 | 1,4 |
| gm_synth_strings_2 | 52 | 0–3 | – | 2,3 |
| gm_choir_aahs | 53 | 0–8 | 2,6 | 3 |
| gm_voice_oohs | 54 | 0–5 | 2,4 | 3 |
| gm_synth_choir | 55 | 0–4 | 2,4 | 3 |
| gm_orchestra_hit | 56 | 0–4 | 2,4 | 3 |
| gm_trumpet | 57 | 0–3 | 0 | – |
| gm_trombone | 58 | 0–4 | 2 | 3,4 |
| gm_tuba | 59 | 0–3 | 0 | 3 |
| gm_muted_trumpet | 60 | 0–4 | 3 | 4 |
| gm_french_horn | 61 | 0–4 | 1,4 | 2 |
| gm_brass_section | 62 | 0–4 | 3 | 4 |
| gm_synth_brass_1 | 63 | 0–3 | 1,3 | – |
| gm_synth_brass_2 | 64 | 0–6 | 2,4,5,6 | – |
| gm_soprano_sax | 65 | 0–4 | 3,4 | – |
| gm_alto_sax | 66 | 0–5 | 2,5 | 3 |
| gm_tenor_sax | 67 | 0–3 | – | 3 |
| gm_baritone_sax | 68 | 0–5 | 3,5 | 4 |
| gm_oboe | 69 | 0–4 | 2,4 | 3 |
| gm_english_horn | 70 | 0–3 | 2,3 | – |
| gm_bassoon | 71 | 0–3 | 1,3 | 2 |
| gm_clarinet | 72 | 0–5 | 3,5 | 4 |
| gm_piccolo | 73 | 0–4 | 2,4 | 3 |
| gm_flute | 74 | 0–4 | 2,4 | 3 |
| gm_recorder | 75 | 0–4 | 3 | 4 |
| gm_pan_flute | 76 | 0–7 | 1,6 | 4,7 |
| gm_blown_bottle | 77 | 0–4 | 0,4 | 3 |
| gm_shakuhachi | 78 | 0–4 | 1,3 | 4 |
| gm_whistle | 79 | 0–3 | 0 | – |
| gm_ocarina | 80 | 0–3 | 0 | 3 |
| gm_lead_1_square | 81 | 0–2 | 2 | – |
| gm_lead_2_sawtooth | 82 | 0–6 | 3 | 4,6 |
| gm_lead_3_calliope | 83 | 0–6 | 3,5 | 4,6 |
| gm_lead_4_chiff | 84 | 0–5 | 2,4 | 3,5 |
| gm_lead_5_charang | 85 | 0–9 | 1,7,9 | 4,8 |
| gm_lead_6_voice | 86 | 0–5 | 2,3 | 4 |
| gm_lead_7_fifths | 87 | 0–4 | – | 3 |
| gm_lead_8_bass_lead | 88 | 0–4 | 3 | 4 |
| gm_pad_new_age | 89 | 0–11 | 3,6 | 4,7,9,10,11 |
| gm_pad_warm | 90 | 0–6 | 3,6 | 4 |
| gm_pad_poly | 91 | 0–6 | 2,5 | 3,6 |
| gm_pad_choir | 92 | 0–5 | 0 | 3,4 |
| gm_pad_bowed | 93 | 0–4 | – | 2,4 |
| gm_pad_metallic | 94 | 0–6 | 2,5 | 3,6 |
| gm_pad_halo | 95 | 0–7 | 1,5 | 2,6 |
| gm_pad_sweep | 96 | 0–6 | 2,5 | 3,6 |
| gm_fx_rain | 97 | 0–5 | 0,4 | 2,5 |
| gm_fx_soundtrack | 98 | 0–4 | 0,3 | 2,4 |
| gm_fx_crystal | 99 | 0–9 | 4 | 3,6,7,8,9 |
| gm_fx_atmosphere | 100 | 0–12 | 3,6,9 | 4,7 |
| gm_fx_brightness | 101 | 0–11 | 3,6,10 | 4,7,11 |
| gm_fx_goblins | 102 | 0–8 | 0,6 | 4 |
| gm_fx_echoes | 103 | 0–9 | 0,6 | 4,7,9 |
| gm_fx_sci_fi | 104 | 0–8 | 0,6,8 | 3,7 |
| gm_sitar | 105 | 0–6 | 1,5 | 4,6 |
| gm_banjo | 106 | 0–5 | 0 | 4,5 |
| gm_shamisen | 107 | 0–6 | 1,5 | 4,6 |
| gm_koto | 108 | 0–8 | 0,5 | 4,6,7,8 |
| gm_kalimba | 109 | 0–4 | 1 | 4 |
| gm_bagpipe | 110 | 0 | – | – |
| gm_fiddle | 111 | 0–8 | 3,6 | 4,7,8 |
| gm_shanai | 112 | 0–4 | 1 | 4 |
| gm_tinkle_bell | 113 | 0 | – | – |
| gm_agogo | 114 | 0–5 | 3,5 | 4 |
| gm_steel_drums | 115 | 0–5 | 0,5 | 4 |
| gm_woodblock | 116 | 0–8 | 3,5,7 | 4,6,8 |
| gm_taiko_drum | 117 | 0–9 | 1,5,7,9 | 4,6,8 |
| gm_melodic_tom | 118 | 0–8 | 3,5,7,8 | 4,6 |
| gm_synth_drum | 119 | 0–6 | 3,5 | 4,6 |
| gm_reverse_cymbal | 120 | 0–8 | 3 | 4,5,6,7,8 |
| gm_guitar_fret_noise | 121 | 0–7 | 3 | 4,6,7 |
| gm_breath_noise | 122 | 0–7 | 0 | 4,6,7 |
| gm_seashore | 123 | 0–15 | 3 | 4,6,9,11,13,14,15 |
| gm_bird_tweet | 124 | 0–6 | 0 | 3,4,5,6 |
| gm_telephone | 125 | 0–9 | 3 | 5,7,9 |
| gm_helicopter | 126 | 0–15 | 2,4,7 | 3,5,8–15 |
| gm_applause | 127 | 0–14 | 3 | 4,6,8,10,12,14 |
| gm_gunshot | 128 | 0–10 | 3 | 4,6,8,9,10 |

Size and hosting: the 867 resolvable preset files referenced by `gm.mjs` total **144.9 MB**. By source bank: FluidR3 52.7 MB, GeneralUserGS 30.0, JCLive 26.9, Aspirin 14.4, Chaos 4.8, Stratocaster 4.6, Soul_Ahhs 3.8, LesPaul 3.5, Acoustic_Guitar 2.4, SBAWE32 0.8, LK_* 0.9. They are served from `felixroos/webaudiofontdata`, a GitHub fork of `surikov/webaudiofontdata`; GitHub detects its licence as MIT; last push 2019-03-07; repo 326 MB including the source `.sf2` files **[V via GitHub API trees]**. A licence-safe FluidR3 + GeneralUser subset would be about 83 MB and could be bundled or cached locally.

(Index lists come from the order of uncommented entries in `gm.mjs` at HEAD `0a6d61e14a`. They break if upstream reorders the list. Auralize should pin the preset *file names*, e.g. `0000_FluidR3_GM_sf2_file`, in its own map rather than rely on `n`.)

### A3.7 Register normalisation and octave placement [P; numbers R]

- Estimate the user's range in one of three ways:
  - (a) a 20-second calibration: lowest and highest comfortable note, plus a spoken sentence for median speaking F0;
  - (b) a running percentile of F0 over all their takes;
  - (c) zero-shot, using population defaults. Typical adult singing ranges are roughly E2–E4 for bass voices up to C4–C6 for sopranos **[R]**.
- Role evidence comes from the take's median F0 as a percentile of the user's range. Bass is likely below about the 25th percentile and lead above the median.
- Absolute pitch then matters only for placement. The octave shift is chosen per preset (A3.5 i) and written explicitly into the generated code, e.g. `note("c2 g2 …")`, so the code stays the source of truth.
- Whistling sits far above the singing range, roughly 0.5–3+ kHz **[R]**. Detect it by its near-sinusoidal spectrum and treat its register separately. Do not read it as "very high melody".

### A3.8 Scoring and learning model [P]

A log-linear ranker over candidate presets *p* (all built-ins plus user packs, each tagged with role, family, range and style):

```
s(p) = w_ac·log P_ac(fam(p) | take)          # acoustic evidence: descriptor rules ⊕ imitation↔render similarity ⊕ optional CLAP prompts
     + w_role·log P(role(p) | reg_norm, rhythm, context)
     + w_fit·rangefit(p, notes)              # best octave shift, A3.5(i)
     + w_sty·log P(p | style/genre, other tracks)
     + w_art·artic_match(p, tags)
     + b_user(p) + b_user(fam(p))            # per-user learned biases
```

- **Zero-shot:** hand-set weights plus descriptor rules. Weights can be fitted later on E1 data with a small logistic or ranking model (pairwise hinge), all CPU.
- **Analysis-by-synthesis retrieval** is the most general acoustic term.
  - Render the transcribed notes with each candidate preset; this is an offline Strudel render, a few seconds total.
  - Embed both the take and the renders with an imitation↔sound encoder (QVIM-style, Part A §2).
  - Use cosine similarity as evidence.
  - It works unchanged for any user pack. It costs N renders plus N embeddings per take, which is fine offline. **Feasibility [V]:** Strudel already has an offline renderer, `renderPatternAudio(pattern, cps, begin, end, sampleRate, maxPolyphony, multiChannelOrbits, downloadName)` in `packages/webaudio/webaudio.mjs`. It builds an `OfflineAudioContext`, renders in 1-cycle chunks (whole-buffer on Firefox) and encodes WAV; chunked rendering landed in commit `0a0afcf73f` on 2026-08-04 and a Firefox fix on 2026-08-13. As shipped, it swaps the global audio context and triggers a file download rather than returning the buffer. Auralize would need a small variant that returns the `AudioBuffer` and runs in a hidden renderer window, so live playback is not disturbed. This is an inference: `OfflineAudioContext` is a main-thread API in browsers, so a Web Worker cannot host it.
- **Top-3 diversity:** pick the arg-max, then re-rank the rest by `s(p) − μ·[fam(p) ∈ chosen families]` (maximal-marginal-relevance style). Auto-commit only when the top-1 family's calibrated probability exceeds a threshold tuned on E1 for, say, 90% precision.
- **Per-user adaptation from corrections:**
  - Feedback strength:
    - Accept without change: weak positive.
    - Swap to suggestion #2 or #3: strong positive for the chosen preset, negative for the rejected one.
    - Browse and pick something else: strongest signal.
  - Two update options:
    - (a) Online logistic updates of `b_user` (a few parameters per family and role).
    - (b) A Dirichlet-smoothed count model per cue cluster: `P_u(f|k) = (n_ukf + β·P_glob(f|k)) / (n_uk + β)`, where *k* is a k-means cluster of the take embedding.
  - A kNN over the user's own labelled takes can be blended in with weight n/(n+n₀).
  - All of these are tiny, local and transparent.
- **Explanations:** show the cue chips that drove the choice ("low register", "plosive attack", "vibrato", "whistle"). Offer a short "say *bwaa* for brass, whistle for flute" cheat-sheet so users learn to steer. That turns syllables into a soft control vocabulary, much like drum or scat mnemonics.

### A3.9 Mapping user packs into the label space [P]

- **SF2/SF3:** use the preset's GM bank/program when present, which gives family directly. Otherwise parse names (keyword lexicon: "bass", "pad", "brass", "str", "flute", …).
- **SFZ / Decent Sampler:** file and group names plus key ranges.
- **WAV folders:** folder names, pitch detection on files, and the key range.
- **Fallback for everything:** audio auto-tagging of a rendered C-major test phrase with an instrument tagger, or with the same embedding used for retrieval.
- Store `{role, family, range, style}` in the generated `strudel.json` sidecar.

---

## A4. Evaluation design

### A4.1 What to measure [P]

1. **Family and role accuracy versus the imitator's intent:**
   - top-1 and top-3 accuracy;
   - macro-averaged (balanced) accuracy;
   - MRR over the family ranking;
   - confusion matrices.
2. **Preset-level hit@k against an *acceptable set*.** Many presets are plausible for one take, so the acceptable set is defined from listener ratings (A4.4). We report plausible@1 and plausible@3.
3. **Calibration:**
   - ECE of the top-1 family probability;
   - coverage at a fixed precision, e.g. the share of takes auto-committed at ≥ 90% precision.
4. **Personalisation curve:** online accuracy after k = 0, 1, 3, 5, 10 corrections, simulated chronologically per participant.
5. **Human ceiling:** listeners' family identification of the same takes. Report system–human agreement as Cohen's κ, and accuracy as a fraction of the human ceiling.
6. **Robustness slices:** mic type (laptop built-in / headset / phone), measured SNR, voice F0 range, musical experience, first language (syllable conventions differ), take length.

### A4.2 E0: offline benchmark on existing imitation datasets (cheap, first) [P using V datasets]

Map dataset classes into our families. The VocalSketch mapping is given in A3.1. For VocalImitationSet, the 65 "Music" classes are listed below. Evaluate zero-shot family classification. The candidates are descriptor rules, CLAP prompts, and QVIM-style retrieval against renders of `gm_*` presets.

- **VocalSketch acoustic-instruments subset** (40 concepts):
  - **[V/C] Size.** 803 included imitations from 123 participants in set 1 (403 label-prompted, 400 recording-prompted), plus `vocal_imitations_set2`.
  - **Human identification data** is included (A3.1 numbers), so the system can be compared directly against human forced-choice accuracy on the same items.
  - **The 40 concepts:**
    - brass: trumpet, trombone, tuba, horn
    - woodwinds: clarinet, oboe, bassoon, alto sax, flute
    - strings: violin, viola, cello and bass, each bowed and plucked; guitar
    - piano
    - mallets: orchestra bells, crotale, xylophone, marimba, vibraphone (sustained and bowed)
    - 15 percussion concepts
  - **Caveat: these are mostly single notes or gestures, not melodic phrases.**
- **VocalImitationSet** v1.1.3:
  - 302 AudioSet classes, 65 under "Music" **[V]**.
  - 1,247 included imitations of music classes from 236 participants **[C]**.
  - Expert quality ratings from 0 to 100 come with it (`vocal_imitations_assessment.txt`) **[V]**.
  - The music classes cover:
    - free reeds and pipes: accordion, bagpipes, harmonica, didgeridoo
    - bells: bicycle, wind chime, church, jingle, tuning fork
    - bowed strings: cello, double bass, string section, violin pizzicato
    - brass: bugle, cornet, French horn, trombone, trumpet
    - voices and ensembles: choir, musical ensemble, orchestra
    - keyboards: harp, harpsichord, electronic and Hammond organ, electric piano, Mellotron, sampler
    - percussion: cowbell, crash, hi-hat, drum machine, bass drum, drum roll, rimshot, tabla, timpani, gong, maraca, tambourine, wood block
    - mallets: glockenspiel, marimba/xylophone, vibraphone, tubular bells
    - plucked strings: banjo, acoustic guitar, bass guitar, electric guitar, steel/slide guitar, strum, tapping, mandolin, sitar, ukulele, zither
    - other: scratching, singing bowl, theremin
    - woodwinds: bassoon, clarinet, flute, oboe, alto and soprano sax
- **Fine-grained VocalImitationSet:** 763 imitations of 108 classes with several references per class. It tests generalisation across different recordings of the same instrument **[V]**.
- **QVIM 2025 evaluation data:** see Part A §2.
- **Protocol:**
  - Participant-disjoint splits (speaker leakage is the main trap).
  - Report family top-1/top-3 and macro accuracy with 95% bootstrap CIs, resampling participants.
  - Report the human ceiling on VocalSketch items.

### A4.3 E1: prompted-imitation corpus ("Auralize-Imitate") — the main benchmark [P]

- **Participants:** 30–40 amateurs, balanced across voice types and genders, several first languages. They record on their own laptop or headset in their own room, through a browser recorder (jsPsych, MIT; repo pushed 2026-09-28, https://github.com/jspsych/jsPsych **[V]**). Use a count-in at a fixed project tempo, matching the app.
- **Consent:** release the recordings under CC BY 4.0, so the corpus can be shipped as a public benchmark and used for training.
- **Stimuli:**
  - About 24 target presets, roughly 2 per family F1–F14, rendered from Strudel itself, so the ground-truth preset is exact.
  - Each target is crossed with three phrase types: a bass riff, a lead melody, and a sustained/pad line.
- **Prompt conditions** (within-subject, counterbalanced). These mirror VocalSketch's label-prompt vs recording-prompt design, which its CSVs record as `stimulus_type` **[V]**:
  - **C1, audio-prompted:** hear the instrument play the phrase, then imitate it.
  - **C2, name-prompted:** "play this melody as a *trumpet*". A neutral sine guide gives the notes, which tests imagined timbre, closest to real use.
  - **C3, free choice:** the participant picks any instrument from the 15 families and performs their own phrase. This is the most ecological condition; the label is their stated intent.
- **Load:** about 40 takes per participant, 20–25 min, giving about 1,200–1,600 takes.
- **Power:** at p ≈ 0.6 with n = 1,200 takes, 40 per participant and an assumed ICC of 0.05, the design effect is 1 + 39 × 0.05 ≈ 3. The effective n is about 400, so the 95% CI half-width is about ±4.8 pp overall. Per family (about 80–100 takes) it is about ±10–15 pp.
- **Comparisons:**
  - System variants are compared on the same takes with McNemar tests.
  - Accuracy is modelled with mixed-effects logistic regression: random intercepts for participant and target preset; fixed effects for condition, family and mic type.
- **Also collect:**
  - a 20 s range calibration, to test register normalisation;
  - the participant's self-rated satisfaction with each take (as in VocalSketch);
  - a short background survey.

### A4.4 E2: perceptual plausibility ratings [P]

- **Stimuli per test take:** the take itself, followed by the transcribed phrase rendered with:
  - (a) the system's top-1,
  - (b) the intended preset,
  - (c) a random preset with the same role but a different family,
  - (d) an anchor with a different role and family.
  - Order is randomised and the renders are loudness-matched.
- **Question:** "How well does this instrument fit what the person was imitating?" Two equivalent response formats:
  - ACR 1–5 (ITU-T P.800 style, https://www.itu.int/rec/T-REC-P.800 **[V]**);
  - a 0–100 slider in a MUSHRA-like multi-stimulus page without a hidden reference (ITU-R BS.1534, https://www.itu.int/rec/R-REC-BS.1534 **[V]**).
- **Pairwise alternative:** "which fits better?", analysed with a Bradley–Terry model (choix, MIT, https://github.com/lucasmaystre/choix **[V]**).
- **Tooling:** webMUSHRA (Fraunhofer custom permissive licence with source-availability terms; repo pushed 2026-05-20, https://github.com/audiolabs/webMUSHRA **[V]**) or BeaqleJS (GPL-3.0; last push 2019, https://github.com/HSU-ANT/beaqlejs **[V]**).
- **Raters:** at least 5 per take; 200 takes × 4 renders × 5 ratings = 4,000 judgements, about 20 raters × 30 min. Include a headphone screen (Woods et al. 2017, *Atten. Percept. Psychophys.* 79:2064–2072; code BSD-2-Clause, https://github.com/mcdermottLab/HeadphoneCheck **[V]**) and attention-check trials, where the anchor must be rated low.
- **Analysis:**
  - cumulative-link mixed models for ACR (R `ordinal`, GPL-2|3, CRAN version 2026.7-26 **[V]**);
  - mean ratings with participant-bootstrap CIs;
  - the win-rate of system top-1 against the intended preset. If it is near 50%, the system's choices are as plausible as the imitator's own intent.
- **Acceptable set:** presets with mean rating ≥ 3.5/5, or win-rate ≥ 0.4 against the intended preset. This set feeds plausible@k in A4.1.

### A4.5 E3: human ceiling and agreement [P]

Listeners hear the E1 takes only, with no renders, and choose a family from the 15, with confidence. This replicates VocalSketch's identification task in our label space. It gives:

- the human top-1 per family;
- κ between system and humans;
- the takes on which humans themselves disagree. Those should get a top-3 rather than an auto-commit.

### A4.6 E4: in-app ecological metrics (opt-in, local logging) [P]

- Acceptance rate of top-1;
- share of selections from top-3 versus browsing;
- time to accept;
- number of swaps per take;
- an A/B comparison of the context prior and per-user adaptation, with consent, among beta users.

### A4.7 Datasets that could serve (licences as stated by source)

| Dataset | Use here | Licence (source) | Date | Size | Notes |
|---|---|---|---|---|---|
| VocalSketch v1.0.4 (Zenodo 13862) | E0, human ceiling | CC BY 4.0 (Zenodo) **[V]** | 2015-01-09 | 2.0 GB (.rar) | 40 acoustic-instrument + 40 commercial-synth + 40 single-synth + 120 everyday concepts **[V]** |
| VocalSketch v1.1.2 (Zenodo 1251982; GitHub interactiveaudiolab/VocalSketchDataSet) | same, adds set 2 | Zenodo "other-open"; GitHub has no licence file **[V]** | 2018-05-23 | 4.6 GB | Referent recordings redistributed for all but the "everyday" subset (README) **[V]** |
| VocalImitationSet v1.1.3 (Zenodo 1340763) | E0 | CC BY 4.0 (Zenodo) **[V]**; references are Freesound files credited per file (licence type not listed in the CSV) **[V]** | 2018-08-06 | 7.6 GB | 5,601 included imitations, 302 classes; expert ratings **[V]** |
| Fine-grained VocalImitationSet (Zenodo 3538534) | E0 generalisation | CC BY 4.0 **[V]** | 2019-11-12 | 419 MB | 763 imitations, 108 classes **[V]** |
| VimSketch (Zenodo 2596911) | training/eval for QVIM-style encoders | CC BY 4.0 **[V]** | 2019-03-18 | 4.5 GB | Union of the two above **[V]** |
| AVP: Amateur Vocal Percussion (Zenodo 5036529) | drums branch; per-user calibration studies | CC BY 4.0 **[V]** | 2021-06-28 | 231 MB | User-based classification: syllable-level supervision gave the best embeddings (Delgado et al. 2022, arXiv 2204.04646) **[V abstract]** |
| MTG-QBH (Zenodo 1290712) | melody robustness, laptop-mic singing | CC BY 4.0 (Zenodo record) **[V]** | 2012-11-13 | 223 MB | 118 a cappella sung queries on a basic laptop mic, no post-processing **[V]** |
| MLEnd Hums & Whistles (Kaggle jesusrequena/mlend-hums-and-whistles) | hum-vs-whistle detection; amateur melodies | Kaggle licence field "Unknown" **[V]**, so evaluation only after clarification | updated 2022-04-22 (v8) | ≈ 12–16.5 GB | 8 songs, 235 interpreters, hum + whistle (mlenddatasets.github.io) **[V]** |
| HumTrans (HF dadinghh2/HumTrans) | humming-transcription robustness | **CC BY-NC 4.0** (HF card) **[V]**, research/eval only | 2023-09-26 | 14.7 GB | 56.22 h, 10 music students, web recorder **[V]** |
| vocadito (Zenodo 5578807) | f0/note robustness on varied devices | CC BY 4.0 **[V]** | 2021-10-11 | 58.5 MB | 40 solo-singing excerpts, 7 languages, various devices **[V]** |
| Lakh MIDI v0.1 | role/program priors, per-program pitch ranges | "distributed with a CC-BY 4.0 license" (project page) **[V]**. Files are crowd transcriptions with inconsistent attribution, so use derived statistics only | – | 176,581 files; LMD-matched 45,129 **[V]** | e.g. P(program ∣ register percentile, note density, track role) |
| Slakh2100 (Zenodo 4599666) / BabySlakh (4603870) | context-role models, rendered multitrack | CC BY 4.0 **[V]** | 2019-10-20 | 104 GB flac (redux) / 0.88 GB | Instrument-class stems from Lakh MIDI |

Reference instrument recordings for prompts: render from Strudel itself (exact ground truth). NSynth, TinySOL and similar are covered in Part B §6.

### A4.8 Minimum viable evaluation order [P]

1. **E0 on VocalSketch and VocalImitationSet.** This is a day of work and requires no new data. Report family top-1 and top-3 against the human ceiling.
2. **A pilot of E1 with 5 people.** Fix the prompts and UI.
3. **Full E1 plus E3.**
4. **E2 on 200 held-out takes** for the best two system variants.
5. **E4 in beta.**
