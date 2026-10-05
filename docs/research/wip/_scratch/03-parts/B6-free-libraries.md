# B6. Free multisampled instrument libraries we could bundle or host: licence audit

Scope: Part B item 6 only. The question is which free sample libraries an AGPL-3.0 desktop app (Auralize) may **host or bundle as converted presets** (a strudel.json map plus transcoded audio), and on what terms. Strudel's own built-in sources and user-pack formats are covered by other forks. Where a library here is upstream of something Strudel ships, I note it.

Checked 2026-10-05. Web search ran out partway through, so the later checks used direct fetches of official pages, LICENSE/README files, the GitHub core API, the archive.org metadata API, the Zenodo API and the Musical Artifacts JSON API.

**Evidence legend**
- **[V]** verified at the primary source (the URL is cited).
- **[S]** secondary source only, such as an aggregator, a port's README or a repackager's claim.
- **[R]** recalled, not checked this session.
- **[U]** could not verify.

**Key distinction:** "royalty-free" (you may use the sounds in your music) is not "redistributable" (you may re-host or re-package the samples). Hosting a converted preset counts as distributing the samples. Most "free" libraries allow the first and forbid the second.

---

## 0. Decision-relevant findings

1. **Clean core: CC0, re-hostable, commercial OK, no attribution needed.**
   - VSCO-2 CE and VCSL, including VCSL Keys, Virtuosity Drums and Osiris Piano, all from Versilian [V].
   - Every free Karoryfer library except Marie Ork [V].
   - Most FreePats instruments [V].
   - Upright Piano KW [V].
   - Sonic Pi's bundled samples [V].
   - Together these cover most GM families, but there are gaps (listed in §3).
2. **Attribution tier: CC BY, re-hostable with credits.**
   - Pianos: Salamander Grand Piano V3 (CC BY 3.0) [V], YDP Grand (CC BY 3.0) [V], Greg Sullivan E-Pianos (CC BY 3.0) [S], Headroom Piano (CC BY 4.0) [S].
   - Drum kits: DrumGizmo's kits (CC BY 4.0) [V], plus the stereo MuldjordKit on FreePats [V].
   - Woodwinds and harp: MTG Solo Sax and Ixox Flute (CC BY 4.0) [S]; EtherealWinds Harp II CE (CC BY 4.0) [V].
   - Datasets: TinySOL (CC BY 4.0) [V], Good-sounds (CC BY 4.0) [V], NSynth (CC BY 4.0, but 16 kHz only) [V].
3. **Complete-GM fallback: permissive SoundFonts.** These cover all 128 GM programs plus drum kits, but conversion to plain sample maps loses their synthesis programming.
   - FluidR3_GM: MIT [V].
   - FluidR3Mono and MuseScore_General, which is what MuseScore 4 ships as "MS Basic": MIT, keeping the acknowledgements [V].
   - GeneralUser GS v2.0.3: custom permissive licence that explicitly allows software inclusion and modification. Its author openly says he is not 100 % sure of every sample's origin [V].
4. **Copyleft kits: OK to host if the converted pack keeps the licence.**
   - Salamander Drumkit and AVL Drumkits: CC BY-SA 3.0. Both authors say share-alike applies only to modified samples or library formats, which a converted pack is [V].
   - FreePats GM sets: GPLv3+ with a sound exception [V].
5. **Not redistributable, or non-commercial only.** These must not be hosted; leave them for users to load from their own copies.
   - **Sonatina Symphonic Orchestra.** CC Sampling Plus 1.0, retired by CC on 2011-09-12. It allows sharing verbatim copies only non-commercially and allows only "highly transformative" derivatives. Its sources also include Philharmonia samples [V].
   - **Virtual Playing Orchestra** inherits SSO's and Philharmonia's terms [V].
   - **Philharmonia**: "must not be sold or made available 'as is' (i.e. as samples or as a sampler instrument)" [V].
   - **Pianobook**: the EULA forbids redistribution, including "reformatted for use in another sampler" [V].
   - **Arachno**: "private, non-commercial purposes only"; samples taken from Roland, Korg and Yamaha gear [V].
   - **Timbres of Heaven**: "may not be distributed on any site without the express written permission" [V].
   - **FatBoy** describes itself as a "free, non commercial SoundFont" [V, archived page].
   - **jRhodes3**: CC BY-NC(-SA) 4.0 for distributing the samples. There is a special BY-SA grant for Strudel only [V].
   - **Maestro Concert Grand**: "All rights reserved… may not modify and spread" [V].
   - **OrchideaSOL**: audio is under the Ircam Forum licence [V].
   - **Tone.js "casio" set**: BY-NC-SA [V].
   - **99Sounds-style packs**: "You do not have the right to… redistribute (even for free)" [V].
6. **Aggregator and repackager labels are unreliable.**
   - danigb/samples labels the jRhodes samples **CC0**. Neither jRhodes3 licence version ever said that: both say CC BY-NC(-SA) [V].
   - midi-js-soundfonts labels FatBoy "CC BY-SA 3.0", but FatBoy's own page says "non commercial" [V]. It labels Musyng Kite "CC BY-SA 3.0", while Musical Artifacts lists it as WTFPL by an "Unknown" author [V].
   - The Discord SFZ GM bank tags the Greg Sullivan piano "CC0", against CC BY 3.0 elsewhere [V].
   - **Rule:** only record a licence when you have traced it to the original author's statement.
7. **Provenance rule worth adopting.** FreePats' policy on "samples of samples" excludes sounds recorded from sample-based instruments (ROM workstations, sample CDs) unless the original copyright holder has explicitly allowed it [V]. This rule disqualifies most of the large "free GM" SoundFonts: Arachno, FatBoy, Musyng Kite, Tyros/SC-55 rips [R] and SGM [R].

---

## 1. Summary licence table

How to read the columns:
- **Host converted?** Whether we may re-host a strudel.json pack with transcoded audio.
- **Comm.** Whether commercial use is allowed.
- **Attr.** Whether attribution is legally required.

| Library | Licence as stated | Host converted? | Comm. | Attr. | Latest version / date | Size | Formats | GM coverage | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| VSCO-2 CE (Versilian) | CC0 1.0 (LICENSE) [V] | Yes | Yes | No (credit requested) | 1.1.0 (GH release 2019-01-17; samples 2016) | WAV in master ≈3.24 GB / 3,187 files; site "3 GB" | WAV, SFZ (+3rd-party DS, Kontakt…) | Strings, brass, woodwinds, organ, upright pianos, mallets, timpani, harp | **Core** |
| VCSL (Versilian) | CC0 1.0 (LICENSE added 2026-01-14) [V] | Yes | Yes | No | v1.2.2-RC (2019-01-03); repo active | WAV in master ≈6.16 GB / 4,282 files; site "5 GB" | WAV, SFZ | Pianos, harpsichords, organs, mallets, harps, zithers, recorders, sax, harmonica, world, lots of percussion | **Core** |
| VCSL Keys | CC0 [V] | Yes | Yes | No | n/d | 680 MB FLAC | SFZ+FLAC | 3 grands, 2 uprights, 5 harpsichords | Core |
| Virtuosity Drums (Versilian + Karoryfer) | CC0 [V] | Yes | Yes | No | repo push 2026-04-21 | 1.1 GB | SFZ | Jazz kit, 6 mics | Core drums |
| Osiris Piano (Versilian + Karoryfer) | CC0 [V] | Yes | Yes | No | beta 0.925 (2026-07-04) | repo ≈437 MB | SFZ | Piano | Candidate (beta) |
| EtherealWinds Harp II CE | CC BY 4.0 [V] | Yes | Yes | Yes | n/d | 400 MB | SFZ | Lever harp | Attribution tier |
| Karoryfer free libraries | CC0 ("all our free sample libraries", except Marie Ork) [V] | Yes | Yes | No | per lib; most repos 2022–2025 | 13 MB–962 MB each | SFZ (+Sforzando GUI) | Basses, guitars, sax, tuba, cello, double bass, drums, piano, organ-synth | **Core** |
| FreePats (most instruments) | CC0 per instrument; a few CC BY 3.0/4.0; one GPL+exception [V] | Yes (follow per-item licence) | Yes | per item | per item, 2016–2026 | 1–600 MiB each | SFZ+FLAC/WAV, SF2, some Hydrogen | Pianos, guitars, basses, organs, accordion, reeds, synths, ethnic, percussion | **Core** |
| FreePats GM set / GM percussion set | GPLv3+ with sound exception [V] | Yes (GPL terms) | Yes | GPL notices | 2022-10-26 / 2020-08-22 | SF2 227 MiB; SFZ+FLAC 127 MiB / perc 15–20 MiB | SF2, SFZ, H2 | Incomplete: 45 melodic + 43 perc entries; perc set 124/128 | Copyleft tier |
| Upright Piano KW (FreePats) | CC0 [V] | Yes | Yes | No | 2022-02-21 | SFZ+FLAC 32 MiB; SF2 27 MiB | SFZ, SF2 | Upright piano, 2 vel. layers | Core |
| Salamander Grand Piano V3 | CC BY 3.0 [V] | Yes | Yes | **Yes** (Alexander Holm) | V3 (2011); FreePats repack 2020-06-02 | 48k24 tar.bz2 1.45 GB; 44.1k16 489 MB; Ogg 78 MB; SF2 296 MiB | SFZ+WAV/FLAC, SF2, Ogg | Grand piano, 16 vel. layers | Attribution tier (best free grand) |
| Salamander Drumkit | CC BY-SA 3.0; SA "only applies if you modify the samples… or create new sample libraries" [V] | Yes, pack must be CC BY-SA | Yes | Yes | v1 (archive 2012-02-25) | 388 MB tar.bz2 | SFZ | Acoustic kit | Copyleft tier |
| YDP Grand (FreePats; Zenph/OLPC samples) | CC BY 3.0 [V] | Yes | Yes | Yes | 2016-08-04 | SF2 36 MiB | SF2 | Grand piano | Attribution tier |
| University of Iowa MIS | "may be downloaded and used for any projects, without restrictions" [V] | Yes (informal, permissive) | Yes | No | ongoing since 1997 (post-2011 sessions) | n/d | AIFF/WAV, scales or single notes | Orchestral winds, brass, strings, percussion, piano at pp/mf/ff | Usable source; needs editing |
| Philharmonia samples | "must not be sold or made available 'as is' (i.e. as samples or as a sampler instrument)" [V] | **No** | Use in music only | No | zip 2020-02-12 | all-samples.zip 261 MB | (zips) | Full orchestra + guitar/mandolin/banjo + percussion | **Avoid** |
| Sonatina Symphonic Orchestra (peastman fork) | CC Sampling Plus 1.0 (retired 2011) [V] | **No** for commercial-capable hosting (verbatim sharing non-commercial only) | Music: yes. Redistribution: non-commercial | Yes | v4.0 (2024-12-24); last commit 2026-08-22 | repo ≈1.3 GB | SFZ + WAV (16/44.1 stereo) | Full orchestra, piano, harp, choir, organ | **Avoid** (user-supplied) |
| Virtual Playing Orchestra | Mixed chain: Sampling+ (SSO), CC BY-SA 3.0/4.0, CC0, Iowa, plus Philharmonia samples [V] | **No** (author: keep "for personal use only or… given away for free") | Music: yes | Yes | wave files 3.2 / scripts 3.3 | 603 MB | SFZ | Full orchestra | **Avoid** (user-supplied) |
| FluidR3_GM | MIT (Frank Wen) [V] | Yes | Yes | Keep MIT notice | R3 (2000–02, 2008) | ≈145–148 MB SF2 | SF2 | Full GM + GS drum kits | GM fallback |
| FluidR3Mono_GM | MIT [V] | Yes | Yes | Keep notices | (MuseScore repo) | 23.7 MB SF3 | SF3 | Full GM | GM fallback (small) |
| MuseScore_General = MS Basic (MuseScore 4) | MIT; "acknowledgements… must be included in any derivative work" [V] | Yes | Yes | Keep notices | 0.2 (2020-05-13) | SF2 206 MB / SF3 38 MB; MS Basic.sf3 51.3 MB | SF2/SF3 | Full GM + GS extras + expressive presets | GM fallback (recommended) |
| GeneralUser GS | Custom "License v2.0": free use; "feel free to use it in your software projects, and to modify" [V] | Yes | Yes | No explicit requirement | v2.0.3 (repo 2026-02-23) | 32.3 MB SF2 (30.7 MB RAM) | SF2 | 261 presets + 13 kits | GM fallback (provenance caveat) |
| Arachno SoundFont | "private, non-commercial purposes only" [V] | **No** | **No** | n/a | 1.0 | 136 MB SF2 | SF2/sfArk | GM | **Avoid** |
| Timbres of Heaven | "may not be distributed on any site without the express written permission" [V] | **No** | n/a | n/a | 4.00(G) | n/d | SF2 (.7z) | GM/XG | **Avoid** |
| FatBoy | Self-description: "free, non commercial SoundFont"; samples by others [V archived]; midi-js claims CC BY-SA 3.0 [S] | **No** | **No** | n/a | 0.790 (2020 snapshot) | ≈300 MB | SF2 | GM/GS | **Avoid** |
| Musyng Kite | Conflicting: CC BY-SA 3.0 (midi-js) vs WTFPL (Musical Artifacts); author "Unknown" [S] | No (provenance unknown) | ? | ? | 2013 | 1.75 GB | sfpack/SF2 | GM | **Avoid** |
| Pianobook | EULA forbids distribution "as they exist in the library, reformatted for use in another sampler…" [V] | **No** | Music: yes | n/a | n/a | n/a | DS / Kontakt / SFZ | Varies | **Avoid** (user-supplied) |
| Freesound | Per sound: CC0 / CC BY (4.0) / CC BY-NC / Sampling+ (legacy) [V] | CC0/CC BY: yes. NC/Sampling+: no | per sound | CC BY: yes | live | n/a | WAV/FLAC/etc. | Gap filler (SFX, odd instruments) | Curate CC0 / CC BY only |
| DrumGizmo kits (CrocellKit, DRSKit, MuldjordKit, ShittyKit) | CC BY 4.0 [V] | Yes | Yes | Yes | CrocellKit 1.1, DRSKit 2.1, MuldjordKit 3.0 | CrocellKit 5.5 GB; sfz ports ≈329–719 MB | DrumGizmo XML (multichannel), SFZ ports, FreePats stereo SFZ/SF2/H2 | Acoustic kits | Attribution tier |
| AVL Drumkits | CC BY-SA 3.0; attribution "only required if you modify or fork the samples and library formats" [V] | Yes, pack must be CC BY-SA | Yes | Yes (for a converted pack) | 2023 editions (Hydrogen feed) | n/d | H2, SFZ, SF2, LV2 | Acoustic kits | Copyleft tier |
| Naked Drums (Wilkinson Audio, SFZ port) | CC BY 4.0 (stated by port) [S] | Yes (verify upstream) | Yes | Yes | port 2021 | repo ≈1.2 GB | SFZ (ARIA) | Kit, 10 RR, up to 5 vel. layers | Attribution tier (check) |
| Sam's Sonor | CC BY-SA 4.0 [S] | Yes, pack must be BY-SA | Yes | Yes | 2021 port | ≈35 MB | SFZ | Kit | Copyleft tier |
| SM Drums | "Public Domain" per sfzinstruments [S]; no statement found on author's site [U] | Unclear | ? | ? | v1.1 (Kontakt zip name) | 2.2+ GB | WAV/Kontakt/SFZ port | Kit | Hold until verified |
| Hydrogen drumkit feed (52 kits) | Per kit: 19 blank; 7 "Do not redistribute or publish the included samples"; 1 "All Rights Reserved"; the rest CC0/CC BY/CC BY-SA/GPL/WTFPL [V] | Per kit | per kit | per kit | live | small | .h2drumkit | Kits | Per-kit only |
| Sonic Pi bundled samples | CC0 (from Freesound; Arovane/TBD donations also CC0) [V] | Yes | Yes | No | live | ≈206 files | FLAC | Drums, misc, ambient, loops | Core (small) |
| nbrosowsky/tonejs-instruments | Code MIT; "SAMPLES RELEASED UNDER CC-BY 3.0" by repackager; sources VSCO2/Karoryfer/Iowa/Freesound (CC BY 4.0 + CC0) [V] | Yes (credit chain) | Yes | Yes | push 2023-06-01 | repo ≈1.7 GB | MP3/OGG/WAV | 19 instruments, few notes each | Low-quality fallback |
| Tone.js audio repo | No repo licence; per folder: salamander (Salamander, CC BY 3.0), berklee (OLPC, CC BY 3.0), casio (**CC BY-NC-SA 4.0**), drum-samples (cwilso port, licence not stated) [V] | Partly | partly | Yes | 2020-05-27 | small | MP3/OGG | Piano subset, misc | Use salamander/berklee only |
| gleitz/midi-js-soundfonts | Repo MIT; claims FluidR3_GM CC BY 3.0, MusyngKite CC BY-SA 3.0, FatBoy CC BY-SA 3.0 [S] | FluidR3 only (MIT upstream) | — | — | push 2022-03-09 | repo ≈5 GB | MIDI.js JS/MP3/OGG | GM | Use FluidR3 only |
| danigb/samples, smplr, smpldsnds | No repo licence. Per-folder claims, some wrong (jRhodes "CC0") [V]. DrumAbuse: "redistribution for archival and educational purposes" [V] | Only items whose upstream is verified | — | — | 2024–2026 | — | OGG/MP3 | Splendid piano, e-pianos, VCSL, drums | Verify per item |
| Splendid Grand Piano (AKAI) | "Public Domain samples by AKAI… released… in early 2000" [S]. MuseScore_General: "Public Domain (confirmed via AKAI rep.)" [S] | Probably yes | Yes | No | port 2024 | 77 MB (256 MB set) | SFZ+FLAC | Steinway, 4 vel. layers | Candidate (second-hand PD) |
| Greg Sullivan E-Pianos (CP80, Pianet T, Wurlitzer) | CC BY 3.0 "with the author permission" (port README) [S]; author site states no licence [V] | Yes (attribution) | Yes | Yes | 1999–2004 originals | 21.5 MB | SFZ+FLAC | EP, electric grand | Attribution tier |
| jRhodes3c / jRhodes3d | Distribution: CC BY-NC-SA 4.0 (3c) / CC BY-NC 4.0 (3d); music use free; **3c adds BY-SA grant "for Strudel software"** [V] | **No** (not Strudel) | Not for distribution | n/a | 3c licence 2025-11-25; 3d push 2026-07-13 | 18 MB / 92 MB | SFZ+FLAC | Rhodes | **Avoid** unless we get a grant |
| Headroom Piano | CC BY 4.0 (port; author permission "as long keeping the original instrument name") [S] | Yes | Yes | Yes | 2022 port | 156 MB FLAC | SFZ | Yamaha C3 grand, 5 vel. layers, 2 mics | Attribution tier |
| Maestro Concert Grand | "All rights reserved… You may not modify and spread this soundfont without the author's written permission" [V] | **No** | — | — | 2003 | 268 MB | SFZ port | Grand | **Avoid** |
| Discord SFZ GM Bank | Per-instrument CC0/CC BY only (policy) [V]. **118/128 melodic entries are sine placeholders** [V] | Yes (real entries) | Yes | per item | last commit 2024-03-04 | 262 MB | SFZ | 10 real melodic programs + 10 kits | Mine for CC0 items |
| TimGM6mb | GPL-2 (no sound exception) [V] | Technically yes, under GPL-2 | Yes | GPL | 2004/2010 | ≈6 MB [R] | SF2 | GM | Avoid (no exception; GPL-2-only) |
| Sonivox EAS (pedrolcl fork) | Apache-2.0 [V] | Yes | Yes | NOTICE | push 2026-10-01 | small | C library + built-in wavetable [R] | GM (low quality) [R] | Niche |
| NSynth | CC BY 4.0 [V] | Yes | Yes | Yes | TFDS 2.3.3 | full 73 GiB | 4 s mono 16 kHz WAV/TFRecord | 1,006 instruments, 11 families | Eval/training, not presets |
| TinySOL | CC BY 4.0 [V] | Yes | Yes | Yes | v6.0 (2020-01-31) | 1.03 GB | WAV 44.1/16 mono | 14 orchestral instruments, ordinario | Attribution tier (sparse) |
| OrchideaSOL | Audio: Ircam Forum License; metadata CC BY 4.0 [V] | **No** | ? | — | v2.0 (2020-04-05) | (via Ircam Forum) | WAV | 14 instruments + extended techniques | **Avoid** |
| Good-sounds | CC BY 4.0 [V] | Yes | Yes | Yes | v1.1 (2017-06-29) | 13.9 GB zip | FLAC 48k/32 mono | 12 instruments | Attribution tier (needs mapping) |
| Medley-solos-DB | CC BY 4.0 on Zenodo; clips cut from MedleyDB and solosDB [V] | Not a preset source | — | — | v1.2 (2019) | 7.9 GB | 3 s clips | 8 classes | Eval only (upstream terms differ) |
| OLPC sound samples v2 (Berklee, Zenph…) | CC BY 3.0 (archive.org metadata) [S] | Yes | Yes | Yes | 2008 | 4.58 GB 7z | WAV 44.1k | Piano multisamples, ethnic, voice, FX | Gap filler |
| 99Sounds | "You do not have the right to sell or redistribute (even for free)" [V] | **No** | Music: yes | — | — | — | WAV | — | **Avoid** |

---

## 2. Per-library details

### 2.1 VSCO-2 Community Edition (Versilian Studios)
- **Licence [V]**
  - The site says: "Licensed under CC0 (Creative Commons Zero) you can do whatever you want with these samples." [1]
  - The repo's LICENSE is CC0 1.0; GitHub detects it as `CC0-1.0` [2].
  - The 2016 Readme.txt "Terms" section adds courtesy requests [3]. These do not bind under CC0, but we should honour them:
    - "You are permitted to use these samples for ANY purpose. We ask that you do not sell the samples directly, and encourage you to keep any work done on improving the sample set open and public."
    - "Please provide credit to Versilian Studios/Sam Gossner, and/or Ivy Audio/Simon Dalzell where applicable, and link to the VSCO: CE homepage."
- **Versions [V]**
  - GitHub release 1.1.0 is dated 2019-01-17. The last sample update ("Sample Update v1.1.0") is 2016-10-23, and the last push 2021-04-06 [2].
  - The site calls the product "Chamber orchestra 2.1.1 Community Edition" [1].
- **Size and content [V]**
  - Computed from the git tree: master holds about 3.24 GB of audio in 3,187 files. The Readme says the 1.1.0 total is 3,138 samples [2][3].
  - Contents:
    - Brass: F horn, tenor trombone, an old trombone, trumpet, tuba.
    - Strings: violin, viola and cello sections; solo violin; solo contrabass; harp.
    - Woodwinds: flute, oboe, clarinet, bassoon, piccolo.
    - Keys: organ, two uprights.
    - Percussion: glockenspiel, marimba, xylophone, timpani, VSCO 1 percussion.
- **Formats [V]:** WAV on master, SFZ on the `SFZ` branch and in the release. Third-party ports exist for Decent Sampler, Kontakt, Sampletank and Omnisphere [1].
- **Quality [V/S]:** 44.1 kHz, 16- or 24-bit WAV [1]. Velocity layers and round robins vary by instrument.
- **For Auralize:** core source for GM strings, brass and woodwinds.

### 2.2 VCSL (Versilian Community Sample Library) and other Versilian free releases
- **VCSL licence [V]**
  - README: "This collection is under a Creative Commons 0 license. Essentially it's Public Domain- you can do whatever you want with these sounds (even make commercial software), no royalties, no credit, no special terms." [5]
  - A formal CC0 LICENSE file was added on 2026-01-14, "as per request by user in issue #33" [5].
  - The site adds that this "includes integrating it in projects such as generative music, DAWs, granular synthesizers, and samplers" [4].
- **Versions and size [V]**
  - Release v1.2.2-RC is dated 2019-01-03 (SFZ auto-generated with Peter Eastman's CC0 tool) [5].
  - Master holds about 6.16 GB in 4,282 files (computed). The site says "5 GB" [4].
- **Design [V]:** "most articulations only have a single round robin and two to three velocity layers… each instrument weighs about 20-75 MB"; samples are 44.1/48 kHz, 16/24-bit, mostly sampled in whole tones [5].
- **Coverage [V, from the git tree]**
  - Pianos: Steinway B grand (1.34 GB), Kawai grand, Knight and Yamaha uprights.
  - Five harpsichords, a pipe organ and a Renaissance organ.
  - Concert and folk harps, dan tranh, psaltery, strumstick.
  - Recorders, ocarinas, three Hohner harmonicas, tenor sax and saxello, didgeridoo.
  - Yamaha TX81Z FM patches: Clavisynth, FM Piano, Piano 1.
  - Mallets: glockenspiel, vibraphone, marimba, xylophone, tubular bells, hand chimes.
  - Kalimbas and mbiras, timpani, and a large drum and percussion set.
  - Missing: no bowed strings, brass, guitars or basses (VSCO-2 CE and Karoryfer fill these).
- **Strudel link [R]:** Strudel's default `vcsl` sounds come from this repository. I recall this; fork B5 verifies it.
- **Other Versilian free releases [V]**
  - **VCSL Keys:** CC0, "as a derivative of VCSL". 680 MB of FLAC: 3 grands, 2 uprights, 5 harpsichords [6].
  - **EtherealWinds Harp II CE:** "a Creative Commons Attribution 4.0 International license". 400 MB [7].
  - **Virtuosity Drums:** "open source (Creative Commons 0)", made with Karoryfer. 1.1 GB, 1,000 samples / 4,900 files, six mics, 4 round robins on cymbals [8].
  - **Osiris Piano:** CC0 in its sfzinstruments repo; beta 0.925, 2026-07-04 [69].
- **FAQ caveat [V]:** "you cannot distribute the actual commercial instruments or raw samples" [9]. This covers Versilian's **commercial** products, not the CC0 releases, which carry CC0 LICENSE files.

### 2.3 Sonatina Symphonic Orchestra (SSO)
- **Status [V]:** maintained by Peter Eastman with Mattias Westlund's permission. Latest release v4.0 (2024-12-24); last commit 2026-08-22. Stereo 16-bit/44.1 kHz, "most instruments… sampled in minor 3rds… most short articulations use at least 2x round robin" [10].
- **Licence [V]:** LICENSE: "may be used and distributed under the terms of the Creative Commons Sampling Plus 1.0 license" [10].
- **What Sampling Plus 1.0 allows and forbids [V, legal code [11]]**
  - *Re-creativity permitted:* you may make Derivative Works that are "good-faith partial or recombined usage employing 'sampling,' 'collage,' 'mash-up'… that is highly transformative of the original". If you use the whole Work, it must be "an insubstantial portion" or transformed "into something substantially different". Such derivatives may be distributed, including commercially.
  - *Noncommercial sharing of verbatim copies permitted:* you may reproduce and distribute the Work itself, including inside Collective Works, but not "in any manner that is primarily intended for or directed toward commercial advantage or private monetary compensation".
  - *Prohibition on advertising:* "All advertising and promotional uses are excluded… except for advertisement and promotion of the Derivative Work(s) that You are creating".
  - Attribution and keeping the licence notice are required.
  - **Retired:** the CC page states "2011-09-12: Creative Commons has retired this legal tool and does not recommend that it be applied to works" [11]. FreePats calls it "not a free license under the open source definition… rejected by the Debian Free Software Guidelines" [18].
- **What this means for Auralize [interpretation]**
  - Making music with SSO is fine.
  - A converted preset (same samples, remapped or transcoded) is not "highly transformative", so it counts as a verbatim copy. Verbatim copies may only be shared non-commercially.
  - The brief requires that anything we ship allows commercial use, so SSO must not be bundled or hosted.
- **Provenance problems [V]:** Westlund's README lists the sources as Iowa MIS, MSLP, **Philharmonia samples** (which forbid making them available "as is"; §2.8), "The Complete K2000", Freesound packs and old SoundFonts. He also writes: "In the case of a few very old soundfonts I have no idea who the original authors were or what licensing might apply." [10]
- **Verdict:** avoid; users may load their own copies.

### 2.4 Virtual Playing Orchestra (VPO) and No Budget Orchestra
- **Sources and licences [V]**
  - VPO combines SSO (Sampling+), extra Westlund samples (CC BY-SA 3.0), No Budget Orchestra (CC BY-SA 4.0 per VPO), VSCO2 CE (CC0), the University of Iowa, and "Philharmonia Orchestra" samples [12].
  - Redistribution policy: "you can safely copy, redistribute, modify whatever you want provided appropriate credit is given… and that any derived samples or library is kept for personal use only or is given away for free… I do not feel it is right to repackage and sell this library in part or in whole for profit." [12]
- **Version [V]:** wave files v3.2 (603 MB), SFZ scripts v3.3 [12].
- **Verdict:** avoid hosting. Its terms only allow free, non-commercial redistribution, and it still carries the Sampling+ and Philharmonia restrictions.
- **No Budget Orchestra [U]:** the original bandshed.net directory now only lists `timbales.zip` [41]. Its licence was checked only via VPO's statement.

### 2.5 Salamander Grand Piano and Salamander Drumkit (Alexander Holm)
- **Grand Piano V3 [V]**
  - archive.org lists the licence as `http://creativecommons.org/licenses/by/3.0/`; the README text says "Licence: CC-by" [13].
  - Recording: Yamaha C5, 48 kHz/24-bit, "16 Velocity layers Sampled in minor thirds", with release and resonance samples.
  - Downloads: 48k24 tar.bz2 1,448 MB; 44.1k16 489 MB; Ogg Vorbis 78 MB. Dated 2011-08-12 in the metadata [13].
  - FreePats repack "V3+2020-06-02" [16]: SFZ+FLAC 707 MiB, SFZ+WAV 1.18 GiB, 44.1 kHz variant 394 MiB, SF2 296 MiB.
  - Attribution is required ("Alexander Holm"), and under CC BY 3.0 a transcoded or remapped pack should say it was modified.
  - **Strudel link [R]:** Strudel's default piano is, as I recall, a Salamander subset; B5 verifies. The Tone.js `audio/salamander` folder is a 30-note MP3/OGG subset of V3 (≈9 MB) whose README is the Salamander README [46].
  - **Accurate-Salamander Project:** listed as CC BY, 1.6 GB [33] [S].
- **Drumkit [V]**
  - archive.org lists `by-sa/3.0`, 388 MB tar.bz2, published 2012-02-25 [14].
  - The original README (mirrored by endolith) says: "Licence: CC BY-SA… The 'share-alike' condition in the license only applies if you modify the samples themselves or create new sample libraries with them. Produced Music and other non-sample-library works can be licensed at will" [15].
  - A converted Strudel pack is "a new sample library", so it must be released under CC BY-SA 3.0 with credit.

### 2.6 FreePats (freepats.zenvoid.org)
- **Policy [V]**
  - Accepted licences: CC0 (preferred), CC BY 4.0/3.0, and the deprecated "GPL + exception" [17].
  - The GPL exception text: "As a special exception, if you create a composition which uses these sounds, and mix these sounds or unaltered portions of these sounds into the composition, these sounds do not by themselves cause the entire composition as a whole to be covered by the GNU General Public License…" [17]
  - FreePats rejects ShareAlike, NoDerivatives, Sampling+, unlicensed files and "samples of samples" [18].
- **Per-instrument licences [V, category pages [20]]**

| Instrument | Version | Licence |
|---|---|---|
| Upright Piano KW | 2022-02-21 | CC0 |
| YDP Grand Piano | 2016-08-04 | CC BY 3.0 |
| Salamander Grand Piano | V3+2020-06-02 | CC BY 3.0 |
| Old Piano FB (honky-tonk) | 2020-04-01 | CC0 |
| FM Synthesized Piano #1 / #2 | 2019 / 2016 | CC0 |
| Glass, Hang, Tubular Bells (VCSL-based), Xylophone (VCSL-based) | various | CC0 |
| Button Accordion HN | 2024 | CC0 |
| Drawbar / percussive / rock organ emulations; church organ emulation | 2019 | CC0 |
| Spanish classical guitar | 2019-06-18 | CC0 |
| **FSS Steel-String Acoustic Guitar** | 2020-05-21 | **GPLv3+ with exception** |
| Ukulele | 2026-08-11 | CC0 |
| Bass Guitar YR (pick and finger) | 2019 | CC0 |
| FSBS Electric Guitar Clean #1, Clean #2 (Jazz), Direct, Distorted #1/#2 | 2022 / 2026 | CC0 |
| Concert Harp (VCSL) | 2020 | CC0 |
| Clarinet, Tenor Saxophone (VCSL) | 2019–2020 | CC0 |
| Ocarina, Wooden Recorder | 2020–2024 | CC0 |
| Synth bass (Lately Bass, #1, #2), synth brass, synth FX (Goblins, Soundtrack, Sci-Fi, Crystal) | various | CC0 |
| Synth leads (Bass & Lead, Fifths, Square, Calliope), synth pads (Choir, Sweep, New Age, Bowed), synth strings #1/#2 | various | CC0 |
| Bagpipe, Jaw Harp, Kalimba | various | CC0 |
| **MuldjordKit (stereo)** | 2020-10-18 | **CC BY 4.0** |
| Synthesizer percussion; timpani (VCSL); world percussion | various | CC0 |

- **GM sets [V]**
  - **FreePats General MIDI set** (2022-10-26): "GNU General Public License version 3 or later, with a special exception". It is **incomplete**, with "45 entries for the melodic sound set and 43 entries for the percussion kit". Sizes: SF2 227 MiB, SFZ+FLAC 127 MiB, SFZ+WAV 176 MiB [19].
  - **GM percussion set** (2020-08-22): same licence; 124 of 128 percussion entries (cuica and timbales missing) [19].
- **Quality notes [V]:** pages give "Best quality" and "Small size" variants. Some instruments use round-robin or randomised layers; Upright KW has 2 velocity layers.
- **For Auralize:** an excellent CC0 source for guitars, basses, organs, accordion, synths and world instruments. Keep the GPL items (the GM set and FSS guitar) separate and add GPL notices.

### 2.7 University of Iowa Electronic Music Studios MIS
- **Terms [V]:** "Since 1997, these recordings have been freely available on this website and may be downloaded and used for any projects, without restrictions." [21]
  - This is informal but explicitly unrestricted. FreePats warns that informal licences "should be taken with caution" [18]. Still, Iowa material is widely re-hosted: Karoryfer's CC0 Scarypiano, tonejs-instruments, VPO.
- **Specs [V]**
  - Before 2011: 16-bit/44.1 kHz mono, Neumann KM 84, anechoic chamber, notes edited into chromatic-scale files.
  - From 2011: 24-bit/96 kHz stereo (three Earthworks QTC-40 mics in a Decca tree), single-note files.
  - Dynamics: pp, mf and ff across the range [21].
- **For Auralize:** usable, but it needs segmentation, trimming and looping work. Sounds are dry (anechoic).

### 2.8 Philharmonia Orchestra sound samples
- **Terms [V]:** "You are free to use these samples as you wish, including releasing them as part of a commercial work. The only restriction is that they must not be sold or made available 'as is' (i.e. as samples or as a sampler instrument)." [22]
- **Size [V]:** all-samples.zip is 260,849,422 bytes, last modified 2020-02-12 [22]. The format and sample count were not checked [U].
- **Verdict:** **avoid**; this forbids exactly what Auralize would do. It also contaminates SSO and VPO (§2.3–2.4).

### 2.9 FluidR3_GM and FluidR3Mono
- **Licence [V]:** "I hereby release Fluid under the MIT license" (Frank Wen; copyright 2000-2002, 2008) [23][27].
- **Provenance [V]:** "Fluid was constructed in part from samples found in the public domain that I edited/cleaned/remixed/programmed and largely from recordings of my own" [23]. No independent audit exists.
- **Size [V/S]:** Debian `fluid-soundfont-gm` 3.1-6 has an installed size of 145,170 kB [24]; midi-js-soundfonts gives "148 MB uncompressed" [47]. FluidR3Mono_GM.sf3 (Michael Cowgill's mono conversion, MIT) is 23.7 MB in MuseScore's repo [28].
- **Note [V]:** midi-js-soundfonts calls its FluidR3 render "Creative Commons Attribution 3.0" [47]. The upstream licence is MIT, so follow MIT and keep the notice.

### 2.10 GeneralUser GS (S. Christian Collins)
- **Licence text, "GeneralUser GS v2.0.3 / License v2.0" [V] [25]**
  - "You may use GeneralUser GS without restriction for your own music creation, private or commercial… Please feel free to use it in your software projects, and to modify the SoundFont bank or its packaging to suit your needs."
  - On samples: "some were taken from other banks freely (and legally) available on the Internet… I cannot be 100% sure where all of the samples originated, although I do know that none of them came from commercially published SoundFont packages or sample CDs… This uncertainty may concern you if you intend to use GeneralUser GS in a commercial software product."
  - On hosting: "please do not link directly to my download files. Either link to my website, or provide your own local copy instead."
- **Version and size [V]:** v2.0.3; repo commit "Update SoundFont to v2.0.3" on 2026-02-23. The SF2 is 32.3 MB, with "261 instrument presets and 13 drum kits… (30.7 MB of RAM)" [25].
- **Quality note [V]:** "makes heavy use of SoundFont synthesis and modulator features… more dependent on having a standards-compliant synth" [25]. Exporting it to plain sample maps loses that programming.

### 2.11 MuseScore_General and MS Basic (MuseScore 4)
- **Licence [V]:** "MuseScore_General.sf2 is shared under the MIT license as described in COPYING, as was FluidR3Mono and FluidR3 before it… The acknowledgements and copyright notices above must be included in any derivative work." [27]
- **Credits [V]:** FluidR3 by Frank Wen; mono conversion by Michael Cowgill; adaptation by S. Christian Collins; temple blocks by Ethan Winer; drumline cymbals by Michael Schorsch.
- **MS Basic [V]**
  - MuseScore's repo ships `share/sound/MS Basic.sf3` (51,278,610 bytes). Its `MS Basic_License.md` is the MuseScore_General v0.2 licence ("Current version: 0.2 13th May 2020"), and `SF_VERSION` is 0.2.0 [28].
  - So MS Basic is MuseScore_General v0.2 under the MIT licence.
- **Sizes [V]:** osuosl serves MuseScore_General.sf2 at 206 MB and .sf3 at 38 MB, plus `MuseScore_General_Sample_Sources.csv` [27].
- **Provenance [V]:** the CSV credits each new preset. Examples:
  - Grand piano: "Samples: AKAI, edited by S. Christian Collins / Original License: Public Domain (confirmed via AKAI rep.)"
  - Collins' own analogue-synth waveforms.
  - VCSL cymbals (CC0).
  - "All instruments without attribution are still using samples from FluidR3Mono" [27].
- **Verdict:** the best complete-GM fallback with a clean licence.

### 2.12 Arachno SoundFont (Maxime Abbey)
- **Terms [V]:** "You're free to use Arachno SoundFont in any of your projects. But, please be aware that this bank is primarily distributed for private, non-commercial purposes only, as it uses portions from other authors. If you want to use it for commercial purposes, please obtain a written consent from the original authors…" [29]
- **Provenance [V]:** the documentation describes presets "probably sampled from a Roland Sound Canvas module", "grabbed the sample from [the Korg M1]", the Yamaha DX7 "Thrang" preset, and a Fairlight choir [29].
- **Size [V]:** 136 MB SF2 (78.7 MB sfArk), version 1.0.
- **Verdict:** **avoid.** It is non-commercial and built from samples of commercial instruments.

### 2.13 Karoryfer Samples
- **Licence [V]:** "All our free sample libraries are under a Creative Commons Zero license. Older downloads may include a less permissive license, but we changed that and now they are all CC0. Only Marie Ork has a different license…" [30]
  - The sfzinstruments mirrors carry CC0-1.0 LICENSE files [32].
  - Older readmes still say "Royalty-free for all commercial and non-commercial use"; the CC0 relicensing supersedes them.
- **Libraries [V; size = GitHub repo size, approximate, includes history]**
  - Basses: Black And Blue Basses (962 MB), Big Little Bass (251 MB), Meatbass (double bass, 244 MB), Sneakybass (double-bass pizz, 325 MB), Pastabass (300 MB), Fashionbass (302 MB), Growlybass (160 MB), Swagbass (138 MB), Ergo (electric upright bass, 191 MB), D. Smolken double bass (253 MB).
  - Guitars: Emilyguitar (99 MB), Shinyguitar (351 MB), Black And Green Guitars (Gretsch and Hofner, 444 MB).
  - Winds and strings: Bear Sax (1926 Conn baritone, 124 MB), Weresax (188 MB), War Tuba (104 MB), Karoryfer x Bigcat cello (126 MB).
  - Keys and synths: Scarypiano (Iowa-based, 341 MB), Cowsynth (13 MB), Caveman Cosmonaut (Unitra organ synth, 93 MB).
  - Drums: Big Rusty Drums (2.3 GB per shop page; repo 589 MB), Swirly Drums (821 MB), Unruly Drums (644 MB), Frankensnare (329 MB), Gogodze Phu I/II, The Hat With The Phat.
  - Folk: Squidpipes (bagpipe), Horse Pulse (tagelharpa), cithara barbarica (lyre), Aliexpress erhu, Hungarian zither, ganjo.
  - Vocals: 272 Merry Orks (female death-metal vocals).
- **Quality:** typically several velocity layers and round robins, for example Meatbass "five velocity layers and two round robins" [V].

### 2.14 Pianobook
- **EULA §5 [V] [31]**
  - "This license expressly forbids resale or other distribution of the Products or their derivatives, either as they exist in the library, reformatted for use in another sampler, or mixed, combined, filtered, re-synthesised or otherwise edited, for use as sounds, multi-sounds, samples, multi-samples, sound sets, programmes or patches in a sampler…"
  - "You may not sell any Product(s), or give away any Product(s) for use by any other person(s)…"
  - Uploaded material may be remixed and re-uploaded "to pianobook.co.uk only".
- **Verdict:** **avoid.** A user may load their own copy locally, but Auralize must never upload, sync or share it.

### 2.15 SFZ Instruments GitHub org (per-repo licences)
Source: the GitHub org listing via the core API [32]. The repo's licence file is quoted where the API showed NOASSERTION or none.

| Licence | Repos |
|---|---|
| **CC0** | All karoryfer.* repos, dsmolken.double-bass, virtuosity_drums, Osiris_Piano, Karoryfer.TheHatWithThePhat, zamenhof_stickmusterstuch_error, body_percussion, ganjo, aliexpress-erhu, cithara-barbarica, hungarian_zither, legato_vocal_tutorial, sfztemplates |
| **CC BY 4.0** | DrumGizmo.DRSKit, DrumGizmo.MuldjordKit, WilkinsonAudio.NakedDrums, BengtNilsson.HeadroomPiano, MTG.SoloSax, Ixox.Flute, kinwie.dim-cabasa |
| **CC BY 3.0** | GregSullivan.E-Pianos (README); SalamanderGrandPiano (licence file) |
| **CC BY-SA 4.0** | SamsSonor |
| **Unlicense** | jlearman.SteelDrum (v2, 2026-10-01) |
| **Non-commercial** | jlearman.jRhodes3c / 3d (§2.19); Project16Rickenbacker4001 ("CC BY-NC-SA 3.0, modified") |
| **Sampling+** | GTownChurchSamplingProject |
| **All rights reserved** | MatsHelgesson.MaestroConcertGrandPiano (§2.20) |
| **Claimed public domain** | SplendidGrandPiano ("Public Domain samples by AKAI"), SMDrums ("Public Domain" per site; README missing) |
| **No licence found** (treat as all rights reserved) | Kastendieck.SteelDrum, Terkelsen.Mandolin, Terkelsen.Marimba, OvationGuitar, Clavecin, OrgueEglise, DamiensFunkyGuitar, Krumhorn, PickedLapharp, Starbirth.KuduShofar, TicTokMen.*, FlameStudios.Kay5StringBanjo, EthanWiner.Soundfonts |

- **Ethan Winer's originals [V]:** the upstream page says "made available for you to use in any way you'd like, royalty free, including for commercial projects, with no attribution required" [68].
- **Discord-SFZ-GM-Bank [V]**
  - Policy: "Only CC0, CC-BY, and equivalent licences are allowed… CC-NC is not permitted" [67].
  - Of its 128 melodic `.sfz` files, **118 are placeholders** (`//dummy` with `sample=*sine`).
  - The 10 real ones (with their stated licences):
    - 001 Acoustic Grand (Salamander, CC BY)
    - 002 Bright (VCSL, CC0)
    - 003 Electric Grand ("CC0, Greg Sullivan", which conflicts with CC BY 3.0 in GregSullivan.E-Pianos)
    - 005 EP1 ("CC0, Jeff Learman", possibly a special contribution, but jRhodes3 is BY-NC)
    - 026 Steel guitar (Martin HD28 by Jeff Learman, CC0)
    - 034 Finger bass (Karoryfer Killer Bass, CC0)
    - 045 Tremolo strings and 046 Pizzicato strings (CC0)
    - 105 Sitar and 112 Shanai (CC0, Narayan Bhagawan Raikar)
  - Last commit 2024-03-04; 262 MB.

### 2.16 Freesound
- **Licences [V]:** each sound has its own licence: CC0, CC BY, CC BY-NC, or the legacy Sampling+. Packs can mix licences [34]. Sound pages now show "Attribution 4.0" for CC BY sounds [45].
- **Filtering [V]:** APIv2 text search takes `filter=license:"Creative Commons 0"` or `license:"Attribution"`. Exclude `"Attribution NonCommercial"` and Sampling+. Downloading originals needs OAuth2 [35].
- **API terms [V] [36]**
  - "Terms for commercial use of the API will be negotiated on a case by case basis with UPF"
  - "Make limited intermediate copies of Content only as necessary…"
  - Don't "redistribute… Content in breach of the Content Licenses".
- **For Auralize [recommendation]:** curate CC0 and CC BY sounds offline, store their IDs, authors and licences, and host the packs under each sound's licence. Do not proxy the Freesound API from a shipped app, since commercial use of the API is negotiated separately.

### 2.17 Free drum kits with clear licences
- **DrumGizmo [V] [37]**
  - CrocellKit v1.1 ("Creative Commons Attribution 4.0 International License", 5.5 GB).
  - DRSKit v2.1 (CC BY 4.0, 13 microphones).
  - MuldjordKit v3.0 (CC BY 4.0).
  - ShittyKit (CC BY 4.0).
  - The sfzinstruments SFZ ports are of older v1.0 kits and say "don't contact the original authors" [32].
  - FreePats' stereo MuldjordKit (2020-10-18, CC BY 4.0) comes in SFZ+FLAC (157 MiB), SFZ+WAV (223 MiB), H2 (131 MiB) and SF2 (53 MiB), with "velocity layers and randomized sounds" [38].
- **Karoryfer kits (CC0) [V]:** Big Rusty, Swirly, Unruly, Frankensnare, Gogodze Phu I/II, The Hat With The Phat. Versilian and Karoryfer's **Virtuosity Drums** is also CC0 [8][30].
- **Salamander Drumkit:** CC BY-SA 3.0 (§2.5) [V].
- **AVL Drumkits (Glen MacArthur) [V] [41]**
  - "AVL Drumkits are free to download and use and are licensed CC-BY-SA 3.0. NOTE! You are free to distribute or sell any music you create with these kits without attribution, that is only required if you modify or fork the samples and library formats themselves."
  - Formats: Hydrogen, SFZ, SF2, LV2; "5-10 velocity layers per kit piece".
  - The Hydrogen feed lists the 2023 editions as CC BY-SA [39].
- **Naked Drums [S]:** CC BY 4.0 as stated by the SFZ port. It was "originally available free in Kontakt nki format"; the original author's terms were not checked [U] [42]. Specs: 10 round robins, up to 5 velocity layers, multiple mics.
- **Sam's Sonor [S]:** CC BY-SA 4.0 [32].
- **SM Drums [U]:** sfzinstruments says "Public Domain" [43], but the authors' site shows no licence statement in the pages fetched.
- **Hydrogen official feed, 52 kits [V] [39]**
  - Blank licence: 19 kits, including the Artemiy Pavlov "(sf)" kits.
  - "Do not redistribute or publish the included samples": 7 kits, including five Roland MC-307 rips.
  - "Copyright 2008 Orange Tree Samples, All Rights Reserved": 1 kit.
  - The rest are CC0, CC BY, CC BY-SA, GPL or WTFPL.
  - The kits bundled in Hydrogen's repo (GMRockKit, TR808EmulationKit) say only `<license>GPL</license>`, with no version and no sound exception [40].
  - Rule: **per-kit review only.**
- **FreePats electronic percussion [V]:** "FreePats synthesizer percussion" (CC0) is synthesised electronic drums, a clean alternative to drum-machine sample rips [20].
- **Drum machines [V]:** I found no drum-machine sample set with a verified clean licence. smplr's DrumAbuse repos say "a redistribution for archival and educational purposes — see the source collection for licensing details per machine" [50]. Hydrogen's Roland MC-307 kits say "Do not redistribute". Prefer synthesised 808/909-style voices. B5 covers tidal-drum-machines.

### 2.18 Web-audio repackagings
- **nbrosowsky/tonejs-instruments [V] [44]**
  - Code: MIT. Samples: "SAMPLES RELEASED UNDER CC-BY 3.0".
  - Sources per `sample-source-info.txt`: VSCO2 (CC0), Karoryfer (now CC0), Iowa, and three Freesound packs. I checked those packs: flcellogrl cello (CC BY 4.0), quartertone classical guitar (CC BY 4.0), donyaquick harmonium (CC0) [45].
  - Content: 19 instruments in MP3/OGG/WAV, few notes each, last push 2023-06-01.
  - Hostable with an attribution chain. Low fidelity, but the Freesound harmonium is useful for GM "Reed Organ".
- **Tone.js audio repo [V] [46]**
  - No repo-level licence; "Links and licenses for the files are located in each collection's folder".
  - Folders: `salamander` (Salamander README, CC BY 3.0); `berklee` (OLPC Berklee, "Licensed under CC BY 3.0"); `casio` ("by Yotam Mann 2015", **CC BY-NC-SA 4.0**); `drum-samples` ("taken from https://github.com/cwilso/web-audio-samples", a Chromium port with no licence file found [U]).
- **gleitz/midi-js-soundfonts [V for the README text; S for the claims] [47]:** repo MIT. Claims "FluidR3_GM… Creative Commons Attribution 3.0", "Musyng Kite… Attribution Share-Alike 3.0", "FatBoy… Attribution Share-Alike 3.0". Only FluidR3 has a verified licence upstream (MIT).
- **danigb/samples, smplr, smpldsnds [V] [50]**
  - danigb/samples: "a compilation of permissive licensed samples… converted to ogg and mp3". It labels `jlearman/` "CC0 1.0", which is **wrong** (§2.19), and Splendid Grand "Public Domain".
  - smplr: "Samples are stored at https://github.com/smpldsnds". The smpldsnds repos mostly have no licence files. Their `soundfonts` README lists Musical Artifacts entries with claimed licences (e.g. GIGA FM GM "CC 4.0"); DrumAbuse is archival-only.
  - Treat every smplr asset as "verify upstream".

### 2.19 Electric pianos
- **jRhodes3c and jRhodes3d (Jeff Learman) [V] [51]**
  - Both LICENSE files: "This sample set is provided free for use as a musical instrument. You can use the sounds in any way in your works as an artist… To distribute the samples themselves, such as in an application, software instrument, or as a sample set, the jRhodes samples are licensed under CC BY-NC-SA 4.0" (3c; it links to the by-nc page). 3d says CC BY-NC 4.0. "To use the samples in a commercial product, please contact me".
  - On 2025-11-25, 3c added: "CC BY-SA license is granted for Strudel software (https://codeberg.org/uzu/strudel), including network linking as allowed by Strudel's GNU AFFERO GENERAL PUBLIC LICENSE."
  - Licence history check: the samples were never CC0. The first-release LICENSE files (2020) already said BY-NC(-SA).
  - **For Auralize:** we may not host them. The Strudel grant names the Strudel software; whether a separate Strudel-based app is covered is unclear, so ask jjlearman@gmail.com for an explicit grant. B5 should check whether Strudel's default sounds include jRhodes.
- **Greg Sullivan E-Pianos [S] [53]:** CP80 v1.3, Pianet T v1.3, Wurlitzer EP200 v1.1. The port says they are published "with the author permission with the request for attribution", under CC BY 3.0. The author's own site calls them "Greg's free electric piano samples" with no licence text [V].
- **CC0 electric-piano alternatives [V]:** FreePats FM Synthesized Piano #1/#2; VCSL TX81Z "FM Piano" and "Piano 1"; or synthesise a Rhodes/DX tone in superdough.

### 2.20 Other pianos
- **Upright Piano KW [V]:** CC0, 2022-02-21, by Gonzalo and Roberto. Kawai upright recorded with a Zoom H1; 2 velocity layers; SFZ+FLAC 32 MiB, SF2 27 MiB, small variants 2.9–6.0 MiB [16].
- **YDP Grand [V]:** CC BY 3.0, built from the "Zenph Studios Yamaha Disklavier Pro Piano Multisamples for OLPC"; SF2 36 MiB [16].
- **Splendid Grand Piano [S] [52][27]**
  - Port README: "Public Domain samples by AKAI… released as public domain in early 2000 by Akai company… 4 velocity layers".
  - MuseScore_General's sources CSV: "Original License: Public Domain (confirmed via AKAI rep.)".
  - No Akai primary statement was found. The risk is low; record it as public domain, confirmed second-hand.
- **Headroom Piano [S]:** CC BY 4.0. Yamaha C3, 5 velocity layers, 300 samples, 156 MB FLAC; "with the author's permission as long keeping the original instrument name" [55].
- **Maestro Concert Grand [V]:** "All samples are Copyright © Mats Helgesson, 2003. All rights reserved. You may not sell this sound set… You may not modify and spread this soundfont without the author's written permission." **Avoid.** [54]

### 2.21 Other GM SoundFonts and the Musical Artifacts aggregator
- **Timbres of Heaven [V]:** "'Timbres Of Heaven' is created and developed by Don Allen, and may not be distributed on any site without the express written permission of Don Allen, or Wayne Knazek". Version 4.00(G). **Avoid.** [56]
- **FatBoy [V, archived 2020 page]:** "FatBoy is my humble attempt to make the best possible free, non commercial SoundFont… most of its samples were recorded by others". Version 0.790, about 300 MB. The fatboy.site domain is now parked [48]. **Avoid.**
- **Musyng Kite [S]:** Musical Artifacts lists `license: wtfpl` and `author: Unknown`; the description says it was assembled from "a lot of free samples out there" [49]. midi-js-soundfonts says CC BY-SA 3.0. **Avoid.**
- **TimGM6mb [V]:** Debian copyright says "License: GPL-2". The author's statement: "I created some of the samples myself and all others are either public domain or fall under the terms of the GNU General Public License." [57] There is no sound exception, and GPL-2-only cannot be relicensed. Keep it user-supplied only.
- **Sonivox EAS [V/R]:** pedrolcl/sonivox is Apache-2.0 and was pushed 2026-10-01 [58]. That it bundles a small GM wavetable is from memory [R]. Low quality; only a licence-clean curiosity.
- **Musical Artifacts [V] [49]**
  - Licences are declared by uploaders per artifact.
  - Spot checks found clearly unreliable entries, such as a game soundfont credited to "SEGA of America" and tagged GPL-v2, and an "XBOX GM Soundfont" credited to "Microsoft" and tagged CC BY 3.0.
  - Use it only to find leads, never as evidence of a licence.
- **Not verified [R]:** Tyros/PSR rips, SC-55 clones and SGM are, by name and my recollection, samples taken from commercial ROM instruments, so FreePats' rule excludes them. I did not find a clear licence for "Nice-Keys" [U].

### 2.22 Datasets as sample sources
- **NSynth [V]**
  - Licence: "made available by Google Inc. under a Creative Commons Attribution 4.0 International (CC BY 4.0) license" [59].
  - Content: 305,979 notes from 1,006 instruments "from commercial sample libraries". Each note is 4 s of monophonic audio at 16 kHz, MIDI pitches 21–108, velocities 25/50/75/100/127, held for 3 s.
  - Size: the full TFDS config is 73.07 GiB (v2.3.3).
  - Usable for classifiers, evaluation and preset auditioning, but 16 kHz is too low-fidelity for production presets.
- **TinySOL [V] [60]:** CC BY 4.0; v6.0 (2020-01-31). 2,913 notes from 14 instruments (tuba, horn, trombone, trumpet in C, accordion, contrabass, violin, viola, cello, bassoon, B-flat clarinet, flute, oboe, alto sax), ordinario only. WAV 44.1 kHz/16-bit mono; 1.03 GB tar.gz.
- **OrchideaSOL [V] [61]:** "The OrchideaSOL audio data can be used for creative purposes insofar at the use complies with the Ircam Forum License". Only the metadata is CC BY 4.0. **Do not host the audio.**
- **Good-sounds [V] [62]:** CC BY 4.0; v1.1 (2017). 12 instruments recorded at UPF/Phonos, each semitone recorded several times; mono FLAC at 48 kHz/32-bit; 13.9 GB zip.
- **Medley-solos-DB [V] [63]:** CC BY 4.0 on Zenodo; 3 s clips "extracted from the MedleyDB dataset… [and] solosDB". Evaluation only; it is not a preset source, and its upstreams carry their own terms [R].
- **OLPC Sound Samples v2 [S] [64]:** archive.org metadata gives `licenseurl: by/3.0` and 4.58 GB. Contents include the Zenph Disklavier piano multisamples and the Berklee Sampling Archive volumes (ethnic, voice, FX…). The original OLPC wiki's per-collection licence text was not retrieved [U].

### 2.23 Royalty-free but not redistributable, and plugin-locked freebies
- **99Sounds [V]:** "You do not have the right to sell or redistribute (even for free) the audio files downloaded from 99Sounds on their own or as a separate attachment from any of your work" [65].
- **Versilian commercial products [V]:** "you cannot distribute the actual commercial instruments or raw samples" [9].
- **Pianobook, Philharmonia, VPO** (above).
- **[R] Plugin-locked freebies** such as Spitfire LABS, BBC SO Discover and Berlin Free Orchestra. From memory, these are proprietary, EULA-restricted and bound to a plugin, so they can't be loaded or converted. EULAs not checked.

---

## 3. GM family coverage from shippable sources

**Preference order:** CC0, then CC BY, then MIT GM bank. "Gap" means I found no CC0 or CC BY multisample in the sources checked; use the MIT GM banks (FluidR3 / MS Basic) or a superdough synth patch instead.

| GM family (programs) | Best CC0 sources | CC BY / copyleft options | Gaps / fallback |
|---|---|---|---|
| Piano (1–8) | VCSL Steinway B / Kawai grands / uprights; Upright Piano KW; Old Piano FB (honky-tonk); VCSL harpsichords; FM EP (FreePats FM pianos, VCSL TX81Z) | Salamander V3 (best grand); YDP; Headroom; Greg Sullivan CP80 / Pianet / Wurlitzer (electric grand / EP) | Rhodes EP1: jRhodes not allowed, so FM or synth patch or MS Basic; Clavinet: gap (VCSL TX81Z Clavisynth approximates) |
| Chromatic perc. (9–16) | VCSL glockenspiel, vibraphone, marimba, xylophone, tubular bells, hand chimes; FreePats tubular bells, xylophone, glass, hang; VCSL psaltery / dan tranh (dulcimer-ish) | — | Celesta, music box: gaps (SSO celesta is Sampling+) |
| Organ (17–24) | FreePats drawbar / percussive / rock / church organ emulations; VCSL pipe + Renaissance organs; FreePats Button Accordion HN; VCSL Hohner harmonicas | tonejs-instruments harmonium (Freesound CC0) for reed organ | — |
| Guitar (25–32) | FreePats Spanish classical (nylon); FSBS Clean #1, Clean #2 Jazz, Distorted #1/#2; Karoryfer Emily / Shiny / Black-and-Green; Discord-GM Martin HD28 steel (CC0) | FreePats FSS steel-string (GPL+exception) | Muted guitar, harmonics: partial (Emilyguitar muting noises) |
| Bass (33–40) | D. Smolken double bass, Sneakybass, Meatbass (acoustic); Black And Blue Basses, Pastabass, Growlybass, Swagbass, Fashionbass, FreePats Bass Guitar YR pick/finger (electric); Karoryfer Ergo (fretless-ish); FreePats Synth Bass #1/#2, Lately Bass | — | Slap bass: gap |
| Strings (41–48) | VSCO-2 CE solo violin, violin / viola / cello sections, solo contrabass, harp; Karoryfer x Bigcat cello; VCSL concert / folk harp; VCSL / VSCO-2 timpani; Discord-GM tremolo and pizzicato (CC0) | EtherealWinds Harp II CE (CC BY 4.0); TinySOL strings (CC BY 4.0) | — |
| Ensemble (49–56) | VSCO-2 CE sections (strings 1/2); FreePats Synth Strings #1/#2; FreePats Synth Pad Choir | — | **Choir Aahs / Voice Oohs: gap** (no CC0 / CC BY acoustic choir found; SSO chorus is Sampling+); orchestra hit: build from VSCO-2 stabs |
| Brass (57–64) | VSCO-2 CE trumpet, tenor + old trombone, tuba, F horn; Karoryfer War Tuba; FreePats Synth Brass #1/#2 | TinySOL brass | Muted trumpet: gap; brass section: layer VSCO-2 |
| Reed (65–72) | VCSL tenor sax + saxello; FreePats tenor sax (VCSL); Karoryfer Bear Sax (baritone), Weresax; VSCO-2 CE oboe, clarinet, bassoon; FreePats clarinet | MTG Solo Sax (soprano / alto / tenor / baritone, CC BY 4.0) | English horn: gap |
| Pipe (73–80) | VSCO-2 CE piccolo, flute; VCSL baroque recorders, ocarinas; FreePats recorder, ocarina | Ixox Flute (CC BY 4.0) | Pan flute, blown bottle, shakuhachi, whistle: gaps (synthesise; VCSL ball whistle is 2 files) |
| Synth lead (81–88) | FreePats synth leads (square, calliope, fifths, bass+lead) | — | Best done with superdough oscillators |
| Synth pad (89–96) | FreePats pads (choir, sweep, new age, bowed) | — | superdough |
| Synth FX (97–104) | FreePats Goblins, Soundtrack, Sci-Fi, Crystal | — | superdough |
| Ethnic (105–112) | VCSL kalimbas / mbiras, dan tranh; FreePats bagpipe, kalimba, jaw harp; Karoryfer Squidpipes, erhu, ganjo, Hungarian zither; Discord-GM sitar, shanai (CC0) | — | Shamisen, koto: gaps (dan tranh approximates); banjo: ganjo / FlameStudios (unverified) |
| Percussive (113–120) | VCSL agogo, woodblock, toms, cymbals (reverse for 120), hand bells; jlearman.SteelDrum (Unlicense) | — | Taiko: approximate with VCSL bass drums; synth drum: synthesise |
| SFX (121–128) | Freesound CC0; Sonic Pi samples; VCSL ocean drum (seashore) | OLPC / Berklee FX (CC BY 3.0) | — |
| Drum kits | Karoryfer kits; Virtuosity Drums; VCSL percussion; FreePats world + synth percussion; Sonic Pi drums | DrumGizmo / MuldjordKit (CC BY 4.0); Naked Drums (CC BY 4.0 [S]); Salamander / AVL / Sam's Sonor (BY-SA); FreePats GM percussion (GPL+exc.) | Electronic drum machines: synthesise (no clean sample set verified) |

---

## 4. Recommended shortlist for Auralize (hosted strudel.json packs)

**Tier A: bundle or host by default (CC0)**
1. VSCO-2 CE (orchestral).
2. VCSL plus VCSL Keys (keys, mallets, world, percussion).
3. Karoryfer free libraries (basses, guitars, sax, tuba, cello, drums).
4. FreePats CC0 items (guitars, organs, accordion, synths, ethnic, upright KW, honky-tonk).
5. Virtuosity Drums.
6. Sonic Pi samples (drums and FX).
7. The verified CC0 items of the Discord GM bank (steel guitar, sitar, shanai, tremolo / pizzicato).
- Credit Versilian and Karoryfer anyway, as they ask.

**Tier B: host with an attribution manifest (CC BY)**
1. Salamander Grand V3: the default acoustic grand.
2. Greg Sullivan E-Pianos.
3. Headroom Piano and YDP.
4. DrumGizmo kits / FreePats MuldjordKit.
5. MTG Solo Sax and Ixox Flute.
6. EtherealWinds Harp II CE.
7. TinySOL and Good-sounds, to fill orchestral gaps.

**Tier C: full-GM fallback, so every GM program resolves to something**
- MS Basic / MuseScore_General v0.2 (MIT): preferred, since it is the newest and its provenance is documented per preset in the sources CSV.
- FluidR3Mono (MIT, 23.7 MB) as the size-constrained option.
- GeneralUser GS v2.0.3 is acceptable, but note its stated provenance uncertainty.
- Converting these to sample maps loses envelopes, filters and modulators. Re-create the main envelopes in Strudel parameters, or render notes with FluidSynth offline. Both are build-time tasks; their licences allow modification.

**Tier D: copyleft packs, opt-in, each kept as a separate pack**
- Salamander Drumkit, AVL Drumkits, Sam's Sonor: ship the converted pack under CC BY-SA.
- FreePats GM / percussion sets and the FSS guitar: ship under GPLv3+ with the exception. My reading [interpretation]: when shipping lossy transcodes, also publish the lossless originals and SFZ mapping as the "preferred form for modification".

**Compliance mechanics [recommendation]**
- Keep a `pack.json` sidecar beside each strudel.json listing:
  - licence SPDX id;
  - author or credit line;
  - source URL and version/date;
  - a "modified: converted/transcoded" note;
  - a "samples-of-samples checked" flag.
- Render a Credits panel and a `LICENSES/` folder from these sidecars.
- Licences hosted packs must never carry: NC, Sampling+, "no redistribution", or unknown.
- The AGPL covers Auralize's code; sample packs are separate works under their own licences [interpretation]. CC BY-SA and GPL packs therefore don't affect the app's licence, but each pack must keep its own terms.

---

## 5. Avoid, or leave as user-supplied only (load locally; never upload or sync)

- Sonatina Symphonic Orchestra (Sampling+, plus contamination from Philharmonia, K2000 and unknown SoundFonts).
- Virtual Playing Orchestra.
- Philharmonia samples.
- Pianobook.
- Arachno; Timbres of Heaven; FatBoy; Musyng Kite.
- jRhodes3c and 3d, unless we get a written grant.
- Maestro Concert Grand.
- Project16 Rickenbacker (BY-NC-SA); GTown Church (Sampling+).
- Tone.js `casio` (BY-NC-SA).
- OrchideaSOL audio (Ircam Forum licence).
- 99Sounds and similar "royalty-free" packs.
- Hydrogen kits marked "Do not redistribute" or with no licence.
- smplr DrumAbuse; the Mellotron archive [U]; cwilso drum samples [U].
- TimGM6mb (GPL-2, no sound exception).
- SM Drums, until its public-domain status is confirmed at source.
- All plugin-locked freebies [R]: Spitfire LABS, BBC SO Discover, Berlin Free Orchestra.
- SoundFonts that rip ROM instruments [R]: Tyros/PSR, SC-55, SGM and similar.

---

## 6. Could not verify / open questions

- **SM Drums:** no licence statement found on the authors' site. sfzinstruments says "Public Domain".
- **Naked Drums:** the original Wilkinson Audio terms were not checked; only the port's CC BY 4.0.
- **Greg Sullivan E-Pianos:** CC BY 3.0 rests on the port's claim of author permission. The author's site states no licence.
- **Splendid Grand:** public-domain status is confirmed only second-hand (Collins: "confirmed via AKAI rep."; kinwie's README).
- **No Budget Orchestra:** CC BY-SA 4.0 is known only via VPO. The original download is gone.
- **OLPC samples:** CC BY 3.0 comes only from archive.org metadata and FreePats' YDP page.
- **Accurate-Salamander:** CC BY per the sfzinstruments listing only.
- **Missing facts:** Philharmonia's format and sample count; Timbres of Heaven's size; DrumGizmo kit release dates.
- **jRhodes3c:** does the "Strudel software" grant cover a separate AGPL app built on Strudel? Ask Jeff Learman.
- **Choir Aahs / Voice Oohs:** no CC0 or CC BY acoustic choir multisample was found. Options: the MIT GM banks' choir, a FreePats synth choir pad, or commissioning or recording one.
- **Freesound API:** shipping in-app API search (as Strudel's `shabda:` does) needs a reading of Freesound's API terms on commercial use, which is "negotiated on a case by case basis". This is out of my scope; flagged for B5/B7.

---

## 7. References
1. Versilian, VSCO 2 CE page: https://versilian-studios.com/vsco-community/
2. sgossner/VSCO-2-CE (LICENSE, commits, release 1.1.0): https://github.com/sgossner/VSCO-2-CE
3. VSCO-2-CE Readme.txt: https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/Readme.txt
4. Versilian, VCSL page: https://versilian-studios.com/vcsl/
5. sgossner/VCSL (README, LICENSE commit 2026-01-14, release v1.2.2-RC): https://github.com/sgossner/VCSL
6. VCSL Keys: https://versilian-studios.com/vcsl-keys/
7. EtherealWinds Harp II CE: https://versilian-studios.com/etherealwinds-harp/
8. Virtuosity Drums: https://versilian-studios.com/virtuosity-drums/ and https://github.com/sfzinstruments/virtuosity_drums
9. Versilian FAQ: https://versilian-studios.com/questions/
10. peastman/sso (README, LICENSE, releases): https://github.com/peastman/sso
11. CC Sampling Plus 1.0 deed and legal code: https://creativecommons.org/licenses/sampling+/1.0/ and https://creativecommons.org/licenses/sampling+/1.0/legalcode
12. Virtual Playing Orchestra: https://virtualplaying.com/virtual-playing-orchestra/
13. Salamander Grand Piano V3 (archive.org): https://archive.org/details/SalamanderGrandPianoV3 (metadata: https://archive.org/metadata/SalamanderGrandPianoV3)
14. Salamander Drumkit (archive.org): https://archive.org/details/SalamanderDrumkit
15. endolith/Salamander-Drumkit README: https://github.com/endolith/Salamander-Drumkit
16. FreePats acoustic grand pianos: https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html
17. FreePats licences: https://freepats.zenvoid.org/licenses.html
18. FreePats unsuitable licences ("samples of samples"): https://freepats.zenvoid.org/unsuitable-licenses.html
19. FreePats GM sound sets: https://freepats.zenvoid.org/SoundSets/general-midi.html
20. FreePats category pages: https://freepats.zenvoid.org/ (e.g. /Guitar/acoustic-guitar.html, /Guitar/steel-acoustic-guitar.html, /ElectricGuitar/clean-electric-guitar.html, /Synthesizer/synth-bass.html, /Percussion/electric-percussion.html, /Organ/electric-organ.html, /OrchestralStrings/harp.html)
21. University of Iowa MIS: https://theremin.music.uiowa.edu/MIS.html
22. Philharmonia sound samples: https://philharmonia.co.uk/resources/sound-samples/
23. Debian fluid-soundfont copyright: https://metadata.ftp-master.debian.org/changelogs//main/f/fluid-soundfont/fluid-soundfont_3.1-5.3_copyright
24. Debian fluid-soundfont-gm package: https://packages.debian.org/sid/fluid-soundfont-gm
25. mrbumpy409/GeneralUser-GS (documentation/LICENSE.txt, README): https://github.com/mrbumpy409/GeneralUser-GS
26. GeneralUser GS homepage (linked from the repo; not fetched): https://www.schristiancollins.com/generaluser
27. MuseScore_General files (License.md, Readme.md, Sample_Sources.csv, VERSION): https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/
28. MuseScore repo share/sound (MS Basic.sf3, MS Basic_License.md, SF_VERSION, FluidR3Mono_GM.sf3): https://github.com/musescore/MuseScore/tree/main/share/sound
29. Arachno SoundFont documentation: https://www.arachnosoft.com/main/soundfont.php?documentation
30. Karoryfer free samples: https://shop.karoryfer.com/pages/free-samples
31. Pianobook EULA: https://www.pianobook.co.uk/terms-conditions/
32. sfzinstruments GitHub org (repo licences via API): https://github.com/sfzinstruments
33. SFZ Instruments site lists: https://sfzinstruments.github.io/drums/ , https://sfzinstruments.github.io/pianos/ , https://sfzinstruments.github.io/basses/ , https://sfzinstruments.github.io/vocals/ , https://sfzinstruments.github.io/brass/ , https://sfzinstruments.github.io/woodwinds/ , https://sfzinstruments.github.io/guitars/
34. Freesound FAQ: https://freesound.org/help/faq/
35. Freesound APIv2 resources: https://freesound.org/docs/api/resources_apiv2.html
36. Freesound API terms: https://freesound.org/help/tos_api/
37. DrumGizmo kits: https://drumgizmo.org/wiki/doku.php?id=kits (kits:crocellkit, kits:drskit, kits:muldjordkit, kits:shittykit)
38. FreePats acoustic drum kit (MuldjordKit): https://freepats.zenvoid.org/Percussion/acoustic-drum-kit.html
39. Hydrogen drumkit feed: https://hydrogen-music.org/feeds/drumkit_list.php
40. Hydrogen bundled drumkits: https://github.com/hydrogen-music/hydrogen/tree/master/data/drumkits
41. AVL Drumkits: https://www.bandshed.net/avldrumkits/ ; NBO directory: https://www.bandshed.net/sounds/sfz/
42. Naked Drums SFZ port: https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums
43. SM Drums: https://sfzinstruments.github.io/drums/sm_drums/ ; https://smmdrums.wordpress.com/
44. nbrosowsky/tonejs-instruments (LICENSE.md, sample-source-info.txt): https://github.com/nbrosowsky/tonejs-instruments
45. Freesound: https://freesound.org/people/flcellogrl/packs/12408/ , https://freesound.org/people/quartertone/packs/11573/ , https://freesound.org/people/donyaquick/sounds/330410/
46. Tonejs/audio: https://github.com/Tonejs/audio
47. gleitz/midi-js-soundfonts: https://github.com/gleitz/midi-js-soundfonts
48. FatBoy archived page: http://web.archive.org/web/20201130164133/https://fatboy.site/
49. Musical Artifacts, Musyng Kite: https://musical-artifacts.com/artifacts/1883 (JSON API: https://musical-artifacts.com/artifacts.json?q=…)
50. danigb/samples: https://github.com/danigb/samples ; smplr: https://github.com/danigb/smplr ; smpldsnds: https://github.com/smpldsnds
51. jRhodes3c / jRhodes3d LICENSE files and history: https://github.com/sfzinstruments/jlearman.jRhodes3c , https://github.com/sfzinstruments/jlearman.jRhodes3d
52. Splendid Grand Piano port: https://github.com/sfzinstruments/SplendidGrandPiano
53. Greg Sullivan E-Pianos port: https://github.com/sfzinstruments/GregSullivan.E-Pianos ; author site: http://www.sullivang.net/
54. Maestro Concert Grand (mcgreadme.txt): https://github.com/sfzinstruments/MatsHelgesson.MaestroConcertGrandPiano
55. Headroom Piano port: https://github.com/sfzinstruments/BengtNilsson.HeadroomPiano
56. Timbres of Heaven: https://midkar.com/SoundFonts/index.html
57. Debian timgm6mb-soundfont copyright: https://metadata.ftp-master.debian.org/changelogs/main/t/timgm6mb-soundfont/unstable_copyright
58. pedrolcl/sonivox: https://github.com/pedrolcl/sonivox
59. NSynth: https://magenta.tensorflow.org/datasets/nsynth ; TFDS: https://www.tensorflow.org/datasets/catalog/nsynth
60. TinySOL (Zenodo 3685367): https://zenodo.org/records/3685367
61. OrchideaSOL (Zenodo 3740399): https://zenodo.org/records/3740399 ; Ircam Forum licence: https://forum.ircam.fr/legal/contrat-de-licence-forum-ircam/
62. Good-sounds (Zenodo 4588740): https://zenodo.org/records/4588740
63. Medley-solos-DB (Zenodo 3464194): https://zenodo.org/records/3464194
64. OLPC sound samples v2 (archive.org): https://archive.org/details/olpc-sound-samples-v2.7z ; archived OLPC page: http://web.archive.org/web/20191229080703/http://wiki.laptop.org:80/go/Free_sound_samples
65. 99Sounds licence: https://99sounds.org/license/
66. Sonic Pi LICENSE.md and etc/samples/README.md: https://github.com/sonic-pi-net/sonic-pi
67. Discord SFZ GM Bank: https://github.com/sfzinstruments/Discord-SFZ-GM-Bank
68. Ethan Winer SoundFonts: https://ethanwiner.com/ewsf2.html
69. Osiris Piano: https://github.com/sfzinstruments/Osiris_Piano
