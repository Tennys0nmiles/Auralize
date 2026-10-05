# B5 + B7: Strudel's built-in sound sources, sampler semantics, user-pack formats and conversion tools

Fork B report for research topic 03 (instrument choice and presets). Compiled 2026-10-05.

**Scope.** This covers Part B item 5 (what Strudel ships or loads by default, where it comes from, and under what licence) and Part B item 7 (user sample-pack formats, what Strudel loads natively, and conversion tools). It does not cover item 6 (free libraries to bundle) beyond the licence of sources Strudel itself loads.

**Legend.**
- **[V]** I verified it this session from the primary source: a repo file at a pinned commit, an API, a file header, or an official licence text. The URL or path is given.
- **[R]** Recalled background knowledge that I did not re-verify here.
- **[U]** I tried and could not verify it.
- **[I]** Inferred from code that I read but did not run end-to-end.

**Strudel source pinned.** `codeberg.org/uzu/strudel` at main `0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca` (2026-10-04) [V]. Local copies of the files and artifacts I examined are under `/mnt/data/Auralize/ext/03-presets/` (`strudel/`, `sf2info/`, `waf/`).

---

## 0. Decision-relevant takeaways

1. **Most `gm_*` defaults are not safe for commercial or shipped use.**
   - `gm_*` names default to `n=0`. For 66 of the 125 names, `n=0` is a JCLive preset. JCLive's own embedded SF2 comment (Korean) says three things. Some of its data is copyrighted by the Aspirin author, the FantaGM32 author and E‑MU. Commercial use is prohibited. It may be used only for listening to and enjoying MIDI. [V]
   - Another 37 defaults come from Aspirin, a self-declared "Public Domain" bank of undocumented origin. [V]
   - Only 19 defaults are FluidR3_GM (MIT). [V]
   - webaudiofont's author said of the source SF2s, "I don't know what license they should use", and pointed licence-sensitive users to the GeneralUserGS presets. [V]
   - **Mitigation.** Have Auralize emit an explicit `.n(k)` that selects a FluidR3_GM (MIT) or GeneralUser GS variant. A table of `k` values is in §5.3.5. Better still, self-host a vetted subset (`setSoundfontUrl`) or regenerate presets from clean SF2s.
   - Three names have neither a FluidR3 nor a GeneralUser variant: `gm_fretless_bass`, `gm_bagpipe` and `gm_tinkle_bell`. [V]
2. **Strudel deliberately avoids two banks but still references other proprietary-looking ones.**
   - SBLive ("8MBGSFX E‑mu Rev B", © E‑mu 1997) and SoundBlasterOld (© E‑mu 1993) are commented out in `gm.mjs`. [V]
   - Still active are:
     - Soul Ahhs (© E‑mu Systems 1998), 3 entries
     - LesPaul (© 2000 Sonic Network, Inc.), 5 entries
     - SBAWE32 (no copyright info), 4 entries
     - Stratocaster (no info), 6 entries
     - "Acoustic Guitar" (built with the sample-CD extractor CDxtract, no copyright info), 3 entries; it is the `n=0` default of `gm_acoustic_guitar_steel`
   - All verified from the SF2 INFO chunks. [V]
3. **Licences of the other default sample sets.**
   - Clean:
     - VCSL: CC0-1.0 [V]
     - Salamander piano: CC BY 3.0, attribution required [V]
     - uzu-drumkit: Unlicense [V]
     - AKWF wavetables: CC0 [V]
   - Restricted:
     - mridangam: CC BY‑SA (4.0 per dough-samples), so share-alike applies [V]
   - Unclear, do not bundle:
     - tidal-drum-machines (66 machines, 2,348 WAVs): no licence file and no stated provenance [V]
     - Dirt-Samples: "the provenance of the contents of Dirt-Samples is largely unknown" (yaxu, 2025-01-15) [V]
     - `wt_digital` wavetables: no licence [V]
4. **Strudel's sampler is simple. A converter must work within these semantics. [V]**
   - `strudel.json` maps a name to either an array of files (selected by `n`) or an object keyed by note name, where each key holds an array of files.
   - Pitch: it picks the nearest key by absolute semitone distance (ties go to the first-listed key) and repitches by playbackRate (no time-stretch).
   - Velocity is only a gain multiplier. There are no velocity layers, no per-zone loop points, no per-zone fine tune and no release triggers.
   - Loop points (`loopBegin`/`loopEnd`) are per-pattern fractions of the buffer.
   - Workarounds:
     - put velocity layers or round-robins in the per-key array and select them with `n` patterns;
     - bake fine tuning into the audio;
     - for richer instruments, use `registerSound()` with a custom sampler in a project prelude.
5. **What Strudel loads natively.**
   - Native routes:
     - `samples()` with a JS object map, a URL to `strudel.json`, or the shortcuts `github:user/repo/branch`, `bubo:`, `local:` (localhost:5432), `shabda:` (Freesound) and `shabda/speech`
     - the Tauri desktop prefix `~/music/…`
     - the REPL "import sounds folder" feature (IndexedDB)
     - webaudiofont-format presets via `registerSoundfonts()`
   - **SF2:** only experimentally, through `loadSoundfont(url)` and `.soundfont(sf, n)` in @strudel/soundfonts (sfumato). This path connects straight to `ctx.destination`, bypassing Strudel's effects chain. It is not registered as an `s()` sound. SF3 is likely unsupported [I].
   - **No native loading:** SFZ, DecentSampler and Kontakt.
   - **Factory content:** the EULAs of Ableton, Apple (GarageBand and Logic), Image-Line (FL Studio) and Native Instruments forbid repackaging it as sample libraries. GarageBand's licence and FL Studio's EULA also restrict use outside the host application (verbatim clauses in §7.2).
6. **Conversion tooling.** Best fits for an AGPL desktop app:
   - **SF2/SF3/DLS:** spessasynth_core (Apache-2.0, pure JS, Node and browser, reads and writes SF2/SF3/DLS) to parse or render.
   - **SFZ:** @sfz-tools/core (CC0) to parse.
   - **DecentSampler:** a trivial XML parse.
   - **Long tail:** ConvertWithMoss (LGPL-3.0, Java CLI) as an optional external "convert anything to SFZ" step. This covers Kontakt NKI/NKM v1–7 (unencrypted only), EXS24, Ableton Sampler, DirectWave and WAV folders with note detection.
   - **Community tools:** I found no Strudel tool that turns SF2/SFZ into pitched `strudel.json`. `@strudel/sampler` and the community scripts emit only unpitched arrays.

---

## 5. Strudel's built-in sound sources

### 5.1 Repository status and code licences

| Item | Finding | Source |
|---|---|---|
| Main repo | `codeberg.org/uzu/strudel`, created 2025-06-12, active (last commit 2026-10-04), not archived | [V] Codeberg API `/repos/uzu/strudel` [1] |
| GitHub copy | `github.com/tidalcycles/strudel` is archived (`archived: true`), described as "MOVED TO CODEBERG", last push 2025-06-19T15:56Z, licence detected as AGPL-3.0 | [V] GitHub API [2] |
| Strudel licence | Root `LICENSE` is GNU AGPL v3; root `package.json` says `"AGPL-3.0-or-later"`. README: "Licensing info for the default sound banks can be found over on the dough-samples repository." | [V] [3] |
| `superdough` (audio engine) | npm 1.3.0 (2026-01-18), `AGPL-3.0-or-later`, 393 KB unpacked | [V] npm [4] |
| `@strudel/soundfonts` | npm 1.3.0 (2026-01-18), `AGPL-3.0-or-later`, 278 KB unpacked; deps `sfumato ^0.1.2` (ISC) and `soundfont2 ^0.5.0` (MIT) | [V] `packages/soundfonts/package.json` [5] |
| `@strudel/sampler` | npm 0.2.4 (2026-01-17), `AGPL-3.0-or-later`, Node ≥18 | [V] [6] |

### 5.2 What the strudel.cc REPL loads by default (prebake)

Source: `website/src/repl/prebake.mjs`, last changed in `3a7b237765` (2025-11-23), read at `0a6d61e1` [V] [7]. Sample maps and audio are served from `https://strudel.b-cdn.net` (BunnyCDN). Each JSON's `_base` still points at the original GitHub repo, but prebake passes the CDN base explicitly, which takes precedence (`samples(json, baseUrl || base)` in `sampler.mjs`) [V].

| Default set (name in prebake) | Contents (counted from the CDN JSON, 2026-10-05) [V] | Original repo | Licence as stated by source | Provenance notes |
|---|---|---|---|---|
| `registerSoundfonts()` → `gm_*` | 125 GM names, 866 loadable preset files, 144.05 MB total (§5.3) | `felixroos/webaudiofontdata` (fork of `surikov/webaudiofontdata`), served from `felixroos.github.io` (not the CDN) | Repo `LICENSE`: MIT, "Copyright (c) 2017 Srgy Surkv" [V]. The underlying SF2 banks carry their own terms (§5.3.3). | Converted from third-party SF2s, see §5.3 |
| `piano.json` (`s("piano")`, `.piano()`) | 1 pitched key, 29 zones A0–C8 in minor thirds, files `<note>v8.mp3` (about 220–320 KB each) | `felixroos/dough-samples/piano/` | Prebake comment and dough-samples README: Salamander Grand Piano V3, "CC-by http://creativecommons.org/licenses/by/3.0/ Author: Alexander Holm". archive.org metadata: `licenseurl` = CC BY 3.0, creator Alexander Holm, date 2011-08-12 [V] [8] | Yamaha C5, 16 velocity layers in the original, but Strudel maps only layer **v8** [V] |
| `vcsl.json` | 128 keys: 73 pitched maps and 55 unpitched percussion; 1,908 files (1,902 WAV, 6 MP3); one file per zone, so no velocity layers in the map | `sgossner/VCSL` (repo 3.97 GB; last push 2026-01-14) | CC0-1.0 (LICENSE and README: "you can do whatever you want with these sounds (even make commercial software)") [V] [9] | Versilian Studios |
| `tidal-drum-machines.json` (+ `aliasBank(tidal-drum-machines-alias.json)`) | 683 keys (`<Machine>_<bd/sd/hh/…>`), 2,348 WAV, 66 machine aliases; tag `drum-machines` | `ritchse/tidal-drum-machines`, which GitHub redirects to `geikha/tidal-drum-machines` (172 MB; last push 2026-09-25) | **No licence file** (GitHub API `license: null`) [V] | Recordings of commercial drum machines (Roland, Linn, Akai, E‑mu, Korg, Casio, Boss, Alesis…). Neither the README nor the announcement thread states a provenance [V] [10] |
| `uzu-drumkit.json` | 16 keys, 41 WAV | `tidalcycles/uzu-drumkit` (2.5 MB; last push 2025-07-17) | **Unlicense** (public-domain dedication) [V] [11] | Contributed by Mot4i, Switch Angel and Ludens (analog-processed, synthesized and modular) [V] |
| `uzu-wavetables.json` | 7 `wt_*` keys, 21 WAV | `tidalcycles/uzu-wavetables` (23 MB; last push 2025-09-28) | No licence file [V] | README: `wt_digital` "provided by Glossing" (no licence stated); `wt_vgame` from AKWF-FREE, which is **CC0-1.0** [V] [12] |
| `mridangam.json` | 13 keys (`mridangam_*`), 131 WAV | `yaxu/mrid` (42.5 MB; last push 2025-02-02) | yaxu/mrid README: "Shared under a creative commons attribution share-alike license", no version. dough-samples README: "CC-by-sa … /by-sa/4.0/ (c) Arthur Carabott 2022, Performer: Harishankar V Menon" [V] [13] | Share-alike obligations apply |
| Dirt-Samples subset (inline object map) | `casio, crow, insect, wind, jazz, metal, east, space, numbers, num` | `tidalcycles/Dirt-Samples` (174.5 MB; last push 2025-03-18). The full set, `samples('github:tidalcycles/dirt-samples')`, has 218 keys and 2,038 files [V] | No licence file or statement [V] | yaxu (2025-01-15): "the provenance of the contents of Dirt-Samples is largely unknown"; issue #20 shows e.g. a gabba kit "taken from … the Roland JV1080" [V] [14] |
| Synths | `registerSynthSounds()`: `sine/sin, sawtooth/saw, square, triangle, user, one`, `supersaw`, `pulse`, `sbd`, `bytebeat`, `bus`, noises `white/pink/brown/crackle`; `registerZZFXSounds()`: `zzfx, z_sine, z_sawtooth, z_triangle, z_square, z_tan, z_noise`; wavetables via the `wt_` prefix | code | AGPL (code) | n/a [V] [15] |
| `registerSamplesFromDB()` | Whatever the user imported with "import sounds folder" (§5.4.7) | IndexedDB | n/a | n/a |

### 5.3 General MIDI soundfonts (`gm_*`)

#### 5.3.1 How they load

All of this is verified from `packages/soundfonts/fontloader.mjs` (last change `48f6a41683`, 2025-12-28) [V] [16].

- `defaultSoundfontUrl = 'https://felixroos.github.io/webaudiofontdata/sound'`. `setSoundfontUrl(value)` lets you self-host.
- Each preset is a webaudiofont `.js` file. The loader fetches the text and executes it: `let [_, data] = preset.split('={'); return eval('{' + data);`. **This is a remote-code `eval`.** Pointing it at an untrusted host is a security risk. Vendoring the files avoids it.
- `registerSoundfonts()` registers every key of `gm.mjs` with `{ type: 'soundfont', prebake: true, fonts }`. Files load lazily on first trigger.
- Variant selection: `getSoundIndex(value.n, fonts.length)`, i.e. `round(n) mod len`. So `n` chooses **which source bank's preset** plays. It is not a round-robin.
- Zone selection: `zone.keyRangeLow <= pitch && zone.keyRangeHigh + 1 >= pitch`. This uses key range only and **ignores velocity**, and the first match wins. A note outside every zone throws "no soundfont zone found". For example, the JCLive trumpet zones cover only MIDI 36–98 [V, from `waf/0560_JCLive_sf2_file.js`].
- Pitch is computed as `playbackRate = 2^((100·midi − (originalPitch − 100·coarseTune − fineTune))/1200)`. If the zone has `loopStart > 1 && loopStart < loopEnd`, the sample loops (sustain loop).
- Strudel's ADSR is applied on top: `getParamADSR(node.gain, a, d, s, r, 0, 0.3, time, holdEnd, 'linear')`. That is a peak gain of 0.3, held to the end of the hap, then released. Vibrato and pitch envelope are supported.
- The audio inside the preset JS is base64 MP3. In the five banks' trumpet presets that I decoded, all zones are ID3/MP3 [V]. The webaudiofontdata `.bat` scripts mention `ogg` output for Fluid, but the hosted files I checked are MP3 [V].
- No GM **drum kits** (bank 128) are registered. Strudel drums come from the sample banks [V].
- `list.mjs` is marked "this list is not used anymore.." [V].

#### 5.3.2 Inventory of `gm.mjs` (last change `a6ad58a375`, 2025-07-07, "fix: remove first gm_synth_bass_1, as it doesn't work in safari") [V] [17]

- **Names.** 125 `gm_*` names. They cover GM programs 1–128, with programs 1–4 merged into `gm_piano`.
- **Entries.** The arrays hold 870 elements: 869 non-empty names plus one empty string, the last element of `gm_gunshot`, so `n=11` there fetches `/.js`.
- **Unique files.** 868 unique names. `0253_Acoustic_Guitar_sf2_file` appears twice within `gm_acoustic_guitar_steel`.
- **Broken entries.** Two names are typos that return 404:
  - `0330_FluidR3_GM_sf2_fible` at `gm_electric_bass_finger` `n=1`
  - `0370_GeneralUserGS_sf2_fil e` at `gm_slap_bass_2` `n=2`

  So there are **866 loadable files**. I confirmed every one with HEAD requests: all 866 return 200, and together they total **144,054,503 bytes**, from 57 KB to 1.24 MB per file [V].
- **Entries by source bank:**

| Bank | Entries | Unique files | MB |
|---|---|---|---|
| GeneralUserGS | 235 (+1 typo) | 235 | 30.0 |
| FluidR3_GM | 210 (+1 typo) | 210 | 52.7 |
| Aspirin | 175 | 175 | 14.4 |
| JCLive | 123 | 123 | 26.9 |
| Chaos | 101 | 101 | 4.8 |
| Stratocaster | 6 | 6 | 4.6 |
| LesPaul | 5 | 5 | 3.5 |
| SBAWE32 | 4 | 4 | 0.8 |
| Acoustic_Guitar | 3 | 2 | 1.6 |
| Soul_Ahhs | 3 | 3 | 3.8 |
| LK_AcousticSteel | 1 | 1 | 0.6 |
| LK_Godin_Nylon | 1 | 1 | 0.3 |

- **Bank that plays when `n` is unspecified (`n=0`):** JCLive for 66 names, Aspirin 37, FluidR3_GM 19, Chaos 2, Acoustic_Guitar 1 [V].
- **Commented out:** SBLive and SoundBlasterOld appear only in comments, 128 and 147 times respectively [V].

#### 5.3.3 Source banks: evidence and licence verdicts

Method: the original SF2s are kept in `surikov/webaudiofontdata/sf2/`. I made a ranged GET of the first 64 KB of each and parsed the RIFF `LIST/INFO` chunk (fields INAM, IENG, ICOP, ICMT, ICRD, ISFT) [V] [18]. Context:
- The webaudiofont README says only "Instruments came from free soundfonts", and it links licences for only GeneralUserGS and FluidR3 [V] [19].
- In webaudiofontdata issue #1 (2017-08-20), surikov answered a licence question with: "look to original SF2 files … I don't know what license they should use." He followed with "Use instruments with "GeneralUserGS" in names." [V] [20].
- The conversion scripts in `sf2/*.bat` show the sources: Fluid comes from `FluidR3Mono_GM2-313.SF2` via `MuseScoreSF2.jar`, and the LK, Acoustic Guitar, Gibson Les Paul, Stratocaster and Soul Ahhs files via `sf2convert.jar` [V].

| Bank (as named in gm.mjs) | INFO chunk evidence [V] | Stated licence | Verdict for Auralize (ship / commercial) |
|---|---|---|---|
| **FluidR3_GM** | Source per `_FluidPitch.bat`: `FluidR3Mono_GM2-313.SF2`. The FluidR3 README: "I hereby release Fluid under the MIT license"; Mono version © Michael Cowgill; MIT text (MuseScore `share/sound/FluidR3Mono_License.md`, tag v3.6.2) [V] [21] | **MIT** | **OK** (keep the copyright notice). Low risk. |
| **GeneralUserGS** | INAM "GeneralUser GS softsynth version 1.44", IENG S. Christian Collins, ICOP "2012 by S. Christian Collins". ICMT "License v2.0": "You may use GeneralUser GS without restriction for your own music creation, private or commercial… Please feel free to use it in your software projects…". The author also says he cannot "be 100% sure where all of the samples originated", though "none of them came from commercially published SoundFont packages or sample CDs"; and "please do not link directly to my download files" [V] | GeneralUser GS License v2.0 (permissive, custom) | **OK, low to moderate risk.** The current GeneralUser GS version and licence wording should be re-checked (item 6 fork). |
| **JCLive** (`JClive 2.1`) | IENG "박태성 (TaeSeong Pak) ( jclive@hanmail.net ]". ICOP "박태성,이권형,장승걸,E-MU". ICMT (decoded cp949): "이 폰트에 사용된 데이타의 몇몇은 이권형님(ASPIRIN), 장승걸님(FantaGM32), E-MU에게 저작권이 있습니다. 이 폰트를 상업적인 용도로의 사용을 금합니다. 이 폰트는 미디를 듣고 감상하고 즐기자는 목적이로만 사용을 해야합니다." In English: *some of the data is copyrighted by Lee Kwon‑hyung (ASPIRIN), Jang Seung‑geol (FantaGM32) and E‑MU; commercial use of this font is prohibited; use only for listening to and enjoying MIDI* (my translation) [V] | **Non-commercial, contains third-party (E‑mu) content** | **Do not ship or use commercially.** It is the `n=0` default for 66 names. |
| **Aspirin** ("Aspirin 160 GM GS Bank") | ICOP "Public Domain", ICRD "98. 12. 25", ISFT Vienna 2.03; no author field. JCLive's comment attributes Aspirin to 이권형 (Lee Kwon‑hyung) [V] | Self-declared "Public Domain" | **Moderate risk**: sample origin undocumented. Avoid as a default. |
| **Chaos** ("Chaos V20.sf2") | ICOP "Public Domain"; `irom` "1MGM" (EMU8000 ROM reference); no author. The Polyphone soundfont DB lists "public domain", author "Unknown" [V] [22]. A Musical-Artifacts uploader reportedly calls it SC‑55-derived [U] (403, seen only in a search snippet). | Self-declared "Public Domain" | **Moderate to high risk.** Avoid. |
| **Soul_Ahhs** | INAM "Soul Ahhs", ICOP "E-mu Systems, Inc., 1998", IENG "E-mu Sound Central", IPRD SBAWE32 [V] | **© E‑mu**, no grant | **Do not use.** 3 active entries in `gm_choir_aahs`. |
| **LesPaul** | INAM "LesPaul Small Keymap Tones", ICOP "2000 Sonic Network, Inc.", IENG "Sonic Implants", ICMT "Go to >>> www.sonicimplants.com" [V] | **© commercial vendor**, terms unknown | **Do not use.** 5 entries. |
| **SBAWE32** | INAM "User Bank", ICOP "Copyright © Information Not Present", IENG "Vienna Master", ICRD 1997 [V] | none | **Unknown provenance; do not use.** 4 entries. |
| **Stratocaster** | INAM "User Bank", ICOP "Copyright Information Not Present", ISFT Polyphone [V] | none | **Unknown; do not use.** 6 entries. |
| **Acoustic_Guitar** ("Good_Acoustic_Guitar") | ISFT "CDxtract 3.4.3:SFEDT v1.28" (CDxtract converts sample CDs), ICRD 2001, no copyright [V] | none | **High risk (possible sample-CD rip).** It is the `n=0` of `gm_acoustic_guitar_steel`. |
| **LK_Godin_Nylon** | IENG "Larry Kuhns", ICOP "Public Domain", 2001 [V] | Public Domain (self-declared) | Low to moderate. |
| **LK_AcousticSteel** | Re-saved by Polyphone 2009, ICOP "Copyright Information Not Present" [V] | none | Moderate (the LK prefix suggests Larry Kuhns [I]). |
| SBLive (not used) | INAM "8MBGSFX E-mu Rev B", ICOP "E-mu Systems, Inc. 1997" [V] | © E‑mu | Commented out in Strudel. |
| SoundBlasterOld (not used) | INAM "General MIDI", IPRD TYPHOON, ICOP "Copyright (c) E-mu Systems, Inc., 1993" [V] | © E‑mu | Commented out in Strudel. |
| Gibson Les Paul (not used) | IENG Mark Burgh, ICOP "none", 2001 [V] | none | Commented out. |

The MIT `LICENSE` on webaudiofontdata is the converter author's grant. It cannot cure third-party rights in the samples, which the issue-#1 exchange itself acknowledges [V] [20].

#### 5.3.4 Practical guidance

- **Use explicit variants.** In generated code, always emit an explicit variant, e.g. `note(...).s("gm_trumpet").n(0)`, where `n=0` happens to be FluidR3 for trumpet. Use the "first FluidR3 `n`" column in §5.3.5, or the GeneralUser column as a fallback.
  - Pin the Strudel version. Indices shift whenever upstream edits `gm.mjs`, as in commit `a6ad58a375`, which removed the first `gm_synth_bass_1`.
  - A more robust option is to ship Auralize's own alias layer, e.g. `soundAlias`, or a vendored `gm.mjs`-like map containing only FluidR3 and GeneralUser files.
- **Names without FluidR3** (or whose FluidR3 entry is the 404 typo):
  - `gm_electric_bass_finger` (use the GeneralUser variant at `n=3`)
  - `gm_fretless_bass`
  - `gm_contrabass`
  - `gm_tremolo_strings`
  - `gm_synth_strings_2`
  - `gm_tenor_sax`
  - `gm_lead_7_fifths`
  - `gm_pad_bowed`
  - `gm_bagpipe`
  - `gm_tinkle_bell`

  All verified [V].
- **Names with neither clean bank:** `gm_fretless_bass`, `gm_bagpipe` and `gm_tinkle_bell`. Map these to an alternative, e.g. fretless to `gm_electric_bass_finger:n3` (GU), or to a library from item 6.
- **Self-hosting.** Self-host the vetted subset (about 82.7 MB for all FluidR3 and GeneralUser files) and call `setSoundfontUrl()`. This removes the dependency on a 2019 GitHub Pages fork and the remote `eval`.

#### 5.3.5 Full `gm_*` table (125 names)

Abbreviations:
- Fl: FluidR3_GM, MIT
- GU: GeneralUserGS, v1.44 licence
- JC: JCLive, non-commercial
- As: Aspirin
- Ch: Chaos
- Strat: Stratocaster
- LP: LesPaul
- AWE32: SBAWE32
- AcGtr: Acoustic_Guitar
- SoulAhhs: Soul_Ahhs
- LKnyl / LKsteel: LK_Godin_Nylon / LK_AcousticSteel

"entries" is the array length that `n` wraps over, including broken entries. The `n` columns give the index of the first working FluidR3 or GeneralUser entry; blank means none. Generated from `gm.mjs` @ `0a6d61e1` [V].

| gm_* name | GM prog (1-based) | GM family | entries | n=0 bank | first FluidR3 `n` | first GeneralUser `n` | entries by bank |
|---|---|---|---|---|---|---|---|
| `gm_piano` | 1-4 | Piano | 32 | JC | 1 | 4 | GU:9 As:8 Fl:7 JC:4 Ch:4 |
| `gm_epiano1` | 5 | Piano | 11 | JC | 1 | 4 | GU:6 Fl:2 JC:1 As:1 Ch:1 |
| `gm_epiano2` | 6 | Piano | 9 | JC | 1 | 4 | GU:4 Fl:2 JC:1 As:1 Ch:1 |
| `gm_harpsichord` | 7 | Piano | 8 | JC | 1 | 4 | GU:3 As:2 JC:1 Fl:1 Ch:1 |
| `gm_clavinet` | 8 | Piano | 4 | JC | 1 |  | JC:1 Fl:1 As:1 Ch:1 |
| `gm_celesta` | 9 | Chromatic percussion | 6 | JC | 3 | 4 | Fl:2 JC:1 As:1 Ch:1 GU:1 |
| `gm_glockenspiel` | 10 | Chromatic percussion | 5 | JC | 3 | 4 | JC:1 As:1 Ch:1 Fl:1 GU:1 |
| `gm_music_box` | 11 | Chromatic percussion | 5 | JC | 3 | 4 | JC:1 As:1 Ch:1 Fl:1 GU:1 |
| `gm_vibraphone` | 12 | Chromatic percussion | 6 | JC | 3 | 4 | Fl:2 JC:1 As:1 Ch:1 GU:1 |
| `gm_marimba` | 13 | Chromatic percussion | 7 | JC | 3 | 4 | Fl:2 GU:2 JC:1 As:1 Ch:1 |
| `gm_xylophone` | 14 | Chromatic percussion | 6 | JC | 3 | 4 | Fl:2 JC:1 As:1 Ch:1 GU:1 |
| `gm_tubular_bells` | 15 | Chromatic percussion | 6 | JC | 2 | 3 | Fl:2 GU:2 JC:1 As:1 |
| `gm_dulcimer` | 16 | Chromatic percussion | 5 | As | 2 | 3 | Fl:2 As:1 Ch:1 GU:1 |
| `gm_drawbar_organ` | 17 | Organ | 7 | JC | 3 | 4 | As:2 Fl:2 JC:1 Ch:1 GU:1 |
| `gm_percussive_organ` | 18 | Organ | 6 | JC | 3 |  | Fl:3 JC:1 As:1 Ch:1 |
| `gm_rock_organ` | 19 | Organ | 5 | JC | 3 | 4 | JC:1 As:1 Ch:1 Fl:1 GU:1 |
| `gm_church_organ` | 20 | Organ | 5 | JC | 3 | 4 | JC:1 As:1 Ch:1 Fl:1 GU:1 |
| `gm_reed_organ` | 21 | Organ | 8 | JC | 3 | 4 | As:2 Fl:2 GU:2 JC:1 Ch:1 |
| `gm_accordion` | 22 | Organ | 7 | JC | 1 | 2 | GU:3 Fl:2 JC:1 As:1 |
| `gm_harmonica` | 23 | Organ | 6 | Fl | 0 | 4 | Fl:2 JC:1 As:1 Ch:1 GU:1 |
| `gm_bandoneon` | 24 | Organ | 10 | As | 3 | 4 | Fl:4 JC:2 GU:2 As:1 Ch:1 |
| `gm_acoustic_guitar_nylon` | 25 | Guitar | 9 | JC | 3 | 4 | JC:4 As:1 Ch:1 Fl:1 GU:1 LKnyl:1 |
| `gm_acoustic_guitar_steel` | 26 | Guitar | 10 | AcGtr | 3 | 4 | AcGtr:3 GU:3 As:1 Ch:1 Fl:1 LKsteel:1 |
| `gm_electric_guitar_jazz` | 27 | Guitar | 9 | JC | 3 | 4 | Strat:3 GU:2 JC:1 As:1 Ch:1 Fl:1 |
| `gm_electric_guitar_clean` | 28 | Guitar | 9 | As | 2 | 3 | Strat:3 GU:2 As:1 Ch:1 Fl:1 AWE32:1 |
| `gm_electric_guitar_muted` | 29 | Guitar | 10 | As | 7 | 2 | As:2 GU:2 Fl:2 Ch:1 JC:1 LP:1 AWE32:1 |
| `gm_overdriven_guitar` | 30 | Guitar | 10 | Fl | 0 | 3 | LP:3 As:2 AWE32:2 Fl:1 Ch:1 GU:1 |
| `gm_distortion_guitar` | 31 | Guitar | 7 | Fl | 0 | 3 | As:3 Fl:1 Ch:1 GU:1 LP:1 |
| `gm_guitar_harmonics` | 32 | Guitar | 3 | As | 1 |  | As:1 Fl:1 Ch:1 |
| `gm_acoustic_bass` | 33 | Bass | 4 | JC | 1 |  | JC:1 Fl:1 As:1 Ch:1 |
| `gm_electric_bass_finger` | 34 | Bass | 4 | JC |  | 3 | JC:1 FluidR3_GM(typo-404):1 As:1 GU:1 |
| `gm_electric_bass_pick` | 35 | Bass | 5 | JC | 1 | 3 | As:2 JC:1 Fl:1 GU:1 |
| `gm_fretless_bass` | 36 | Bass | 2 | As |  |  | As:1 JC:1 |
| `gm_slap_bass_1` | 37 | Bass | 4 | As | 2 |  | As:1 JC:1 Fl:1 Ch:1 |
| `gm_slap_bass_2` | 38 | Bass | 4 | As | 1 |  | As:1 Fl:1 GeneralUserGS(typo-404):1 JC:1 |
| `gm_synth_bass_1` | 39 | Bass | 9 | Ch | 1 | 4 | GU:5 Fl:2 Ch:1 JC:1 |
| `gm_synth_bass_2` | 40 | Bass | 7 | As | 1 | 2 | Fl:3 GU:2 As:1 JC:1 |
| `gm_violin` | 41 | Strings | 9 | As | 3 | 4 | GU:3 As:2 Fl:2 Ch:1 JC:1 |
| `gm_viola` | 42 | Strings | 5 | As | 1 | 2 | Fl:2 As:1 GU:1 JC:1 |
| `gm_cello` | 43 | Strings | 6 | As | 1 | 2 | Fl:2 GU:2 As:1 JC:1 |
| `gm_contrabass` | 44 | Strings | 3 | As |  | 2 | As:1 Ch:1 GU:1 |
| `gm_tremolo_strings` | 45 | Strings | 6 | As |  | 2 | GU:3 As:1 Ch:1 JC:1 |
| `gm_pizzicato_strings` | 46 | Strings | 6 | As | 2 | 3 | Fl:2 As:1 Ch:1 GU:1 JC:1 |
| `gm_orchestral_harp` | 47 | Strings | 5 | As | 1 | 2 | Fl:2 As:1 GU:1 JC:1 |
| `gm_timpani` | 48 | Strings | 6 | As | 2 | 3 | Fl:2 GU:2 As:1 Ch:1 |
| `gm_string_ensemble_1` | 49 | Ensemble | 11 | As | 2 | 3 | GU:4 As:3 Fl:2 Ch:1 JC:1 |
| `gm_string_ensemble_2` | 50 | Ensemble | 7 | As | 2 | 3 | GU:3 As:1 Ch:1 Fl:1 JC:1 |
| `gm_synth_strings_1` | 51 | Ensemble | 7 | As | 3 | 1 | Fl:3 GU:2 As:1 JC:1 |
| `gm_synth_strings_2` | 52 | Ensemble | 4 | As |  | 2 | GU:2 As:1 Ch:1 |
| `gm_choir_aahs` | 53 | Ensemble | 9 | As | 2 | 3 | SoulAhhs:3 Fl:2 As:1 Ch:1 GU:1 JC:1 |
| `gm_voice_oohs` | 54 | Ensemble | 6 | As | 2 | 3 | Fl:2 As:1 Ch:1 GU:1 JC:1 |
| `gm_synth_choir` | 55 | Ensemble | 5 | As | 2 | 3 | Fl:2 As:1 Ch:1 GU:1 |
| `gm_orchestra_hit` | 56 | Ensemble | 5 | As | 2 | 3 | Fl:2 As:1 Ch:1 GU:1 |
| `gm_trumpet` | 57 | Brass | 4 | Fl | 0 |  | Fl:1 JC:1 As:1 Ch:1 |
| `gm_trombone` | 58 | Brass | 5 | As | 2 | 3 | GU:2 As:1 Ch:1 Fl:1 |
| `gm_tuba` | 59 | Brass | 4 | Fl | 0 | 3 | Fl:1 As:1 Ch:1 GU:1 |
| `gm_muted_trumpet` | 60 | Brass | 5 | JC | 3 | 4 | JC:1 As:1 Ch:1 Fl:1 GU:1 |
| `gm_french_horn` | 61 | Brass | 5 | As | 1 | 2 | Fl:2 As:1 GU:1 JC:1 |
| `gm_brass_section` | 62 | Brass | 5 | JC | 3 | 4 | JC:1 As:1 Ch:1 Fl:1 GU:1 |
| `gm_synth_brass_1` | 63 | Brass | 4 | As | 1 |  | As:2 Fl:2 |
| `gm_synth_brass_2` | 64 | Brass | 7 | As | 2 |  | Fl:4 As:1 Ch:1 JC:1 |
| `gm_soprano_sax` | 65 | Reed | 5 | JC | 3 |  | Fl:2 JC:1 As:1 Ch:1 |
| `gm_alto_sax` | 66 | Reed | 6 | JC | 2 | 3 | Fl:2 JC:1 Ch:1 GU:1 As:1 |
| `gm_tenor_sax` | 67 | Reed | 4 | JC |  | 3 | JC:1 As:1 Ch:1 GU:1 |
| `gm_baritone_sax` | 68 | Reed | 6 | JC | 3 | 4 | Fl:2 JC:1 As:1 Ch:1 GU:1 |
| `gm_oboe` | 69 | Reed | 5 | JC | 2 | 3 | Fl:2 JC:1 Ch:1 GU:1 |
| `gm_english_horn` | 70 | Reed | 4 | JC | 2 |  | Fl:2 JC:1 As:1 |
| `gm_bassoon` | 71 | Reed | 4 | JC | 1 | 2 | Fl:2 JC:1 GU:1 |
| `gm_clarinet` | 72 | Reed | 6 | JC | 3 | 4 | Fl:2 JC:1 As:1 Ch:1 GU:1 |
| `gm_piccolo` | 73 | Pipe | 5 | JC | 2 | 3 | Fl:2 JC:1 As:1 GU:1 |
| `gm_flute` | 74 | Pipe | 5 | JC | 2 | 3 | Fl:2 JC:1 As:1 GU:1 |
| `gm_recorder` | 75 | Pipe | 5 | JC | 3 | 4 | JC:1 As:1 Ch:1 Fl:1 GU:1 |
| `gm_pan_flute` | 76 | Pipe | 8 | JC | 1 | 4 | Fl:2 As:2 GU:2 JC:1 Ch:1 |
| `gm_blown_bottle` | 77 | Pipe | 5 | Fl | 0 | 3 | Fl:2 JC:1 Ch:1 GU:1 |
| `gm_shakuhachi` | 78 | Pipe | 5 | JC | 1 | 4 | Fl:2 JC:1 As:1 GU:1 |
| `gm_whistle` | 79 | Pipe | 4 | Fl | 0 |  | Fl:1 JC:1 As:1 Ch:1 |
| `gm_ocarina` | 80 | Pipe | 4 | Fl | 0 | 3 | Fl:1 JC:1 As:1 GU:1 |
| `gm_lead_1_square` | 81 | Synth lead | 3 | As | 2 |  | As:1 Ch:1 Fl:1 |
| `gm_lead_2_sawtooth` | 82 | Synth lead | 7 | JC | 3 | 4 | As:2 GU:2 JC:1 Ch:1 Fl:1 |
| `gm_lead_3_calliope` | 83 | Synth lead | 7 | JC | 3 | 4 | Fl:2 GU:2 JC:1 As:1 Ch:1 |
| `gm_lead_4_chiff` | 84 | Synth lead | 6 | JC | 2 | 3 | Fl:2 GU:2 JC:1 As:1 |
| `gm_lead_5_charang` | 85 | Synth lead | 10 | JC | 1 | 4 | Fl:3 As:2 Ch:2 GU:2 JC:1 |
| `gm_lead_6_voice` | 86 | Synth lead | 6 | JC | 2 | 4 | JC:2 Fl:2 As:1 GU:1 |
| `gm_lead_7_fifths` | 87 | Synth lead | 5 | JC |  | 3 | As:2 JC:1 Ch:1 GU:1 |
| `gm_lead_8_bass_lead` | 88 | Synth lead | 5 | JC | 3 | 4 | JC:1 As:1 Ch:1 Fl:1 GU:1 |
| `gm_pad_new_age` | 89 | Synth pad | 12 | JC | 3 | 4 | GU:5 As:3 Fl:2 JC:1 Ch:1 |
| `gm_pad_warm` | 90 | Synth pad | 7 | JC | 3 | 4 | As:2 Fl:2 JC:1 Ch:1 GU:1 |
| `gm_pad_poly` | 91 | Synth pad | 7 | JC | 2 | 3 | Fl:2 GU:2 JC:1 Ch:1 As:1 |
| `gm_pad_choir` | 92 | Synth pad | 6 | Fl | 0 | 3 | JC:2 GU:2 Fl:1 As:1 |
| `gm_pad_bowed` | 93 | Synth pad | 5 | JC |  | 2 | As:2 GU:2 JC:1 |
| `gm_pad_metallic` | 94 | Synth pad | 7 | As | 2 | 3 | As:2 Fl:2 GU:2 Ch:1 |
| `gm_pad_halo` | 95 | Synth pad | 8 | Ch | 1 | 2 | Fl:2 GU:2 JC:2 Ch:1 As:1 |
| `gm_pad_sweep` | 96 | Synth pad | 7 | As | 2 | 3 | Fl:2 GU:2 As:1 Ch:1 JC:1 |
| `gm_fx_rain` | 97 | Synth effects | 6 | Fl | 0 | 2 | Fl:2 GU:2 Ch:1 As:1 |
| `gm_fx_soundtrack` | 98 | Synth effects | 5 | Fl | 0 | 2 | Fl:2 GU:2 As:1 |
| `gm_fx_crystal` | 99 | Synth effects | 10 | As | 4 | 3 | GU:5 As:2 JC:1 Ch:1 Fl:1 |
| `gm_fx_atmosphere` | 100 | Synth effects | 13 | JC | 3 | 4 | JC:5 Fl:3 As:2 GU:2 Ch:1 |
| `gm_fx_brightness` | 101 | Synth effects | 12 | JC | 3 | 4 | As:3 Fl:3 GU:3 JC:2 Ch:1 |
| `gm_fx_goblins` | 102 | Synth effects | 9 | Fl | 0 | 4 | As:3 Fl:2 JC:2 Ch:1 GU:1 |
| `gm_fx_echoes` | 103 | Synth effects | 10 | Fl | 0 | 4 | GU:3 Fl:2 JC:2 As:2 Ch:1 |
| `gm_fx_sci_fi` | 104 | Synth effects | 9 | Fl | 0 | 3 | Fl:3 As:2 GU:2 Ch:1 JC:1 |
| `gm_sitar` | 105 | Ethnic | 7 | As | 1 | 4 | Fl:2 GU:2 As:1 JC:1 Ch:1 |
| `gm_banjo` | 106 | Ethnic | 6 | Fl | 0 | 4 | GU:2 Fl:1 JC:1 As:1 Ch:1 |
| `gm_shamisen` | 107 | Ethnic | 7 | JC | 1 | 4 | Fl:2 GU:2 JC:1 As:1 Ch:1 |
| `gm_koto` | 108 | Ethnic | 9 | Fl | 0 | 4 | GU:4 Fl:2 JC:1 As:1 Ch:1 |
| `gm_kalimba` | 109 | Ethnic | 5 | JC | 1 | 4 | JC:1 Fl:1 As:1 Ch:1 GU:1 |
| `gm_bagpipe` | 110 | Ethnic | 1 | As |  |  | As:1 |
| `gm_fiddle` | 111 | Ethnic | 9 | JC | 3 | 4 | GU:3 As:2 Fl:2 JC:1 Ch:1 |
| `gm_shanai` | 112 | Ethnic | 5 | As | 1 | 4 | As:1 Fl:1 JC:1 Ch:1 GU:1 |
| `gm_tinkle_bell` | 113 | Percussive | 1 | As |  |  | As:1 |
| `gm_agogo` | 114 | Percussive | 6 | JC | 3 | 4 | Fl:2 JC:1 As:1 Ch:1 GU:1 |
| `gm_steel_drums` | 115 | Percussive | 6 | Fl | 0 | 4 | Fl:2 As:1 JC:1 Ch:1 GU:1 |
| `gm_woodblock` | 116 | Percussive | 9 | JC | 3 | 4 | Fl:3 GU:3 JC:1 As:1 Ch:1 |
| `gm_taiko_drum` | 117 | Percussive | 10 | JC | 1 | 4 | Fl:4 GU:3 JC:1 As:1 Ch:1 |
| `gm_melodic_tom` | 118 | Percussive | 9 | JC | 3 | 4 | Fl:4 GU:2 JC:1 As:1 Ch:1 |
| `gm_synth_drum` | 119 | Percussive | 7 | JC | 3 | 4 | Fl:2 GU:2 JC:1 As:1 Ch:1 |
| `gm_reverse_cymbal` | 120 | Percussive | 9 | JC | 3 | 4 | GU:5 JC:1 As:1 Ch:1 Fl:1 |
| `gm_guitar_fret_noise` | 121 | Sound effects | 8 | JC | 3 | 4 | GU:3 As:2 JC:1 Ch:1 Fl:1 |
| `gm_breath_noise` | 122 | Sound effects | 8 | Fl | 0 | 4 | GU:3 As:2 Fl:1 JC:1 Ch:1 |
| `gm_seashore` | 123 | Sound effects | 16 | JC | 3 | 4 | GU:7 As:5 JC:2 Ch:1 Fl:1 |
| `gm_bird_tweet` | 124 | Sound effects | 7 | Fl | 0 | 3 | GU:4 Fl:1 JC:1 As:1 |
| `gm_telephone` | 125 | Sound effects | 10 | JC | 3 | 5 | As:4 GU:3 JC:1 Ch:1 Fl:1 |
| `gm_helicopter` | 126 | Sound effects | 16 | JC | 2 | 3 | GU:10 Fl:3 As:2 JC:1 |
| `gm_applause` | 127 | Sound effects | 15 | JC | 3 | 4 | As:6 GU:6 JC:1 Ch:1 Fl:1 |
| `gm_gunshot` | 128 | Sound effects | 12 | JC | 3 | 4 | GU:5 As:3 JC:1 Ch:1 Fl:1 (empty):1 |

### 5.4 Sampler semantics (what a converter must target)

Sources: `packages/superdough/sampler.mjs` (last change `3cefbf80bf`, 2026-02-19), `packages/superdough/util.mjs` (`f8750901f0`, 2026-01-18), `packages/superdough/superdough.mjs`, `helpers.mjs`, and the docs page `website/src/pages/learn/samples.mdx`, all at `0a6d61e1` [V] [23]. I ran the lookup function (`getCommonSampleInfo`) in Node 18 to confirm the edge cases below [V].

#### 5.4.1 `strudel.json` / `samples()` map format

```json
{
  "_base": "https://example.org/pack/",
  "kick":  "bd/kick.wav",
  "snare": ["sd/a.wav", "sd/b.wav"],
  "moog":  { "g2": "moog/G2.wav", "g3": ["moog/G3_soft.wav", "moog/G3_hard.wav"], "g4": "moog/G4.wav" }
}
```

- A value can be a string, an array, or an object whose keys are note names and whose values are a string or an array. Arrays are prefixed with `_base`; a `_base` inside a value overrides it. Keys starting with `_` are ignored.
- Names are lower-cased and spaces become `_` in `registerSound` (`key.toLowerCase().replace(/\s+/g, '_')`).
- Keys prefixed `wt_` register as wavetables, not samples (`registerSampleSource`).

#### 5.4.2 Sample and pitch resolution

The core code, verbatim from `util.mjs`:

```js
let midi = valueToMidi(hapValue, 36);
let transpose = midi - 36; // C3 is middle C;
if (Array.isArray(bank)) { index = getSoundIndex(n, bank.length); url = bank[index]; }
else { const closest = Object.keys(bank).filter((k) => !k.startsWith('_'))
         .reduce((closest, key) => (!closest || Math.abs(midiDiff(key)) < Math.abs(midiDiff(closest)) ? key : closest), null);
       transpose = -midiDiff(closest); index = getSoundIndex(n, bank[closest].length); url = bank[closest][index]; }
```

- **Note numbering.** `noteToMidi('c4') = 60`, `c3 = 48`, `a4 = 69`. Accidentals are `#`, `b`, `s` (sharp) and `f` (flat), so `Ds1` is a valid key [V by running it].
- **Unpitched arrays.** An array bank is treated as recorded at **MIDI 36** (c2 in Strudel's numbering, despite the comment "C3 is middle C"). With no note, it plays at original speed; `note("c3")` plays +12 semitones and `note("g3")` +19 [V by running it]. **For pitched content, always use object (note-keyed) maps.**
- **Pitched maps.** The nearest key wins by absolute semitone distance.
  - **Ties go to the first key in insertion order.** Keys `{c#4, b3}` with `note c4` pick c#4; the reverse order picks b3 [V].
  - Keys must be note names. A numeric key like `"60"` throws `not a note`. Keys cannot express cents; fractional MIDI notes (e.g. 60.5) do transpose fractionally at play time [V].
- **Repitching.** `playbackRate = |speed| · 2^(transpose/12)`, applied as plain playbackRate, so duration and formants shift [V]. `speed < 0` reverses. `unit('c')` scales the rate to the buffer duration.
- **`n` indexing.** `n` indexes within the array of the chosen key (or the whole array bank) as `round(n) mod len`. Negatives wrap (`n=-1` gives the last) and fractions round (`1.6` gives 2) [V]. The REPL's mini-notation `s("hh:3")` is the same thing. **This is the only hook for velocity layers or round-robins.**

#### 5.4.3 Banks and aliases

- `.bank("RolandTR909")` prepends `RolandTR909_` to `s`. Some banks lack some sounds (docs) [V].
- `soundAlias(original, alias)` copies a sound-map entry [V].
- `aliasBank(bank, alias)`, `aliasBank({bank: alias|[aliases]})` or `aliasBank(urlToJson)` aliases bank prefixes. Prebake loads `tidal-drum-machines-alias.json` this way [V].

#### 5.4.4 Envelopes, clip, loop, cut

- **Default ADSR for samples.** `getADSRValues([a,d,s,r])` returns `[0.001, 0.001, 1, 0.01]` when all four are unset [V].
- **When a note stops.** If `clip`, `loop` and `release` are all unset, the sound plays the whole slice, i.e. one-shot (`duration = sliceDuration`). Otherwise it holds until the end of the hap, then releases [V].
- **Begin, end and loop points.** `begin`/`end` (0–1) slice the buffer. `loop` with `loopBegin`/`loopEnd` (0–1, defaults 0 and 1) loop it [V]. **These are fractions of the buffer per hap, not per-sample metadata.** Per-zone SF2/SFZ loop points cannot be stored in `strudel.json`.
- **Cut groups.** `cut` is a cut group (choke) with a 10 ms fade [V].
- **Pitch modulation.** Vibrato and pitch envelope act on `detune` for both samples and soundfonts [V].

#### 5.4.5 Velocity

`velocity` default 1; `gain *= velocity; // velocity currently only multiplies with gain. it might do other things in the future` (`superdough.mjs`) [V]. There is no velocity-to-sample-layer selection for samples or soundfonts. To emulate layers, put layers in the per-key array and emit `.n(layer)` from the transcribed dynamics, together with `.velocity(v)`.

#### 5.4.6 `registerSound` (custom instruments)

`registerSound(name, (time, value, onended) => ({ node, stop }), data)`. The returned `node` is connected into the standard effects chain (technical manual, "Sounds") [V] [24]. This is the escape hatch for a richer Auralize sampler with velocity layers, true zone ranges, per-zone loops and release samples, while keeping Strudel's effects. Its definition would have to live in a project prelude so that "code is the source of truth" still holds.

#### 5.4.7 Loading routes

| Route | Semantics | Source |
|---|---|---|
| `samples({...}, baseUrl)` | Object map as in §5.4.1 | [V] sampler.mjs |
| `samples('https://…/strudel.json')` | Fetches JSON; base = `_base` or the URL's directory | [V] |
| `samples('github:user/repo/branch')` | `https://raw.githubusercontent.com/<user>/<repo>/<branch>/strudel.json`; repo defaults to `samples`, branch to `main` | [V] `githubPath()` |
| `samples('bubo:<name>')` | `github:Bubobubobubobubo/dough-<name>` | [V] |
| `samples('local:')` | `http://localhost:5432` (the @strudel/sampler server) | [V] |
| `samples('shabda:bass:4,hihat:4')`, `shabda/speech…` | Freesound queries and TTS via `https://shabda.ndre.gr/…json?strudel=1`. Freesound licences vary per sound, so this is unsuitable for shipped presets unless filtered to CC0 [R] | [V] code |
| Tauri desktop `samples('~/music/<sub>')` | `registerSamplesPrefix('~/music/')` reads the OS Audio dir; if there is no `strudel.json`, it writes one grouping `wav`/`mp3` by parent folder (arrays only) | [V] `website/src/repl/files.mjs` [25] |
| REPL "import sounds folder" | `<input webkitdirectory>`. Audio files (`wav, mp3, flac, ogg, m4a, aac`) are stored as Blobs in IndexedDB database `samples`, store `usersamples` (keyPath `id` = webkitRelativePath), then registered as **unpitched arrays per parent folder**, sorted alphabetically (numeric-aware) and served via `URL.createObjectURL`. Docs: "The samples within each sound use zero-based indexing in alphabetical order." | [V] `idbutils.mjs` (`f38792c569`, 2025-11-01), `ImportSoundsButton.jsx`, samples.mdx [26] |
| `npx @strudel/sampler [--json] [--flat] [--dir]` | Node HTTP server on 5432 with CORS `*`, serving `wav/mp3/ogg`. Banks = parent folder, or the full sub-path with `--flat`. `--json` writes `strudel.json`. **Arrays only; no pitch detection.** | [V] `packages/sampler/sample-server.mjs` (`adcbf9240e`, 2026-08-05) [27] |
| `registerSoundfonts()` / `setSoundfontUrl()` | webaudiofont `.js` presets only (§5.3.1) | [V] |
| `loadSoundfont(url)` + `pattern.soundfont(sf, n)` | In the REPL eval scope (`website/src/repl/util.mjs` imports `@strudel/soundfonts`). Parses a **real `.sf2`** with sfumato/soundfont2 and plays preset `n % presets.length` via `startPresetNote`. **This bypasses superdough**: sfumato's `applyOptions` does `panner.connect(ctx.destination)`, so no Strudel effects or orbits apply. Zone choice is by key range only (`isActiveZone`). Velocity is fixed (default 0.3). Loop mode 1 and the DAHDSR volume envelope are honoured. The `registerSound` integration is commented out. Sample data is read as raw `int16`, so **SF3 (Ogg) is presumably unsupported** [I]. | [V] `packages/soundfonts/sfumato.mjs` (`e3680b96de`, 2025-06-30); sfumato `src/index.ts` [28] |

#### 5.4.8 What survives conversion into `strudel.json`

| Multisample feature | Expressible natively? | How |
|---|---|---|
| Key zones with root notes | Approximately | One key per root note. Zone boundaries become midpoints between roots, with ties going to the first-listed key. Explicit `lokey`/`hikey` that are off-centre are lost. |
| Velocity layers | No (gain only) | Arrays per key ordered soft to loud, plus `.n(layer)` in generated code. Or a custom `registerSound`. |
| Round robins | Partly | Arrays plus `n` patterns (e.g. `irand`, cycling `n`). |
| Sustain loops (per zone) | No | Pattern-level `loop/loopBegin/loopEnd` is a fraction per hap. Pre-render long sustains or use a custom sampler. |
| Fine tune per zone | No | Bake it into the audio (resample) at conversion time. |
| Release triggers, legato, key-switches, CC switches | No | Drop them, or use a custom sampler. |
| Amp/filter envelopes, LFOs | Pattern-level only | Emit `.attack().decay().sustain().release()`, `.lpf()`, `.lpenv()` etc. per instrument. |
| One-shot vs sustained | Yes | Omit `clip`/`release` for one-shot, or emit `.clip(1)` / `.release()` for note-length behaviour. |

---

## 7. User-pack formats and conversion

### 7.1 Format matrix

| Format | What it is | Strudel native? | Path into Auralize | Notes |
|---|---|---|---|---|
| **Folder of WAV/MP3/OGG/FLAC** | Plain files | Yes, as **unpitched arrays** (import folder, `@strudel/sampler`, Tauri `~/music`) [V] | Parse notes from file names or WAV `smpl`/`inst` chunks, or estimate f0, then build a pitched map | See §7.4 |
| **SF2** (RIFF, PCM) | E‑mu/Creative SoundFont 2 | Only the experimental `loadSoundfont` + `.soundfont()`, outside the FX chain [V] | Parse (spessasynth_core / soundfont2), extract samples and zones, write a pitched map; or render notes offline | Check the bank's INFO `ICOP` before shipping |
| **SF3** | SF2 with Ogg Vorbis samples, introduced by MuseScore. sftools README: "non standard and can be used only (so far) by MuseScore" (historical) [V] | No [I] | spessasynth_core reads and writes SF3 [V]; js-synthesizer with the `-with-libsndfile` build [V]; Polyphone and sftools convert [V] | |
| **SFZ** | Open text format plus WAV/FLAC/OGG | No | `@sfz-tools/core` `convertSfzToJson`, then a map | ConvertWithMoss reads and writes SFZ; Polyphone exports SFZ from SF2 [V] |
| **DecentSampler `.dspreset` / `.dslibrary` / `.dsbundle`** | Documented XML. `<DecentSampler><groups><group><sample path rootNote loNote hiNote loVel hiVel start end tuning volume pan trigger loopStart loopEnd loopCrossfade loopEnabled …/>` [V] [29]. Samples are WAV/AIFF/FLAC. `.dslibrary` = ZIP of presets plus samples; `.dsbundle` = the same, uncompressed (per ConvertWithMoss docs) [V] [30] | No | `DOMParser`, then a map (easy) | The player is free but closed-source [V]. Each library (e.g. Pianobook) has its own licence (item 6). |
| **Kontakt `.nki/.nkm/.nkx/.ncw`** | Native Instruments, proprietary | **No, and not planned.** The formats are undocumented and commercial libraries are **encrypted**. ConvertWithMoss can read **unencrypted** NKI/NKM for Kontakt 1, 1.5, 2–4.1.x, 4.2.2+ and 5–7, and "(Most) NCW", but "Encrypted files are not supported" [V] [30]. NI's EULA also forbids using the samples "as a sound library for any kind of … virtual instrument, sample library, sample-based product" (§7.2) [V] | At most, let users convert **their own unencrypted** NKIs with ConvertWithMoss to SFZ at their own responsibility | |
| **Ableton Packs / Core Library** (`.alp`, `.adv` Sampler/Simpler presets) | Proprietary | No | ConvertWithMoss reads and writes "Ableton Sampler" [V] | **EULA bars use as a sample library** (§7.2) |
| **GarageBand / Logic** (Apple Loops, EXS24 `.exs`, CAF) | Proprietary | No | ConvertWithMoss reads EXS24 and CAF incl. ALAC/AAC [V] | GarageBand licence bars extraction and use outside the app (§7.2) |
| **FL Studio factory content** (DirectWave etc.) | Proprietary | No | ConvertWithMoss reads and writes "FL Studio DirectWave" [V] | Image-Line EULA: "for your use only with the Software" (§7.2) |
| DLS | Downloadable Sounds | No | spessasynth_core reads and writes DLS, and converts DLS↔SF2 [V] | |

### 7.2 Licence barriers in factory and commercial content

**Native Instruments EULA**, version 2026-07-01, §3.7 "Sound License Agreement". Wording comes from the WebFetch extraction; re-check it before relying on it legally [V] [31]:
> "The provided samples, instruments and presets can be used for commercial or non-commercial music and audio productions without the prior permission from Native Instruments" … "The usage of this Product (in particular samples, instruments and presets) for the creation of a sound library or as a sound library for any kind of synthesizer, virtual instrument, sample library, sample-based product or other musical instrument is strictly prohibited." … "Individual samples, sound sets or audio loops may not be distributed (commercially or otherwise) standalone."

**Ableton EULA §5(3)** (WebFetch extraction) [V] [32]:
> "use the materials … to create your own original musical compositions, provided that additional material is added, and the respective presets, sound samples, loops … will be significantly transformed." … "The materials are not to be resold, sublicensed, or otherwise distributed" … "The usage of any materials … for the creation of other sound packs, as a sound library for any kind of (software) synthesizer, virtual instrument, sample library, sample-based product or other musical instrument, is prohibited." … "You may not reformat, mix, filter, re-synthesize or otherwise alter any of the materials … for use in any kind of standalone commercial sampling product/package or software without the express written consent of Ableton."

**Apple GarageBand SLA**, EA1748, 03/10/2021. Verbatim from the PDF via pdftotext [V] [33]:
> "…you may use the Apple and third party content, including individual samples, sound sets, audio loops, … ("Digital Materials"), contained in or otherwise included with the Apple Software, on a royalty-free basis, to create your own original soundtracks for your video and audio projects. … However, Digital Materials may not be commercially or otherwise distributed on a standalone basis, nor may they be repackaged in whole or in part as audio samples, sound libraries, sound effects or music beds. You may not use, extract or distribute, commercially or otherwise, on a standalone basis, any Digital Materials contained within or provided as a part of the Apple Software, or otherwise use the Digital Materials outside the context of its intended use as part of the Apple Software."

**Apple Logic Pro X SLA**, EA1004, §B "Sample Content". Verbatim [V] [34]:
> "…all Sample Content included in the Apple Software may be used on a royalty-free basis to create your own original soundtracks for your film, video and audio projects. … however, individual Sample Content assets may not be commercially or otherwise distributed on a standalone basis, nor may they be repackaged in whole or in part as audio samples, clipart, music beds, sound effects, sound files, sound libraries, stock animation, or similar assets."

**Image-Line Software EULA**, web page, fetched 2026-10-05. Verbatim from the HTML text [V] [35]:
> "These Digital Content are provided for your use only with the Software, for use as musical instruments and sound design elements, and for integration into, or use in development of, musical compositions. The Digital Content & Tools are not to be resold, sublicensed, or otherwise distributed, except as expressly provided herein. The usage of any mat Digital Content & Tools for the creation of other sound packs, as a sound library for any kind of (software) synthesizer, virtual instrument, sample library, sample-based product or other musical instrument, is prohibited."

**Implications for Auralize:**
- Never bundle or host any of this content.
- Do not offer importers that target these libraries. Even a user's private conversion would put their factory content into "a sound library for … a sample-based product", which the Ableton, NI and Image-Line clauses prohibit. GarageBand's terms and Image-Line's EULA also restrict use outside the host application.
- An importer for open formats (SFZ, SF2, DecentSampler, WAV) is fine. The user remains responsible for the rights to what they import. A UI warning is advisable [I].

### 7.3 Conversion and playback tools

| Tool | What it does for us | Licence (as stated) | Last release / commit | Size | Runtime | JS / WASM |
|---|---|---|---|---|---|---|
| **spessasynth_core** | Reads and writes SF2, **SF3** and DLS; DLS↔SF2; full modulators; MIDI/RMIDI/XMF; renders without WebAudio. **Best SF2/SF3 → `strudel.json` extractor or offline renderer.** | Apache-2.0 [V] [36] | v4.3.22, 2026-08-24 [V] | 2.3 MB unpacked (npm) | Any modern JS env incl. Node [V] | Pure JS/TS |
| spessasynth_lib | WebAudio/AudioWorklet wrapper of the above | Apache-2.0 [V] | 4.3.14, 2026-08-18 [V] | 2.4 MB | Browser | JS |
| **js-synthesizer** + libfluidsynth | FluidSynth 2.4.6 compiled to WASM. SF2 always; **SF3 with `libfluidsynth-2.4.6-with-libsndfile.js`**; AudioWorklet; Node since 1.11.0 | Wrapper BSD-3-Clause; libfluidsynth **LGPL-2.1** [V] [37] | 1.13.0, 2026-04-20 [V] | 6.9 MB unpacked | Browser and Node | JS + WASM |
| soundfont2 (Mrtenz) | SF2 parser in TS, "not fully compliant yet" with SF 2.01 | MIT [V] [38] | 0.5.0, 2024-10-08 [V] | 0.53 MB | Node and browser | JS |
| soundfont2-esm (froos) | ESM fork of the above, used by sfumato 0.3 | MIT [V] | 0.6.0, 2026-04-12 [V] | 0.22 MB | | JS |
| sfumato | SF2 player on WebAudio (Strudel's `loadSoundfont`) | ISC [V] [28] | 0.3.0, 2026-04-12. Strudel pins `^0.1.2` [V] | 15 KB | Browser | JS |
| sf2-parser (colinbdclark) | SF2 parser derived from gree/sf2synth.js | MIT (`MIT-LICENSE.txt`) [V] | last push 2018-05-14 [V]; not on npm under this name [V] | 107 KB repo | Browser | JS |
| webaudiofont (player) + webaudiofontdata | Player and pre-converted presets. The converter (`MuseScoreSF2.jar` / `sf2convert.jar` in the `.bat` files) **source not located** [U] | Player GPL-3.0(-or-later) [V]; data repo MIT, but see §5.3.3 | npm 3.0.4, 2022-06-28; data last push 2019-03-07 [V] | 5.5 MB npm; data 326 MB | Browser | JS |
| **Polyphone** | SF2/SF3/SFZ/sfArk editor with auto root-key detection and auto-loop. **CLI:** `-1` to sf2, `-2` to sf3 (`-c 0/1/2` quality), `-3` to sfz, `-4` to csv | GPL-3.0 [V] [39] | 2.6.0, 2026-05-25 [V] | 197 MB repo | Desktop C++/Qt | No |
| MuseScore sftools (`sf3convert`) | SF2 → SF3 (Ogg) and to C | LGPL v2 (`COPYING.LIB` = GNU Library GPL v2) [V] [40] | last push 2020-11-09 [V] | 71 KB | C++/Qt CLI | No |
| **ConvertWithMoss** | About 65 multisample formats (SF2, SFZ, DecentSampler, Kontakt NKI/NKM v1–7 unencrypted, NCW, EXS24, Ableton Sampler, DirectWave, Bitwig, TAL, Akai/E‑mu/Korg/Roland…); WAV folders with note detection from metadata or file names; auto-transpose by measured pitch; loop-click snapping; GUI and CLI (`ConvertWithMoss -s <src> -d <dst> in out`). **No `strudel.json` output**: convert to SFZ/WAV first. | LGPL-3.0 [V] [30] | 20.3.0, 2026-09-19 [V] | 14.9 MB repo | Java (JDK ≥ 25 to build) | No |
| **@sfz-tools/core** (sfzlab) | `convertSfzToJson`, `convertSfzToXml` | CC0-1.0 [V] [41] | 1.0.0, 2026-02-22 [V] | 4.8 MB unpacked | Node and browser | JS/TS |
| sfz-web-player (sfzlab) | SFZ player on the Web Audio API (app) | CC0-1.0 [V] [42] | last push 2026-01-29 [V] | 9.3 MB repo | Browser | JS |
| sfz-parser (npm) | Small SFZ parser | MIT (npm metadata) [V] | 0.0.9, 2020-06-05 [V] | 10 KB | | JS |
| sfizz (lib) / sfizz-ui | SFZ engine (C++). **Both repos archived** (2025-03-17 / 2025-03-19) [V] | BSD-2-Clause [V] | archived | | Native | No |
| sfizz-webaudio | WASM demo; "only generators and embedded sample files are supported" [V] | MIT [V] [43] | last push 2024-06-20 [V] | 0.6 MB | Browser (Chrome) | WASM |
| **smplr** (danigb) | `Sampler` with SFZ-like presets (per-region pitch, velocity, round-robin), `Soundfont` (midi-js-soundfonts), `Soundfont2` (reads .sf2 via soundfont2), `Versilian` (VCSL, "partial support"), drum machines and more; offline rendering | MIT (npm `license` + README "MIT License"; GitHub API shows no licence file) [V] [44] | 1.1.0, 2026-09-28 [V] | 1.1 MB | Browser | JS |
| Tone.js `Sampler` | Note→URL map; nearest buffer within 96 semitones (prefers the higher note on a tie); attack, release, curve, loop; velocity = gain | MIT [V] [45] | 15.1.22, 2025-04-27 [V] | 5.4 MB | Browser | JS |
| midi-js-soundfonts (gleitz) | Pre-rendered GM per-note MP3/OGG in JS/JSON (FluidR3_GM, MusyngKite, FatBoy, Tabla) | Repo MIT. README: **FluidR3_GM rendering "Creative Commons Attribution 3.0"**, **MusyngKite CC BY‑SA 3.0**, **FatBoy CC BY‑SA 3.0**, Tabla not stated [V] [46] | last push 2022-03-09 [V] | 5.07 GB repo | Browser | JS data |
| @strudel/sampler | Folder → unpitched `strudel.json` and local server | AGPL-3.0-or-later [V] | 0.2.4, 2026-01-17 [V] | 40 KB | Node ≥ 18 | JS |
| Community | ilesinge gist `generateStrudelJSON.sh` (arrays; updated 2025-11-26; no licence stated) [V] [47]; `apostolos-geyer/StrudelSoundbanks` (packs; no licence) [V]. GitHub search on 2026-10-05: "strudel sfz" returned 0 repos; "strudel soundfont" returned only sfumato among converters [V] | | | | | |

### 7.4 Suggested import pipeline (design notes, [I])

1. **Detect the format.** Try `.sf2/.sf3/.dls` first, then `.sfz`, `.dspreset/.dslibrary/.dsbundle`, then a folder of audio. Otherwise suggest the optional ConvertWithMoss CLI (user-installed Java) to SFZ, then continue with SFZ.
2. **Parse into an internal model.** Each zone holds root key, key range, velocity range, loop, tune, gain, round-robin index and articulation.
   - SF2/SF3/DLS: `spessasynth_core`.
   - SFZ: `@sfz-tools/core`.
   - DecentSampler: `DOMParser`.
   - WAV folder: parse note tokens from names, or read WAV `smpl` (root, loops) and `inst` (ranges) chunks, which ConvertWithMoss also reads [V]. Fall back to f0 estimation.
3. **Normalize.**
   - Bake fine-tune into the audio.
   - Optionally render the loop out to a fixed length for sustained instruments.
   - Encode to OGG/MP3, choosing per target engine. Check Ogg support in WKWebView before relying on OGG on macOS Tauri [U].
4. **Emit.**
   - A `strudel.json` pitched map: keys are root-note names, each holding an array sorted by velocity layer, then round-robin.
   - A sidecar `auralize.json` with velocity ranges, loops and envelopes. Auralize's code generator maps transcribed dynamics to `.n()` and `.velocity()`, and loops or envelopes to pattern parameters.
   - If fidelity matters, a prelude `registerSound` custom sampler reads the sidecar.
5. **Run a licence gate.**
   - Read SF2 `ICOP`/`ICMT` and any README or LICENSE in the pack.
   - Store the licence string with the preset.
   - Mark the preset "local-only, not shareable" unless it is CC0, CC BY, MIT or similar.

### 7.5 Folder-of-WAV naming conventions

- **Verified examples:**
  - Salamander in Strudel: `C4v8.mp3`, `Ds1v8.mp3`, `Fs2v8.mp3` (note, then `v` and layer; `s` = sharp) [V]
  - VCSL recommended syntax: `[Instrument]_[Articulation]_[Mic]_vl[Velocity]_rr[RR].wav`, e.g. `JHPiano_Sus_Close_A#0_vl4_rr1.wav` [V] [9]
  - Dirt-Samples: `moog/005_Mighty Moog G3.wav` [V]
- **Octave ambiguity.** Different vendors and DAWs label MIDI 60 as C3 or C4 [R]. ConvertWithMoss's "Transpose: Auto" exists because "some commercial SoundFonts carry root keys one octave above the samples' true pitch" [V]. **Always verify a parsed root note against measured f0** (YIN/pYIN on the sustain portion) and snap to the nearest semitone. Polyphone also offers "automatic recognition of root keys" [V].
- **Accidentals and enharmonics.** Accept `#`, `b`, `s` and `f` (Strudel's tokenizer). Normalize enharmonics before writing keys, because Strudel resolves keys by MIDI distance, so `Db4` and `C#4` are equivalent.

---

## 8. Verified vs recalled, and open items

- **Verified this session [V]:**
  - all Strudel code semantics, by reading at a pinned commit and running `getCommonSampleInfo`
  - every `gm_*` count, index and file size (HEAD requests on all 868 unique names)
  - the SF2 INFO chunks of the 14 source banks
  - repo licences and dates (GitHub, Codeberg and npm APIs)
  - Salamander's licence (archive.org metadata)
  - VCSL CC0
  - Unlicense for uzu-drumkit
  - CC0 for AKWF-FREE
  - CC BY‑SA statements for mrid
  - EULA clauses: Apple and Image-Line verbatim from the documents; NI and Ableton via the WebFetch extractor
  - DecentSampler attribute list
  - feature claims for ConvertWithMoss, SpessaSynth, js-synthesizer, smplr, Polyphone and Tone.js, from their own docs or code
- **Inferred [I]:**
  - sfumato cannot decode SF3, because it reads raw `int16`
  - the LK_AcousticSteel authorship
  - the pipeline design in §7.4
- **Could not verify [U]:**
  - the Musical-Artifacts description of Chaos V20 (HTTP 403)
  - source code of the webaudiofont SF2→JS converter
  - the exact current GeneralUser GS licence wording (2.x), left to the item 6 fork
  - whether Ogg decodes in Tauri's macOS WKWebView
  - the exact NI and Ableton wording beyond the WebFetch extraction
- **The search budget was exhausted mid-task.** After that I used only targeted fetches, which is why some provenance (Aspirin's sample origins, tidal-drum-machines' sources) is unresolved.

## References

1. Codeberg API, uzu/strudel: https://codeberg.org/api/v1/repos/uzu/strudel. Commit list: https://codeberg.org/api/v1/repos/uzu/strudel/commits?sha=main
2. GitHub API, tidalcycles/strudel: https://api.github.com/repos/tidalcycles/strudel. Repo: https://github.com/tidalcycles/strudel
3. Strudel LICENSE and README at the pinned commit: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/LICENSE ; …/README.md
4. npm superdough: https://registry.npmjs.org/superdough
5. `packages/soundfonts/package.json`: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/packages/soundfonts/package.json
6. npm @strudel/sampler: https://registry.npmjs.org/@strudel/sampler
7. prebake: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/website/src/repl/prebake.mjs. CDN maps: https://strudel.b-cdn.net/piano.json , /vcsl.json , /tidal-drum-machines.json , /tidal-drum-machines-alias.json , /uzu-drumkit.json , /uzu-wavetables.json , /mridangam.json
8. Salamander Grand Piano V3 metadata: https://archive.org/metadata/SalamanderGrandPianoV3 ; https://archive.org/details/SalamanderGrandPianoV3 ; dough-samples README: https://github.com/felixroos/dough-samples
9. VCSL: https://github.com/sgossner/VCSL (README, LICENSE)
10. tidal-drum-machines: https://github.com/geikha/tidal-drum-machines ; Strudel PR #237: https://github.com/tidalcycles/strudel/pull/237 ; thread: https://uzu.lurk.org/t/a-huge-drum-machine-library-for-tidal-72-drum-machines/3408
11. uzu-drumkit: https://github.com/tidalcycles/uzu-drumkit (LICENSE = Unlicense)
12. uzu-wavetables: https://github.com/tidalcycles/uzu-wavetables ; AKWF-FREE: https://github.com/KristofferKarlAxelEkstrand/AKWF-FREE (CC0-1.0)
13. yaxu/mrid: https://github.com/yaxu/mrid
14. Dirt-Samples: https://github.com/tidalcycles/Dirt-Samples ; issue #20: https://github.com/tidalcycles/Dirt-Samples/issues/20 ; yaxu on provenance: https://uzu.lurk.org/t/re-distribute-tidalcycles-dirt-samples/5547 ; Clean-Samples: https://github.com/tidalcycles/Clean-Samples
15. superdough synth/zzfx/noise: https://codeberg.org/uzu/strudel/src/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/packages/superdough/
16. fontloader.mjs: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/packages/soundfonts/fontloader.mjs
17. gm.mjs: https://codeberg.org/uzu/strudel/raw/commit/0a6d61e14a37ad6f3c687c4b0397c8fbf57f37ca/packages/soundfonts/gm.mjs ; preset host: https://felixroos.github.io/webaudiofontdata/sound/ ; https://github.com/felixroos/webaudiofontdata
18. Source SF2s: https://github.com/surikov/webaudiofontdata/tree/master/sf2 (raw: https://raw.githubusercontent.com/surikov/webaudiofontdata/master/sf2/<file>)
19. webaudiofont README and LICENSE.md: https://github.com/surikov/webaudiofont
20. webaudiofontdata issue #1 "Clarify sounds license": https://github.com/surikov/webaudiofontdata/issues/1
21. FluidR3Mono licence (MuseScore v3.6.2): https://raw.githubusercontent.com/musescore/MuseScore/v3.6.2/share/sound/FluidR3Mono_License.md
22. Polyphone soundfont DB, Chaos bank 2.0: https://www.polyphone.io/en/soundfonts/instrument-sets/53-chaos-bank-2-0
23. sampler.mjs / util.mjs / superdough.mjs / helpers.mjs at the pinned commit (packages/superdough/); docs: website/src/pages/learn/samples.mdx (also https://strudel.cc/learn/samples/)
24. Technical manual, sounds: website/src/pages/technical-manual/sounds.mdx
25. Tauri file loader: website/src/repl/files.mjs
26. idbutils.mjs and components/panel/ImportSoundsButton.jsx (website/src/repl/)
27. @strudel/sampler source: packages/sampler/sample-server.mjs
28. sfumato: https://codeberg.org/froos/sfumato (README, src/index.ts, package.json); Strudel wrapper packages/soundfonts/sfumato.mjs
29. DecentSampler developer guide, groups and samples: https://decentsampler-developers-guide.readthedocs.io/en/latest/the-groups-element.html
30. ConvertWithMoss docs: https://github.com/git-moss/ConvertWithMoss/blob/main/documentation/README.md and README-FORMATS.md ; LICENSE (LGPL-3.0)
31. Native Instruments EULA: https://www.native-instruments.com/en/company/legal/eula/
32. Ableton EULA: https://www.ableton.com/en/eula/
33. Apple GarageBand SLA: https://www.apple.com/legal/sla/docs/GarageBand.pdf
34. Apple Logic Pro X SLA: https://www.apple.com/legal/sla/docs/LogicPro.pdf
35. Image-Line Software EULA: https://www.image-line.com/image-line-software-eula
36. spessasynth_core: https://github.com/spessasus/spessasynth_core ; spessasynth_lib: https://github.com/spessasus/spessasynth_lib
37. js-synthesizer: https://github.com/jet2jet/js-synthesizer
38. soundfont2: https://github.com/Mrtenz/soundfont2 ; soundfont2-esm: https://codeberg.org/froos/soundfont2-esm
39. Polyphone: https://github.com/davy7125/polyphone ; CLI: https://www.polyphone.io/en/documentation/manual/annexes/command-line
40. MuseScore sftools: https://github.com/musescore/sftools
41. @sfz-tools/core: https://github.com/sfzlab/sfz-tools-core ; https://registry.npmjs.org/@sfz-tools/core
42. sfz-web-player: https://github.com/sfzlab/sfz-web-player
43. sfizz: https://github.com/sfztools/sfizz ; sfizz-webaudio: https://github.com/sfztools/sfizz-webaudio
44. smplr: https://github.com/danigb/smplr ; https://registry.npmjs.org/smplr
45. Tone.js Sampler: https://github.com/Tonejs/Tone.js/blob/dev/Tone/instrument/Sampler.ts
46. midi-js-soundfonts: https://github.com/gleitz/midi-js-soundfonts
47. ilesinge gist: https://gist.github.com/ilesinge/a3782e7b918f26833f17cc5dbf2bf755 ; https://github.com/apostolos-geyer/StrudelSoundbanks
