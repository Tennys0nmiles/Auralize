# 06: Prior art for voice and mic input to music (products, open source, live coding, patents)

**Researched:** 2026-10-05, for Auralize (record-then-convert, mic to **Strudel** code; Replicate and Perform modes).

**Method:**
- WebSearch, until the session's search budget ran out partway through.
- WebFetch of product pages, manuals, reviews, arXiv and Google Patents.
- GitHub REST API: about 75 repository searches, a few issue and code searches, and metadata/README reads.
- Codeberg API (uzu/strudel issues).
- The Discourse JSON API of the TidalCycles forum, which has moved from club.tidalcycles.org to **uzu.lurk.org**.
- The Zenodo API (ICLC papers and datasets), the NIME bibliography BibTeX (all 2001–2026 paper proceedings, grepped), and the arXiv API.

**Evidence labels:**
- **[V]** = verified this session from a fetched primary or near-primary source, such as a product page, manual, README, API metadata, abstract or patent page.
- **[S]** = from a search-result snippet or a secondary write-up only; treat as likely but unconfirmed.
- **[R]** = my recollection; not re-verified this session.

Star counts, licences and dates for GitHub repos come from the GitHub API on 2026-10-05 [V].

---

## 0. Headline findings

1. **The claim "nothing turns mic input into Strudel" is FALSE as of 2026-10-05.** At least **8 public repos** record from the mic and emit Strudel code. Another **5** turn audio files or songs into Strudel. Most were created in 2026.
   - All of them are tiny (0–12 stars), and five of the eight have no licence.
   - All are **melody-only**: monophonic pitch tracking feeding `note("…")` mini-notation.
   - **None** turns beatboxing into Strudel drum patterns.
   - **None** replicates timbre (synth parameters, envelopes or effects) in Strudel.
   - None is a desktop app with a timeline where the code is the source of truth, using local CPU inference.

   The closest:
   - [PhilippMatthes/strudel-tuner](https://github.com/PhilippMatthes/strudel-tuner) (AGPL-3.0)
   - [beejsbj/melograph](https://github.com/beejsbj/melograph) (GPL-3.0)
   - [rishikeshl0510/audio-to-strudel](https://github.com/rishikeshl0510/audio-to-strudel) (no licence)
   - [tponscr-debug/struday](https://github.com/tponscr-debug/struday) (no licence)
   - [kimmietryingtocode/strudel_translator](https://github.com/kimmietryingtocode/strudel_translator) (no licence)
   - [UberMayinch/mujic](https://github.com/UberMayinch/mujic) (AGPL-3.0)

   See §2.1.
2. **The most important research prior art is [Decomposer](https://arxiv.org/abs/2607.01849)** (Kim, Gandhi, Chung, Neubig, Donahue; July 2026). It does **MIDI→Strudel "decompilation"**: SFT on a synthetic Strudel/MIDI corpus, then RL that rewards both reconstruction faithfulness and code readability. On real-world MIDI it scores onset-F1 **0.60 vs 0.27 for GPT-5.5** [V].
   - **Code** is Apache-2.0 ([elianakim/Decomposer](https://github.com/elianakim/Decomposer)) [V].
   - **Model** is Apache-2.0 ([haiyewon/Decomposer-Qwen3-8B](https://huggingface.co/haiyewon/Decomposer-Qwen3-8B)) [V].
   - **Dataset** is CC-BY-4.0 ([Strudel-Synth](https://huggingface.co/datasets/haiyewon/Strudel-Synth), 21,174 pairs) [V].
   - The paper names audio→code (adding transcription in front) as **future work** and leaves **timbre** out of scope [V]. That is exactly the Auralize gap.
3. **Perform mode (beatbox or hum → instrument) is crowded on the MIDI side** but has no code-output product:
   - Real time: Dubler 2, DubBox, Bace, imitone.
   - Offline: Ableton Convert to MIDI, Logic Flex Pitch, Melodyne, BandLab, Sing2Notes.
   - Open source: Beatrice and many hobby apps.
4. **Replicate mode (recording → synth patch) has only engine-specific prior art:**
   - Synplant 2 Genopatch, an analysis-by-synthesis search over its own FM engine.
   - Syntheon (Vital), research sound-matching (Massive, Dexed, Surge), and Krotos Reformer (sample retrieval, not synthesis).
   - Nothing targets Strudel/superdough parameters.
5. **The live-coding community uses the mic as a *sound source*** (Tidal `sound "in"`, tidal-looper; Strudel issue #610 "audio input", open since 2023), **not as a code generator**. Core maintainers are openly sceptical of LLM-generated code and of AI in live coding (§3). This matters for positioning.
6. **Patents worth knowing:**
   - **Bace Technologies [US11978473B1](https://patents.google.com/patent/US11978473B1/en)**: CNN classification of a user's vocal percussion. Active, expires 2042 [V].
   - **ByteDance/Lemon [WO2023172194A2](https://patents.google.com/patent/WO2023172194A2/en)**: beatboxing transcription to MIDI.
   - **SoundHound [US8473283B2](https://patents.google.com/patent/US8473283B2/en)**: hum/sing transcription pitch selection. Active to 2032 [V].
   - **Meta [EP4328900A1](https://patents.google.com/patent/EP4328900A1/en)**: generative music from human audio. Pending.
   - No Vochlea patents were found.

---

## 1. Commercial products

### 1.1 Real-time voice→MIDI controllers (beatbox, hum, sing)

| Product | Input | Output | Live / offline | Training / calibration | Accuracy & reviews | Price & platform | Public tech details | UX lessons |
|---|---|---|---|---|---|---|---|---|
| **Vochlea Dubler 2** ([product](https://vochlea.com/products/dubler2)) | Beatbox triggers; sung, hummed or whistled pitch; vowels (aa/oo/ee) and envelope as CCs [V] | MIDI notes, chords (melody plus chord on two channels), pitch bend (IntelliBend/TruBend), CC [V] | Live, low latency; MIDI Capture plugin [V] | Triggers: up to **8 pads**; "repeat each trigger sound up to 12 times" (≈15 s for 3 sounds). Mic calibration takes under a minute with third-party mics; none needed with Vochlea's mic [V: [MusicTech](https://musictech.com/reviews/software-instruments/vochlea-dubler-2-review/), [SoS](https://www.soundonsound.com/reviews/vochlea-dubler-2)] | MusicTech 8/10:<br>• beatbox "unparalleled"<br>• **double triggers**, worse past ~3 triggers<br>• "Virtually all MIDI that Dubler 2 spits out requires editing"<br>• pitch mode suits skilled singers [V]<br><br>Latency reportedly roughly doubles on third-party mics vs Vochlea's USB mic [S] | Now **$99** (was $249 at review time); Studio Kit $120 with mic and Live Lite. macOS and Windows [V: [vochlea.com](https://vochlea.com/)] | Site says "AI powered"; no papers or patents found (§4) | • Per-user few-shot training<br>• Key detection ("Sing in notes"), scale locking<br>• A **"stickiness"** knob that trades timing against pitch stability<br>• Expect a correction pass after capture |
| **Vochlea DubBox** ([SoS news](https://www.soundonsound.com/news/vochlea-announce-dubbox)) | Beatbox | Drum loop as audio or MIDI, plus stems (input, sample track, mix) [V] | Live triggering, then quantise and export (record-then-convert flavour) [V] | Train up to **8 vocal sounds per project**, mapped to samples [V] | Announced 25 Jul 2026; no reviews found | $69 at launch, now $59 on vochlea.com; desktop standalone, Win/macOS [V] | **"Voice warping"**: exports the quantised take as time-stretched *vocal audio*, not just re-triggers [V]. Auto BPM from free takes; 20-take history with overdub [V] | • Free-tempo capture, then auto-BPM, then quantise with "feel" preserved<br>• Keep the voice itself as an option<br>• Take history |
| **Bace** (Bace Technologies; [KVR](https://www.kvraudio.com/product/bace-by-bace-technologies)) | Beatbox | MIDI (4 drum tracks: kick, snare, hat, perc) [V] | Live (AU/VST3/standalone) [V] | ML "trained to identify your voice" [V] | None found | $79 intro ($99 list); macOS and Windows; v1.2.2 [V] | Claims "patented technology": **US11978473B1** (§4) [V] | Fewer classes keep it learnable |
| **imitone** ([site](https://imitone.com/), [manual](https://imitone.com/manual/)) | Sung, hummed or whistled pitch (monophonic) [V] | MIDI notes, bend, CC1 vibrato, CC11 or velocity [V] | Live; "<30 ms" in the low tenor range, a few ms for whistling [V] | No training. Gate slider, auto-adjust, and range presets: Voice B2–C6, Whistle C5–F7, Full [V] | None found; still in beta, no trial [V] | Beta: $29 / $59 (VST) / $99 Studio; Win/macOS [V] | "Resonator" technology (MIDI.org calls it "self-attuning resonators") [S: [midi.org](https://midi.org/midi-partner/imitone)] | • Range presets cut octave errors<br>• Several note-following modes (lock, hold, sweep, legato, bend, exact) |
| **HumBeatz** (AmpTrack; [KVR](https://www.kvraudio.com/product/humbeatz-by-amptrack-technologies)) | Hum or whistle ("Hum"), beatbox ("Beatz") | Playback through 30+ built-in instruments and kits [V] | Record into a 4-track looper, then detect [V] | A "Teach" page trains your beatbox sounds [V] | App-store rating 2.77/5 [S]; "accurate for beats, not so much for melodies" ([Loopy Pro forum](https://forum.loopypro.com/discussion/25837/did-anybody-try-humbeatz-already)) [S] | $6.99, iOS/Android, v1.3 (2018 era) [V] | none | The direct Auralize Perform-mode analogue on mobile. Its weak melody results show pitch is harder than rhythm for amateurs |
| **Humtap** | Hum plus tap | Generated songs | Offline | none | n/a | Was a free iOS app; reportedly ceased operating in 2021 [S: [aiapps](https://www.aiapps.com/blog/humtap-in-2025-create-music-with-ai-like-never-before/), weak] | none | Hum-to-full-song apps tend to churn |

### 1.2 DAW and desktop audio→MIDI (offline: record, then convert)

| Product | Input & what it does | Output | Calibration | Accuracy / notes | Price & platform | Tech details | UX lessons |
|---|---|---|---|---|---|---|---|
| **Ableton Live 12: Convert Drums / Melody / Harmony to New MIDI Track** ([manual](https://www.ableton.com/en/manual/converting-audio-to-midi/)) | Drums: "extracts the rhythms from unpitched, percussive audio"; "attempts to identify **kick, snare and hihat**"; "works well with recorded breakbeats, but also with your own recordings such as **beatboxing or tapping on a surface**." Melody: monophonic, "singing, whistling". Harmony: polyphonic [V] | A MIDI clip feeding a preloaded Drum Rack or instrument [V] | None. You can **adjust transient markers before converting** to steer note placement [V] | Manual advises clear attacks and lossless input [V] | Available in Standard and Suite [R] | No details published | The only mainstream DAW that names beatboxing. Three classes plus editable transients is the minimum viable "Perform drums" |
| **Logic Pro: Flex Pitch → "Create MIDI Track from Flex Pitch Data"** ([Apple](https://support.apple.com/guide/logicpro/create-midi-from-audio-recordings-lgcpe2fd1b83/mac)) | Monophonic audio (vocals etc.) [S] | MIDI region; **slides become separate notes, not pitch bend** [S: [macProVideo](https://www.macprovideo.com/article/audio-software/converting-that-audio-melody-to-midi-in-logic-pro-x)] | Correct the Flex Pitch blobs first | n/a | Logic Pro 12 is $199.99, macOS (Jan 2026) [V: [Synthtopia](https://www.synthtopia.com/content/2026/01/30/apple-logic-pro-12-mainstage-4-now-available-heres-whats-new/)] | none | Edit the analysis (blobs) *before* committing to symbols |
| **Logic Pro: Drum Replacement/Doubling** ([Apple](https://support.apple.com/guide/logicpro/replace-or-double-drum-sounds-lgcpc6df7141/mac)) | Transient detection with a relative threshold → trigger notes → Drum Machine Designer or Sampler [S] | MIDI and samples | Threshold slider [S] | Run per drum (kick, snare, tom); no classifier [R] | — | — | A threshold slider is a usable UI for onset sensitivity |
| **Logic Pro 12: Synth Player and Chord ID** | Chord ID turns "any audio or MIDI recording" into chord events that Session Players follow [S: [MusicRadar](https://www.musicradar.com/music-tech/apple-expands-logic-pros-ai-features-with-a-synth-player-and-a-personal-music-theory-expert-that-can-generate-chord-progressions-from-any-audio-or-midi-recording-that-you-play-it); V: Synthtopia] | Chords, plus generated keys and bass parts | — | — | Included in Logic Pro 12 | — | A hummed line could drive harmony too |
| **Celemony Melodyne 5** ([editions](https://www.celemony.com/en/melodyne/melodyne-5-editions)) | Melodic (with sibilant detection), Percussive, **Percussive Pitched**, Universal, Polyphonic algorithms [S] | Edited audio; MIDI export [S] | none | Industry reference for pitch editing | Essential up to Studio; Editor $399, Studio $699 [S] | DNA patents [R] | "Blob" editing of notes is the gold-standard correction UI |
| **FL Studio NewTone** ([manual](https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/plugins/Newtone.htm)) | Monophonic pitch detection and correction | "Send to piano roll" or "Save as MIDI" [V] | Fix splits before export [S] | — | All Plugins Edition or bought separately [V]; FL 21.2+ adds AI stem separation (Producer+) [S] | — | — |
| **BandLab Audio-to-MIDI** (formerly "Voice-to-MIDI"; [help](https://help.bandlab.com/hc/en-us/articles/37575596722329-Converting-Audio-to-MIDI)) | Hum or sing in Studio; switch between "Instrument" and "Drums" [S] | MIDI track and 436 instruments [S] | none | — | Membership feature; web and mobile [S] | — | A one-tap convert on a recorded track is the mainstream expectation |
| **Samplab 2** ([site](https://samplab.net/)) | Polyphonic audio, drums, stems | Editable notes, MIDI, chords; a "Resynthesizer" in the top tier [S] | — | — | Free basic tier; $7.99–9.99/month [S] | — | — |
| **Klangio Sing2Notes** ([site](https://sing2notes.klang.io/)) | Sung vocals and files | Sheet music, MIDI, MusicXML [S] | — | Klangio admits it "won't detect 100% of the played notes"; mixed user reviews [S] | From ~$6.25–9.99/month [S] | Klangio published DTMST (AES) with code ([Klangio/dtmst](https://github.com/Klangio/dtmst), Apache-2.0) [V] | — |
| **ScoreCloud** ([site](https://scorecloud.com/)) | Sing, whistle, hum or play | Notation and MIDI [S] | — | — | Free / $4.99 / $10.99 / $19.99 per month [S] | — | — |
| **AnthemScore** ([Lunaverus](https://lunaverus.com/)) | Polyphonic files | Sheet music, MIDI, MusicXML [S] | — | — | $29 / $39 / $99 perpetual; Win/Mac/Linux [S] | NN-based | — |
| **NeuralNote** (open source, but product-grade; see §2.5) | Any audio, record or drop | MIDI (drag and drop) [V] | — | v2 switches to the MuScriptor transformer [V] | Free; VST3/AU/standalone [V] | Weights are **CC BY-NC 4.0** [V] | Record inside the plugin, then transcribe in the background and audition while it decodes [V] |

### 1.3 Audio → synth patch, sound design, and SFX "performance"

| Product | What it does | Output | Live / offline | Tech details | Price & platform | UX lessons |
|---|---|---|---|---|---|---|
| **Sonic Charge Synplant 2: Genopatch** ([site](https://soniccharge.com/synplant)) | Crafts **synth patches from audio recordings** [V] | A native Synplant patch; the sample is not played back [S] | Offline search, runs locally, no internet [V] | Manual: "making educated guesses about optimal synth settings, **listening to the outcomes, and iteratively refining** them" [V: [Synthtopia](https://www.synthtopia.com/content/2023/10/04/synplant-2-lets-you-create-synth-patches-from-samples-using-artificial-intelligence/)]. Trained neural nets plus FM engine [S]. Analyses at most ~2 s of source [S]; non-deterministic [S] | $149 ($50 upgrade); macOS/Windows plugin and standalone [V] | **This is the Replicate-mode template**: neural initial guess, then a render-compare-refine loop. The UI grows "strands" as matches improve, so search progress is visible. Many variants per run, framed as "precision and unpredictability" [V] |
| **Krotos Reformer Pro** ([overview](https://www.krotosaudio.com/reformer-pro-overview/)) | Performs SFX libraries from "any live signal or recorded audio file", e.g. vocalising into a mic [V] | Audio, granular/sample-based [S] | Real time [V] | Analyses input "frequency, amplitude and length" to select and edit library SFX [S: [MusicTech](https://musictech.com/reviews/krotos-reformer-pro-review/)]. X-Y pad, 4 voices [V]. Custom libraries in Pro [S] | — | Retrieval plus envelope-following, not synthesis. A cheap route to vocal "sound gestures" through sample libraries |
| **Krotos Dehumaniser 2** ([page](https://www.krotosaudio.com/dehumaniser2/)) | Voice → creature, monster or robot | Processed audio | Real time | Modular node chain: pitch, granular, vocoder, ring mod, spectral, convolution… [V] | $399; AAX/VST/VST3/AU [V] | — |
| **Krotos Studio / Studio Pro** | Preset-based SFX performance; AI ambience from text or image; "instant ambience/music rendering" (Aug 2025) [S: [postPerspective](https://postperspective.com/ai-powered-krotos-studio-pro-instant-ambience-rendering-more/), [MusicTech](https://musictech.com/news/gear/krotos-ai-image-to-sound/)] | Audio | — | — | Subscription | — |

### 1.4 Timbre transfer (audio → audio, keeps pitch and loudness)

| Product | Notes | Licence / price | Relevance |
|---|---|---|---|
| **Magenta Tone Transfer → DDSP-VST** ([blog](https://magenta.tensorflow.org/ddsp-vst-blog)) | Extracts f0 and loudness, then a DDSP decoder resynthesises a trained instrument (sax, flute, violin, trumpet…). Train your own with about 10 minutes of data [S] | Free. [magenta/ddsp-vst](https://github.com/magenta/ddsp-vst) is Apache-2.0 but **archived** (last push 2023-08) [V]. [magenta/ddsp](https://github.com/magenta/ddsp) is Apache-2.0 and active [V] | DDSP is interpretable (harmonic plus noise), so its controls map onto synth parameters. Good inspiration for a "voice colour" → filtered-oscillator mapping |
| **Neutone FX / Neutone Gen** ([models](https://neutone.ai/fx/models)) | Free host plugin for real-time models (RAVE etc.), runs on CPU in a DAW [S] | SDK is LGPL-2.1 [V]; **RAVE is CC BY-NC 4.0** [V: LICENSE] | Research-only for Auralize. Audio-to-audio, not code |
| **DataMind Combobulator** ([page](https://datamindaudio.ai/combobulator/)) | Neural style transfer with consensually trained "Artist Brains"; 50% revenue share to artists [S] | $99–149 [S] | Audio-to-audio; not code |
| **SoundID VoiceAI** (Sonarworks) | Voice-to-voice and **voice-to-instrument** resynthesis keeping timing and dynamics [S: [Sonarworks blog](https://www.sonarworks.com/blog/learn/best-ai-vocal-tools-2025)] | Commercial | Shows "sing it, get instrument audio" is a mainstream plugin category |

### 1.5 Generative audio from voice (sketch → sound/music)

| Product / research | What the voice controls | Status | Relevance |
|---|---|---|---|
| **Adobe Sketch2Sound** ([arXiv 2412.08550](https://arxiv.org/abs/2412.08550)) | Time-varying **loudness, brightness and pitch** from a vocal imitation, plus a text prompt. Latent DiT; one linear layer per control; ~40k fine-tuning steps. **Random median filtering** of controls during training lets sketchy imitations work [V] | Research (Adobe and Northwestern) [V] | Idea to borrow: extract coarse control curves from the voice (loudness, centroid, f0) and use them as Strudel automation, with smoothing to match the imitation's precision |
| **Adobe Firefly: Generate Sound Effects "voice to sound effects"** ([Adobe blog, Jul 2025](https://blog.adobe.com/en/publish/2025/07/17/firefly-adds-new-video-capabilities-industry-leading-ai-models-generate-sound-effects-feature)) | Your recorded voice sets **timing and intensity**; text sets *what* the sound is [S] | Beta, commercial, cloud [S] | The same two-channel design as Perform mode: voice gives the gesture, a preset or text gives the identity |
| **Adobe Project Music GenAI Control** ([TechCrunch](https://techcrunch.com/2024/02/28/adobe-reveals-a-genai-tool-for-music/)) | Text plus a **reference melody** | Research preview, Feb 2024; not released [S] | — |
| **Suno** ([release notes](https://suno.com/release-notes)) | Audio input (record or upload, 6–60 s, Jun 2024); Covers (Sep 2024); attach Voice Memos (Jun 2026); Studio 2.0 DAW (Aug 2026); "Improved MIDI transcription" (Sep 2026) [V] | Commercial, cloud | Hum → full song is commodity now. Suno also does audio→MIDI transcription inside its DAW [V] |
| **Udio** | Audio upload and extend | **All downloads, including stems, disabled since 30 Oct 2025** after the UMG settlement [S: [Techloy](https://www.techloy.com/udio-stops-ai-music-downloads-after-umg-settlement-raising-new-concerns-for-creators/)] | Shows the legal risk of cloud generative audio; a local symbolic/code output avoids it |
| **Stability Stable Audio 2.5** ([Stability](https://stability.ai/news-updates/stability-ai-introduces-stable-audio-25-the-first-audio-model-built-for-enterprise-sound-production-at-scale)) | Audio-to-audio (≥6 s; e.g. a hummed melody) with a strength knob; inpainting [S: [ComfyUI docs](https://docs.comfy.org/tutorials/partner-nodes/stability-ai/stable-audio)] | Enterprise API (Sep 2025) [S] | — |
| **ElevenLabs** | No voice-imitation→SFX feature found. Text-to-SFX; Eleven Music "Audio Reference" (~30 s style guide, "does not copy"); Voice Changer (speech-to-speech) [S: [docs](https://elevenlabs.io/docs/overview/capabilities/music)] | Commercial | Not prior art for mic→music structure |
| **MIT CSAIL "Sketching With Your Voice"** ([MIT News](https://news.mit.edu/2025/teaching-ai-communicate-sounds-humans-do-0109); [arXiv 2409.13507](https://arxiv.org/abs/2409.13507)) | Vocal-tract model generates human-like imitations; "can also be run in reverse to guess real-world sounds from human vocal imitations" [V] | SIGGRAPH Asia 2024 [V] | Theory for "what sound was the user imitating" |
| **TRIA "The Rhythm In Anything"** ([arXiv 2509.15625](https://arxiv.org/abs/2509.15625)) | A tapping or **beatbox** prompt plus a drum-timbre prompt → drum audio. Masked transformer, <10 h of training data, zero-shot [V] | Research (Northwestern/Adobe, Sep 2025) [V] | The audio-domain twin of Perform mode for drums |

### 1.6 Query by humming

- **Google Hum to Search** (Oct 2020) [S: [Google AI Blog](https://ai.googleblog.com/2020/11/the-machine-learning-behind-hum-to.html)]:
  - Learns **melody embeddings** directly from spectrograms, so hums match polyphonic recordings with no MIDI step.
  - Trains on hummed/recorded pairs, augmented with synthetic hums rendered from SPICE pitch tracks.
  - Lesson: when the goal is *retrieval* (e.g. picking a preset or sample), embedding similarity beats transcription.
- **SoundHound/Midomi** (sing or hum to search): see patent US8473283B2 in §4 [R/V].

### 1.7 2024–2026 newcomers (hum, voice or beatbox → music)

| Product | Claim | Source |
|---|---|---|
| **Vochlea DubBox** (Jul 2026) | Beatbox → drum loop | §1.1 [V] |
| **Veena** (browser DAW) | "hum, sing or beatbox an idea and Veena turns it into an instrument part you can then edit note by note"; Pro $20/month | [Veena's own blog](https://www.veena.studio/blog/best-ai-melody-generator) [V, self-published] |
| **HumTrack: Hum to MIDI DAW** (Android) | Hum → MIDI, chords, multitrack session | [Google Play](https://play.google.com/store/apps/details?id=com.humtrack.app) [S] |
| **Voice2MIDI: AI Voice to MIDI** (Android) | Offline AI: sing, hum or whistle → MIDI | [Google Play](https://play.google.com/store/apps/details?id=com.audio.voice2midi) [S] |
| **MWM HumToSong**, **Melolab hum-to-song**, **Humming to Music Maker** | Hum → produced song | [mwm.ai](https://mwm.ai/apps/humtosong/6755473455), [melolab.ai](https://melolab.ai/hum-to-song) [S] |
| **TemPolor Melo-D** (CES 2026, AI guitar) | "hum an idea and Melo-D generates a guitar melody in seconds" | [MIDI.org](https://midi.org/ces-2026-midi-gear-to-watch-and-the-accessibility-tech-that-can-change-how-we-make-music) [V] |
| **DAWZY** (open source, Dec 2025) | Text, voice or **hum** requests → reversible REAPER actions via LLM code generation and MCP tools | [arXiv 2512.03289](https://arxiv.org/abs/2512.03289) [V] |
| **Mambo / large-mambo-model** (Jun 2026) | One utterance mixing speech and hum → intent plus notes → REAPER. Reports an audio-LLM (`gpt-audio-1.5`) hum reconstruction **F1 ≈ 0.48** vs a specialist pitch tracker | [GitHub](https://github.com/ufukkaraca/large-mambo-model) [V] |

---

## 2. Open source

All rows below were checked via the GitHub API (stars / licence / last push), README, and in key cases the code.

### 2.1 Mic or audio → **Strudel** (this is what overturns the claim)

| Repo | ★ | Licence | Created → last push | Lang | Input → output | Quality | Reusable? |
|---|---|---|---|---|---|---|---|
| [PhilippMatthes/strudel-tuner](https://github.com/PhilippMatthes/strudel-tuner) ([demo](https://philippmatthes.github.io/strudel-tuner/)) | 0 | **AGPL-3.0** | 2026-09-06 → 2026-09-06 | JS | **Mic hum** → `pitchy` (MPM) frames → notes (median MIDI per group, 0.7-semitone split) → grid by BPM and subdivision → optional key/scale snap → mini-notation, "plucked" (one note per step) or "held" (`note@N` with `.clip()`) → embedded `@strudel/repl`. Input presets "Good singer / Balanced / Relaxed / Custom" (settings are shared through the URL); output presets Piano / Electro (Dirt-Samples moog) / Pad | Small, clean, pure-function transcription module ([transcribe.js](https://github.com/PhilippMatthes/strudel-tuner/blob/main/src/transcribe.js) ≈6 kB). Naive: user-supplied BPM, no tempo estimation, no loop detection | **Yes** (AGPL-3.0). Good reference for presets and UI; the algorithm is easy to beat |
| [beejsbj/melograph](https://github.com/beejsbj/melograph) ([app](https://melograph-swart.vercel.app)) | 0 | **GPL-3.0** | 2026-08-30 → 2026-09-02 | TS + Py | Mic or file (≤45 s) → **Praat autocorrelation** (server function, or local CLI) with optional pYIN; live Pitchy MPM preview in a worklet → contour repair, phrase/take splitting at ~0.65 s silence → note events → Strudel code (`$TAKE_n` per take) | The most rigorous of the group. Has a [pilot benchmark](https://github.com/beejsbj/melograph/blob/main/docs/pilot-benchmark.md) (Praat 0.69 s for a 31.7 s hum on an i7-6700HQ; aubio YINFFT 0.21 s; tracker disagreement 30 cents median) and keeps every take | **Yes** (GPL-3 can be combined into an AGPL-3 work). Ideas to reuse: take separation, keeping the source beside derived output, "human listening is the acceptance test" |
| [rishikeshl0510/audio-to-strudel](https://github.com/rishikeshl0510/audio-to-strudel) | 0 | none | 2026-04-12 | JS | **Mic**, file or YouTube → pitchy plus energy-flux onsets → **several pattern variants** (basic, lead, arp, chord stack, pad); steps per cycle; `!` collapse; optional Gemini "enhancement"; embedded REPL | Hobby quality | No (no licence). UX idea: output variants |
| [tponscr-debug/struday](https://github.com/tponscr-debug/struday) | 0 | none | 2026-04-02 | TS | **Mic** → pitchy at energy-ratio onsets → quantise to BPM grid → `note("c4 e4 g4")`; mic looper → sample; Claude Haiku chat edits; MIDI knobs | Crude: one pitch frame per onset, no durations | No |
| [kimmietryingtocode/strudel_translator](https://github.com/kimmietryingtocode/strudel_translator) ("strudel-listen") | 0 | none | 2026-07-24 | Py | Song, or `record -d 12` **mic** → tempo, key and sections (optional mir-aidj/all-in-one) → stems → chords, bass, drums and melody → Strudel arrangement with `--style` presets | Song-oriented "cover" generator | No |
| [moose-lab/vibe-producing](https://github.com/moose-lab/vibe-producing) | 1 | none | 2026-04 | TS | **Hum** → YIN → notes plus BPM → Claude writes a Strudel loop plus lyrics; your hum is layered back in as a vocal | Prototype | No |
| [UberMayinch/mujic](https://github.com/UberMayinch/mujic) | 0 | **AGPL-3.0** | 2026-10-04 | TS | Voice *commands* → edit ops → JSON doc → generated Strudel (`arrange(...)`). "🎤 hum in" (notes), "🎙 sing" (take registered as a **Strudel sample**), "tap-in" | Thoughtful architecture (one canonical document, generated code, takes kept beside notes). Very new | **Yes** (AGPL). Its [LANDSCAPE.md](https://github.com/UberMayinch/mujic/blob/main/docs/LANDSCAPE.md) is a useful competitor survey |
| [VoloBuilds/toaster](https://github.com/VoloBuilds/toaster) | 12 | **AGPL-3.0** | 2025-10 → 2026-01 | TS | AI Strudel app with an **experimental `MelodyInput`** (mic → pitch detection → notation fed to the editor) | Experimental | Yes (AGPL) |
| *File or song only (no mic):* [yksanjo/audio2strudel](https://github.com/yksanjo/audio2strudel) | 3 | MIT | 2025-11 → 2026-06 | TS | Audio file → autocorrelation pitch → `note(...).sound("piano")` plus chords. Uses `*0.5` and `*2` as "durations", which in mini-notation means repetition (should be `@`) | Low | Yes, but not worth it |
| [ryan-aday/strudel_converter](https://github.com/ryan-aday/strudel_converter) | 1 | none | 2025-12 | Py | Video or song → librosa plus Spleeter → Strudel scaffold (808 grid, bass, lead, `arrange`) | Low | No |
| [dygy/MIDI-grep](https://github.com/dygy/MIDI-grep) | 2 | none | 2026-02 → 06 | Py | Audio or YouTube → Demucs → Basic Pitch plus drum detection → Strudel. CLAP genre detection. **"AI-driven audio rendering"**: renders the code, compares it to the original (spectral, dynamics, timbre) and **optimises effect parameters by similarity score** | Ambitious | No licence. But it is the closest OSS analogue to a **Replicate-mode render-compare loop** |
| [szymonmadej/spotify-to-strudel](https://github.com/szymonmadej/spotify-to-strudel) | 0 | none | 2026-09 | Py | Spotify API *features* (tempo, key, energy) → generic Strudel. Not audio analysis | Low | No |
| [SleepyLGod/oh-my-score](https://github.com/SleepyLGod/oh-my-score) | 20 | MPL-2.0 | 2022 → 2026-10 | JS | Audio → MIDI (piano-onnx or basic-pitch, side by side) plus a "Strudel-inspired code→MIDI" sketch pad (the reverse direction) | Solid local-first tool | MPL-2.0 (file-level copyleft, fine) |
| [Coriou/strasbeat](https://github.com/Coriou/strasbeat) | 2 | AGPL-3.0 | 2026-04 → 08 | JS | Strudel IDE with MIDI capture; **planned** "Import from audio" via an `audiomid` sidecar ([design doc](https://github.com/Coriou/strasbeat/blob/main/design/work/17-audiomid-service.md): Basic Pitch, pYIN/torchcrepe, BeatNet, Demucs → ADTLib; notes "madmom broken on Python 3.10+") | Plan only | Design notes are useful |

**Speech-command Strudel apps** (voice as *commands*, not musical audio, for completeness):
- [weijt606/VibeRave](https://github.com/weijt606/VibeRave): AGPL-3.0, 11★.
- [self-tech-labs/voice-strudel](https://github.com/self-tech-labs/voice-strudel): OpenAI Realtime; proposes code, which you then accept or refuse.
- [ardaakcabuyuk/hush](https://github.com/ardaakcabuyuk/hush): Claude Code edits `pattern.mjs`.
- [zibellino/mango-strudel](https://github.com/zibellino/mango-strudel): AGPL, Kotlin.
- [bledden/kre8](https://github.com/bledden/kre8): xAI speech-to-text.
- mujic (above).

**Beatbox → Strudel:** GitHub repo search `strudel beatbox` returned **0** results, and code-search hits were documentation only [V]. No project found maps beatboxing to `s("bd sd hh")`-style Strudel patterns.

### 2.2 Beatbox / vocal percussion → MIDI or drums

| Repo | ★ | Licence | Last push | Lang | What | Quality | Reusable |
|---|---|---|---|---|---|---|---|
| [bobbyrathoree/beatrice](https://github.com/bobbyrathoree/beatrice) | 0 | **MIT** | 2026-08-02 | Rust + React (**Tauri**) | Beatbox (mic or WAV) → onsets → 4 classes: B/P→kick+bass, TS→hat, T/K→snare, hum→pad. Then tempo, quantise/swing/feel, a chord-following arrangement, and "Song Mode". Exports multi-channel MIDI or WAV via OfflineAudioContext. **Per-event "decision card"** explains each classification | Classifier: Gaussian over 20 MFCC + ZCR + crest, fitted on AVP (~2 KB), with a rule-based hum gate. Ships a reproducible **AVP benchmark runner**. Honest README | **Yes (MIT)**. Very close to Auralize's stack (Tauri plus WebAudio) and Perform-mode drums |
| [g-h-miles/beatbox](https://github.com/g-h-miles/beatbox) | 0 | MIT | 2026-09-19 | TS | Browser beatbox → *unquantised* drum MIDI; label and timestamp correction UI; 7 pads; no user training | Honest numbers on AVP grooves (held-out performers): **event F1 76.7%, four-class F1 66.9%**. Some paths use a proprietary "TypeSafe" API | MIT (avoid the API part) |
| [ArnaudZeh/Voice2Midi](https://github.com/ArnaudZeh/Voice2Midi) | 0 | none | 2026-05 | JS PWA | "Dubler is $249… free alternative". **Train ~15 reps per sound**; Meyda plus TF.js; tap tempo; export .mid | Prototype | No licence |
| [eupston/Deepbeat-beatbox2midi](https://github.com/eupston/Deepbeat-beatbox2midi) | 27 | MIT | 2019 | Py | Offline deep-learning beatbox → MIDI drums | Old | MIT |
| [alejandrodl/vocal-percussion-transcription](https://github.com/alejandrodl/vocal-percussion-transcription) | 7 | Apache-2.0 | 2022 | Py | Code for Delgado et al., SMC 2022 (below) | Research | Apache-2.0 |
| [flyingleafe/vxs-vpt](https://github.com/flyingleafe/vxs-vpt) | 7 | none | 2024 | nb | Vocal percussion transcription (Edinburgh MSc) | WIP | No |
| [alexcrist/beatbot](https://github.com/alexcrist/beatbot) | 7 | MIT | 2020 | HTML | Beatbox audio → drum-kit audio | Demo | MIT |
| [p0p-vst3/d33p](https://github.com/p0p-vst3/d33p) | 7 | GPL-3.0 | 2024 | C++ | "Beatbox-to-synth" ML model plus VST drum machine | Small | GPL-3 |
| [rfwatson/live-beatbox](https://github.com/rfwatson/live-beatbox) | 7 | none | 2009 | SuperCollider | "Experimental voice-powered drum sequencer" | Historic | No |
| [morrisch3n/beatbox-viz](https://github.com/morrisch3n/beatbox-viz) | 1 | MIT | 2026-08 | HTML | Real-time onsets plus B/T/K classification → visuals | Small | MIT |
| [Alok2221/Vocal2MIDI-Live](https://github.com/Alok2221/Vocal2MIDI-Live) | 0 | none | 2026-02 | C++/JUCE | Real-time voice→MIDI VST3, "inspired by Dubler 2" | Small | No |
| [sreshtalluri/bolbox](https://github.com/sreshtalluri/bolbox) | 0 | none | 2026-08 | Py | Spoken tabla bols → MIDI via **CTC over syllables** | Idea is relevant (syllable-level labels; see Delgado) | No |
| [QosmoInc/NeuralBeatbox_ML_Examples](https://github.com/QosmoInc/NeuralBeatbox_ML_Examples) | 14 | none | 2022 | nb | Qosmo ML examples | — | No |

**Key research numbers.** From Delgado et al., "Deep Embeddings for Robust User-Based Amateur Vocal Percussion Classification" (SMC 2022; [arXiv 2204.04646](https://arxiv.org/abs/2204.04646)), Table 3, participant-wise accuracy [V]:
- **0.840**: MFCC and envelope "timbre" features with a *per-user* KNN.
- **0.725**: a **user-agnostic** HMM.
- **0.899 ± 0.025**: syllable-supervised CNN embeddings with a per-user KNN.

Conclusion: "user-based strategies preferable to generic user-agnostic ones." This supports Dubler-style few-shot calibration, plus a generic fallback.

### 2.3 Hum or sing → MIDI (apps and singing-transcription models)

| Repo | ★ | Licence | Last push | What / notes |
|---|---|---|---|---|
| [luolianst/tsov](https://github.com/luolianst/tsov) | 2 | **AGPL-3.0** | 2026-10-05 | "Hum it — get a song you can keep editing". A **humming quick-lane** (denoise → loudnorm → **RMVPE** for humming / **GAME** for produced vocals → quantise → scale-snap → adopt as MIDI), then an LLM agent arranges through a single transactional command layer with undo. Local-first; Python; Windows-first. A strong architecture reference |
| [shish/mic2midi](https://github.com/shish/mic2midi) | 28 | none | 2020 | Whistle, hum or sing → live MIDI |
| [Technohacker/voice2midi](https://github.com/Technohacker/voice2midi) | 4 | none | 2021 | Rust, hum as MIDI input |
| [Avosos/voician](https://github.com/Avosos/voician) | 0 | none | 2026-03 | Rust real-time voice→MIDI. **CREPE via ONNX Runtime**; spectral centroid → **CC74 brightness**; pitch bend |
| [nithishhcm/HumToMIDI](https://github.com/nithishhcm/HumToMIDI) | 1 | Apache-2.0 | 2026-06 | pYIN-based hum → MIDI |
| [awesomeadi00/AuraVoice](https://github.com/awesomeadi00/AuraVoice) | 0 | GPL-3.0 | 2025-08 | ML voice → MIDI web app |
| [kevin12369/hummingbird](https://github.com/kevin12369/hummingbird) | 0 | none | 2026-06 | Browser plus Basic Pitch plus LLM, hum → MIDI arrangement |
| [rakuri255/UltraSinger](https://github.com/rakuri255/UltraSinger) | 546 | MIT | 2026-06 | Vocals in songs → UltraStar, MIDI, notes |
| [openvpi/GAME](https://github.com/openvpi/GAME) | 282 | MIT (code) | 2026-08 | "Generative Adaptive MIDI Extractor" (successor of SOME). D3PM boundary extraction; robust to noise and reverb; float pitches. Weights licence not checked. C++ port: [KakaruHayate/game.cpp](https://github.com/KakaruHayate/game.cpp) (MPL-2.0) |
| [RickyL-2000/ROSVOT](https://github.com/RickyL-2000/ROSVOT) | 126 | MIT | 2024-11 | Robust singing-voice transcription → MIDI |
| [gwx314/STARS](https://github.com/gwx314/STARS) | 90 | MIT | 2026-08 | Unified singing transcription and alignment |
| [B05901022/VOCANO](https://github.com/B05901022/VOCANO) | 73 | MIT | 2021 | Singing note transcription |
| [keums/icassp2022-vocal-transcription](https://github.com/keums/icassp2022-vocal-transcription) | 160 | none | 2022 | Teacher-student pseudo-labels |
| [seyong92/phoneme-informed-note-level-singing-transcription](https://github.com/seyong92/phoneme-informed-note-level-singing-transcription) | 38 | MIT | 2023 | Phoneme-informed note-level transcription (ICASSP 2023), pretrained |
| [Klangio/dtmst](https://github.com/Klangio/dtmst) | 4 | Apache-2.0 | 2022 | Dual-task monophonic singing transcription (from the Sing2Notes vendor) |

### 2.4 Building blocks (pitch, onsets, beats, features, separation)

| Repo | ★ | Licence | Last push | Notes for Auralize (CPU-only, AGPL OK) |
|---|---|---|---|---|
| [ianprime0509/pitchy](https://github.com/ianprime0509/pitchy) | 137 | **0BSD** | 2024-07 | McLeod Pitch Method in JS. Used by every browser hum→Strudel project above |
| [lars76/swift-f0](https://github.com/lars76/swift-f0) | 190 | MIT | 2026-09 | Fast CNN F0, with ONNX export ([training repo](https://github.com/lars76/swift-f0-training), MIT) |
| [SonyCSLParis/pesto](https://github.com/SonyCSLParis/pesto) | 303 | LGPL-3.0 | 2025-10 | Tiny self-supervised streaming pitch estimator |
| [marl/crepe](https://github.com/marl/crepe) / [torchcrepe](https://github.com/maxrmorrison/torchcrepe) | 1,417 / 524 | MIT | 2024 / 2025 | The reference neural f0 trackers |
| [Dream-High/RMVPE](https://github.com/Dream-High/RMVPE) | 333 | Apache-2.0 | 2024-01 | Vocal pitch, robust in noisy or polyphonic audio; ONNX ports exist |
| [MTG/essentia.js](https://github.com/MTG/essentia.js) | 868 | **AGPL-3.0** | 2025-12 | Licence matches Auralize. Onsets, pitch (YIN, Melodia), rhythm, timbre features in WASM |
| [meyda/meyda](https://github.com/meyda/meyda) | 1,669 | MIT | 2024-07 | JS feature extraction (MFCC, centroid, ZCR) |
| [aubio/aubio](https://github.com/aubio/aubio) | 3,764 | GPL-3.0 | 2026-04 | Onsets, pitch (YINFFT), tempo in C |
| [CPJKU/beat_this](https://github.com/CPJKU/beat_this) | 404 | MIT | 2026-05 | Beat and downbeat tracking |
| [CPJKU/madmom](https://github.com/CPJKU/madmom) | 1,720 | NOASSERTION | 2026-03 | Bundled models are non-commercial [R]. Reported broken on Python 3.10+ [S] |
| [mir-aidj/all-in-one](https://github.com/mir-aidj/all-in-one) | 853 | MIT | 2024-05 | Tempo, beats, downbeats and sections |
| [adefossez/demucs](https://github.com/adefossez/demucs) | 3,294 | MIT | 2026-08 | Source separation (the active fork) |
| [CarlSouthall/ADTLib](https://github.com/CarlSouthall/ADTLib) | 210 | BSD-2 | 2024-04 | Drum transcription (kick, snare, hat) |
| [LAION-AI/CLAP](https://github.com/LAION-AI/CLAP) | 2,298 | CC0-1.0 | 2025-05 | Audio-text embeddings for preset or sample similarity search |

### 2.5 Automatic music transcription engines

- **[spotify/basic-pitch](https://github.com/spotify/basic-pitch)** (5,666★, Apache-2.0 for code *and* weights; last push 2025-11) [V]:
  - Polyphonic and instrument-agnostic, with pitch bends.
  - Runs on TF, CoreML, TFLite or ONNX [V].
  - TS port: **[spotify/basic-pitch-ts](https://github.com/spotify/basic-pitch-ts)** (356★, Apache-2.0, last push 2023-05) [V].
  - C++: [sevagh/basicpitch.cpp](https://github.com/sevagh/basicpitch.cpp) (MIT, ONNX Runtime) [V].
- **[DamRsn/NeuralNote](https://github.com/DamRsn/NeuralNote)** (2,966★, Apache-2.0 code; last push 2026-10-04) [V]:
  - **v2.0 replaces Basic Pitch with [MuScriptor](https://github.com/muscriptor/muscriptor)** (Kyutai and Mirelo; [arXiv 2607.08168](https://arxiv.org/abs/2607.08168)), a 103M–1.4B-parameter transformer for multi-instrument transcription.
  - Inference through ggml ([muscriptor.cpp](https://github.com/DamRsn/muscriptor.cpp)).
  - Approximate speed on an M1 Pro CPU: small ≈2× real time, medium ≈0.7× [V].
  - **The weights are CC BY-NC 4.0**, so for Auralize they are research-only [V].
  - v1 used Basic Pitch [V].

### 2.6 Sound matching and synth parameter inference (Replicate mode)

| Repo / paper | ★ | Licence | Last push | What |
|---|---|---|---|---|
| [gudgud96/syntheon](https://github.com/gudgud96/syntheon) | 181 | Apache-2.0 | 2026-06 | Audio → **Vital** preset (Dexed in progress); `pip install syntheon`. The closest OSS "Genopatch" |
| [Sound2Synth/Sound2Synth](https://github.com/Sound2Synth/Sound2Synth) | 110 | none | 2022 | FM-synth (Dexed) parameter estimation |
| [hyakuchiki/SSSSM-DDSP](https://github.com/hyakuchiki/SSSSM-DDSP) | 25 | MIT | 2022 | Semi-supervised sound matching with differentiable DSP |
| [crodriguez1a/inver-synth](https://github.com/crodriguez1a/inver-synth) | 33 | Apache-2.0 | 2026-09 | InverSynth (Barkan et al.) |
| [tinaudio/synth-setter](https://github.com/tinaudio/synth-setter) | 7 | GPL-3.0 | 2026-10 | Synth inversion and preset exploration. Builds on Hayes et al. (equivariant flow matching); early-stage |
| [s0hfia/synth-galaxy](https://github.com/s0hfia/synth-galaxy) | 16 | MIT | 2026-07 | Vital preset latent space (VAE plus CLAP); **drag in any audio → nearest presets** → export `.vital` |
| [schollz/teoperator](https://github.com/schollz/teoperator) | 170 | MIT | 2022 | OP-1/OP-Z patches from any sound (sample-based) |
| [FugueStates/doppelganger](https://github.com/FugueStates/doppelganger) | 4 | none | 2026-06 | Ableton Live 12 extension: synth patches from audio samples |
| [rwnalds/sound-to-preset](https://github.com/rwnalds/sound-to-preset), [kevintkeller/GenSynth](https://github.com/kevintkeller/GenSynth) | 0 | none | 2026 | CNN → `.vital` |
| Bruford et al., "Synthesizer Sound Matching Using Audio Spectrogram Transformers" ([arXiv 2407.16643](https://arxiv.org/abs/2407.16643)) | — | — | 2024 | Massive, 16 params; includes **out-of-domain demos on vocal imitations** [V] |
| Madaghiele, Fasciani et al., "Autonomous Listening-Based Synthesizer Control with RL for Live Sound Matching" ([NIME 2026](http://nime.org/proceedings/2026/nime2026_89.pdf)) | — | — | 2026 | RL-based live sound matching [V title] |
| Cartwright & Pardo, "SynthAssist: Querying an Audio Synthesizer by Vocal Imitation" ([NIME 2014](http://www.nime.org/proceedings/2014/nime2014_446.pdf)) | — | — | 2014 | Search a synth's parameter space by vocal imitation plus user feedback [V]. Patent application in §4 |

### 2.7 Vocal-imitation retrieval (QBV) and datasets (Perform mode: "which preset does this sound like?")

- **Code:**
  - [interactiveaudiolab/voogle](https://github.com/interactiveaudiolab/voogle) (38★, MIT): a vocal-imitation search engine.
  - [Jonathan-Greif/QBV](https://github.com/Jonathan-Greif/QBV) (3★, no licence): Greif et al. 2024 SOTA dual encoder ([arXiv 2408.11638](https://arxiv.org/abs/2408.11638)).
  - [davyker/QVAE](https://github.com/davyker/QVAE): vocal imitation → SFX generation.
  - Winning AES AIMLA 2025 challenge report ([arXiv 2608.19174](https://arxiv.org/abs/2608.19174)).
  - Delgado et al., drum sample retrieval by vocalisation ([arXiv 2204.04651](https://arxiv.org/abs/2204.04651)): found "salient differences among participants" [V].
- **Datasets (Zenodo):**
  - **AVP** (Amateur Vocal Percussion), [10.5281/zenodo.5036529](https://doi.org/10.5281/zenodo.5036529): CC-BY-4.0, 9,780 utterances, 28 participants, MacBook built-in mic, kick/snare/closed hat/open hat, "personal" and "fixed" modalities [V].
  - **Vocal Imitation Set**, [1340763](https://doi.org/10.5281/zenodo.1340763): CC-BY-4.0 [V].
  - **VimSketch**, [2596911](https://doi.org/10.5281/zenodo.2596911): CC-BY-4.0 [V].
  - **VocalSketch**, [1251982](https://doi.org/10.5281/zenodo.1251982): "other-open" [V].
  - **Fine-grained VIS**, [3538534](https://doi.org/10.5281/zenodo.3538534): CC-BY-4.0 [V].

### 2.8 MIDI → Tidal/Strudel converters and code-generation research

| Repo | ★ | Licence | Last push | Notes |
|---|---|---|---|---|
| [elianakim/Decomposer](https://github.com/elianakim/Decomposer) + [model](https://huggingface.co/haiyewon/Decomposer-Qwen3-8B) + [Strudel-Synth](https://huggingface.co/datasets/haiyewon/Strudel-Synth) | 14 | **Apache-2.0** / Apache-2.0 / CC-BY-4.0 | 2026-09 | MIDI → *readable* Strudel. Qwen3-4B/8B with SFT, then RL. The readability reward is 12 binary rubric items judged by an LLM, e.g. "using pattern operators and chord symbols rather than literal pitches" [V]. Baseline: MIDI-To-Strudel. An 8B model is heavy for a CPU laptop (a Q4 quant would be slow but workable offline [R]) |
| [Emanuel-de-Jong/MIDI-To-Strudel](https://github.com/Emanuel-de-Jong/MIDI-To-Strudel) | 79 | GPL-3.0 | 2026-05 | Heuristic transliteration (Decomposer's baseline) |
| [TylerMclaughlin/midi_to_tidalcycles](https://github.com/TylerMclaughlin/midi_to_tidalcycles) | 59 | MIT | 2025-05 | Polyphonic MIDI phrases → Tidal syntax |
| Derivatives:<br>• [WolfYangFan/MIDI-To-Strudel-Web](https://github.com/WolfYangFan/MIDI-To-Strudel-Web)<br>• [beejsbj/midi-strudel](https://github.com/beejsbj/midi-strudel)<br>• [masterPlusTer/MIDI2Strudel](https://github.com/masterPlusTer/MIDI2Strudel)<br>• [noonebuthere/midi2strudel](https://github.com/noonebuthere/midi2strudel)<br>• [martjay/MIDI-To-Strudel-GUI](https://github.com/martjay/MIDI-To-Strudel-GUI) | 0–3 | AGPL-3.0 / none / MIT / AGPL-3.0 / GPL-3.0 | 2025–26 | beejsbj/midi-strudel adds key detection, quantisation and track splitting |
| Cibo / Cibo v2 (Stewart, Lawson, Hodnick, Gold) | — | CC-BY (papers) | ICLC 2019 / 2020 | Seq2seq agent that *performs* Tidal from recorded performances ([2019](https://doi.org/10.5281/zenodo.3946196), [2020](https://doi.org/10.5281/zenodo.3939174)) [V] |
| Tidal-MerzA (Wilson, Fazekas, Wiggins) | — | — | 2024 | RL plus affective modelling generating mini-notation ([arXiv 2409.07918](https://arxiv.org/abs/2409.07918)) [V] |
| "Embedding Alignment in Code Generation for Audio" (Kouteili et al.) | — | — | 2025 | Learns a code-embedding → audio-embedding map for live-coding code candidates ([arXiv 2508.05473](https://arxiv.org/abs/2508.05473)) [V]. Relevant for ranking candidate Strudel code against the recording |
| [mimic-sussex/sema](https://github.com/mimic-sussex/sema) | 164 | MIT | 2025-01 | "Playground for Live Coding Music and Machine Learning" (MIMIC project) |

### 2.9 Strudel-ecosystem infrastructure (useful for Replicate render-compare loops)

All AGPL-3.0 [V]:
- **[eliyahuleinkram/zaltz](https://github.com/eliyahuleinkram/zaltz)**: a Strudel-compatible synth in one C file, 165 KB WASM.
- **[dehenne/wirbel](https://github.com/dehenne/wirbel)** and **[BlairCurrey/strudel-render](https://github.com/BlairCurrey/strudel-render)**: render Strudel patterns to audio headlessly.
- **[gregorycarnegie/rudel](https://github.com/gregorycarnegie/rudel)**: native Rust fork.
- **[wwrinkle/rn-strudel](https://github.com/wwrinkle/rn-strudel)**: React Native port of superdough.

Upstream Strudel issues:
- [#2116](https://codeberg.org/uzu/strudel/issues/2116): `renderPatternAudio` output "unreachable to the caller".
- [#2117](https://codeberg.org/uzu/strudel/issues/2117): "Offline render is not deterministic under load".

Both matter if Auralize renders candidate code and compares it with the recording [V].

---

## 3. The live-coding community: verifying "nothing mic→Strudel"

### 3.1 The Strudel repo (Codeberg uzu/strudel; GitHub mirror archived)

- The GitHub mirror [tidalcycles/strudel](https://github.com/tidalcycles/strudel) is **archived** ("MOVED TO CODEBERG", last push 2025-06-19) [V].
- Codeberg issue search for microphone, mic, audio input, transcribe, pitch detection, beatbox, hum, voice, singing, machine listening and onset found **no issue or PR about turning audio into patterns or code** [V]. Related items:
  - **[#610 "audio input"](https://codeberg.org/uzu/strudel/issues/610)** (froos, open since 2023-06-22). Wants `input(0)` or `s("input:0")` as a *sound source*. Follow-ups: an improved looper demo, and tracking moved to #1574 [V].
  - **[#1574 "looper"](https://codeberg.org/uzu/strudel/issues/1574)** (open, 2025-09-14). Recording live audio into a looper; notes that MediaRecorder can't be scheduled accurately, so an AudioWorklet should write to a buffer. The WIP PR [#1128](https://codeberg.org/uzu/strudel/pulls/1128) was closed as stale [V].
  - [#1573 "superdough: live gate input"](https://codeberg.org/uzu/strudel/issues/1573): sustain until release, for MIDI keyboards [V].
  - [#1981 "Text-to-speech as a pattern source"](https://codeberg.org/uzu/strudel/issues/1981) [V].
  - **[#2095 "AI/LLM policy and merged LLM-generated code"](https://codeberg.org/uzu/strudel/issues/2095)** (yaxu, 2026-08-09). Proposes reverting an LLM-assisted PR because LLM output may be uncopyrightable, "and therefore not compatible with the GPL/AGPL". Also wants to "protect strudel/uzu-making as a human community of practice" [V].
- GitHub mirror issue search (microphone, "audio input", transcribe, beatbox, pitch detection) returned only #610 and a closed audio-device-selection PR [#854](https://github.com/tidalcycles/strudel/pull/854) [V].

### 3.2 The TidalCycles forum (club.tidalcycles.org now redirects to uzu.lurk.org)

- Audio input is treated as **sound material**:
  - ["Live recording into tidal"](https://uzu.lurk.org/t/live-recording-into-tidal-getting-audio-input-working/2695) (2021) and [tidal-looper](https://github.com/thgrund/tidal-looper).
  - ["Seamless audio input (sound "in")"](https://uzu.lurk.org/t/seamless-audio-input-sound-in/6115) (Feb 2026).
  - ["Baked in support for midi-in, audio-in…"](https://uzu.lurk.org/t/baked-in-support-for-midi-in-audio-in-and-audio-devices-channels/5098) (2024), where ilesinge and froos want live audio input "to chop up live input and use it as samples" [V].
- ["Autonomous Tidal Code Generation"](https://uzu.lurk.org/t/autonomous-tidal-code-generation/1064) (2020) lists Cibo, a Tidal grammar ([antlr4tidal](https://github.com/franticspider/antlr4tidal)) and an evolutionary extramuros system. **dktr0 (David Ogborn)**: his Daem0n piece "had crude Tidal generation (modulated by equally crude machine listening…)" ([video](https://www.youtube.com/watch?v=EcRtmWUdnx4)) [V]. This is the nearest community precedent for *audio → Tidal code*, and it is an agent reacting to audio, not transcription.
- **Community stance on AI** [V]:
  - ["LLM chat"](https://uzu.lurk.org/t/llm-chat/6084) (Feb 2026), yaxu (Alex McLean): "AI, at least as it's sold by Anthrophic, OpenAI etc, is very much the opposite of live coding."
  - ["Tidal Cycles MCP Server"](https://uzu.lurk.org/t/tidal-cycles-mcp-server/5989) (Nov 2025): one member is "quite against using AI for these tasks overall, but I do find it interesting as an interface", for example for people with arthritis or Parkinson's.
- Searches for beatbox, humming, audio-to-MIDI, transcribe, basic-pitch, "midi to strudel" and "audio to pattern" found **no thread proposing mic→pattern transcription** [V].

### 3.3 ICLC proceedings (searched via Zenodo and iclc.toplap.org)

- Nick Collins, **"Live Coding and Machine Listening"**, ICLC 2015 ([html](https://iclc.toplap.org/2015/html/5.html), [doi](https://doi.org/10.5281/zenodo.18747)) [V]:
  - Systems where audio features *set program state* (TOPLAPapp; "Timbral Instructions" in SuperCollider).
  - Cites Dan Stowell's beatbox analysis and **MCLD** live coding plus beatboxing performances.
  - "A possibility not yet seriously exploited in live coding practice is the use of speech recognition to drive a live coding language."
- Kiefer & Magnusson, "Live Coding Machine Learning and Machine Listening: A Survey…" (ICLC 2019, [doi](https://doi.org/10.5281/zenodo.3946188)): the MIMIC/Sema project [V].
- Diapoulis, "Liveness and machine listening in musical live coding: … agent-based systems" (AIMC 2023, [doi](https://doi.org/10.5281/zenodo.8328570)) [V].
- Cibo (ICLC 2019) and Cibo v2 (ICLC 2020) are above.
- "RIPPLE: integrated audio visualization for livecoding based on code analysis and ML" (2020, [doi](https://doi.org/10.5281/zenodo.3939262)) [V title].
- ICLC 2019 had a performance "LiveSpoken: Cyphering Thru Livecoding" (K. Oduro) combining voice and live coding [S].
- **No ICLC paper was found on inferring patterns or code from voice, beatbox or recorded audio.**

### 3.4 NIME proceedings (all 2001–2026 BibTeX grepped)

**Voice as controller** [V titles/URLs]:
- Janer, *Voice-controlled plucked bass guitar* (2005).
- Loscos, *the wahwactor* (2005).
- Fasciani & Wyse, *A Voice Interface for Sound Generators* (2012) and *Self-Organizing Gesture Map for a Voice-Controlled Instrument* (2013).
- Lugo & Damondrick, *Beat Boxing: Expressive Control for Electronic Music Performance* (2005).
- Stowell et al., beatbox interface evaluation (2008).
- Lui, beatboxing RL tool on a smartphone (2013).
- Cartwright & Pardo, **SynthAssist** (2014).
- Madaghiele et al., RL live sound matching (2026).

**Live coding with MIR** [V]:
- Xambó et al., *Live Repurposing of Sounds: MIR Explorations…* (2018).
- Xambó et al., *Live Coding with the Cloud and a Virtual Agent* (2021).
- Toka et al., *Siren: Interface for Pattern Languages* (2018).

**No NIME paper found on voice or audio → live-code generation.**

### 3.5 Other environments

- **Sonic Pi:** `live_audio` and `sound_in` bring the mic in as audio [R]. GitHub issue search for transcribe or beatbox returned nothing relevant [V].
- **SuperCollider / SuperDirt:** `sound "in"`, plus machine-listening UGens used reactively [R/V via forum].
- **Gibber, Hydra and Strudel's Hydra integration:** audio-reactive *visuals* (FFT); Strudel issue [#864](https://codeberg.org/uzu/strudel/issues/864) mentions `detectAudio` [V].
- **FoxDot, Renardo, Sardine, Mercury, Estuary:** found nothing about mic→code. GitHub searches "foxdot audio input", "sonic pi microphone" and "tidal transcription" returned 0 [V].

### 3.6 Verdict

**"Nothing turns mic input into Strudel" is no longer true.** As of 2026-10-05 there are at least 8 small public projects that record from the mic and write Strudel `note()` patterns (§2.1), plus several audio-file or song→Strudel converters. The two credible, licensed ones are strudel-tuner (AGPL) and melograph (GPL).

**What *is* still true:**
- Nothing turns **beatboxing into Strudel drum patterns**.
- Nothing **replicates timbre** into Strudel synth, sample and effect code.
- Nothing does **"Perform" preset selection** from an imitation.
- Nothing produces **idiomatic** pattern code (loops, `<>`, `*`, `!`, euclid, chord symbols) from a recording. Decomposer does this for MIDI only.
- Nothing does this inside a **desktop DAW-like timeline** with local CPU inference.
- The live-coding community itself has not built or proposed mic→code transcription; it uses the mic as a sound source.

---

## 4. Patents and IP (brief; not legal advice)

| Patent | Holder | Priority | Status | Gist | Relevance |
|---|---|---|---|---|---|
| [US11978473B1](https://patents.google.com/patent/US11978473B1/en) "Audio classification system" | **Bace Technologies LLC** | 2021-01-18 | Active; expires 2042-04-14 [V] | Receive percussion performed by a user and classify it with a trained **CNN** into musical types (kick, snare…), with outputs tied to the user's recorded sounds [V] | Closest to a per-user beatbox classifier. Read the claims before shipping a *CNN* per-user classifier. Alternatives (embeddings plus KNN, or Gaussian/MFCC as in Beatrice) may sit outside the literal claim language. Get legal review |
| [WO2023172194A2](https://patents.google.com/patent/WO2023172194A2/en) "Beatboxing transcription" | **Lemon Inc.** (ByteDance) | 2022-03-07 (US 17/688,382) | US/national status not verified [S] | Spectrogram → CNN-RNN → piano-roll activations of drum events → MIDI or notation [V] | Offline beatbox→MIDI. Check US grant status |
| [EP4328900A1](https://patents.google.com/patent/EP4328900A1/en) "Generative music from human audio" | **Meta Platforms** | 2022-08-26 | Pending [V] | Raw human audio → discrete codes → embeddings → per-instrument sequences → audio [V] | Audio-generative, so further from code output |
| [US8473283B2](https://patents.google.com/patent/US8473283B2/en) "Pitch selection modules … automatic transcription of sung or hummed melodies" | **SoundHound** | 2007-11-02 | Active; expires 2032-02-21 [V] | Octave-independent pitch-class "consistency streaks" across frames [V] | Hum transcription heuristics. Avoid copying that exact streak method; standard pYIN/CREPE plus HMM is well-trodden prior art [R] |
| [US20160133240A1](https://patents.google.com/patent/US20160133240A1/en) "…search audio synthesizers using vocal imitation" | **Northwestern University** (SynthAssist) | 2014-10-27 | Not verified (Google Patents returned 503) | Vocal imitation → synth parameter search [title V] | Directly overlaps Replicate and Perform preset search. Check status |
| [US9177540B2](https://patents.google.com/patent/US9177540B2/en), [US9251776B2](https://patents.google.com/patent/US9251776B2/en), [US9310959B2](https://patents.google.com/patent/US9310959B2/en) | Music Mastermind / Zya | 2009-06-01 | Not verified | Conform audio input to a key; harmonise; enhance [title V] | Hum-to-song era patents (likely expiring around 2029–30 [R]) |
| [US8710343B2](https://patents.google.com/patent/US8710343B2/en) | Ujam | 2011-06-09 | Not verified | Composition automation from a melody or analysed recording [title V] | — |
| [KR20230087442A](https://patents.google.com/patent/KR20230087442A/en) "Latent-space representation of audio signals for content-based retrieval" | Distributed Creation Inc. (Splice) [R: legal name] | 2020-07-29 | Not verified | Audio-similarity retrieval [title V] | Relevant if Perform mode retrieves samples or presets by embedding |
| **Vochlea** | — | — | **No patents found** via Google Patents keyword or assignee queries [V] | Vochlea Music Ltd holds trademarks (Justia) [S] | — |

Other IP notes [V]:
- **Strudel is AGPL-3.0**: "Strudel code can only be shared within free/open source projects under the same license", and default sound banks have their own licences (see [dough-samples](https://github.com/felixroos/dough-samples)), per a Strudel README copy in [jamdojo](https://github.com/kimjune01/jamdojo).
- Strudel maintainers question whether LLM-generated code is copyrightable or GPL-compatible ([#2095](https://codeberg.org/uzu/strudel/issues/2095)).
- Model weights to keep out of the commercial path:
  - MuScriptor (CC BY-NC).
  - RAVE (CC BY-NC).
  - madmom models (non-commercial [R]).

---

## 5. Gaps and where Auralize can be distinctive

1. **Replicate mode is empty territory for code output.**
   - Synplant shows the method (neural guess, then a render-compare-refine loop, with variants) but only for its own engine.
   - Syntheon covers Vital only; research covers Massive, Dexed and Surge.
   - MIDI-grep's mix-parameter optimisation is the only Strudel-adjacent render-compare loop, and it has no licence.
   - Decomposer explicitly leaves timbre out.
   - **Distinctive:** analysis-by-synthesis into superdough parameters (`s`, `n`, `lpf`, `lpq`, `attack`, `decay`, `sustain`, `release`, `vowel`, `room`, `delay`, `crush`, `fm`, wavetables, and sample choice). Score candidates by rendering them with headless Strudel or zaltz-style WASM and comparing on CPU features (MFCC, centroid, loudness and f0 curves).
2. **Beatbox → Strudel drums** does not exist yet: every mic→Strudel project is melody-only. Combine three things:
   - Per-user few-shot calibration (Dubler and Delgado evidence: 0.90 user-based vs 0.73 user-agnostic).
   - A generic fallback (Beatrice/AVP).
   - Output as `s("bd ~ sd ~, hh*8")` with a `.bank(...)` choice.
3. **Idiomatic, readable code** rather than transliteration. Current mic→Strudel tools emit flat note lists. Decomposer shows a readability rubric plus RL works, but it needs 4–8B LLMs.
   - **Distinctive:** a deterministic "pattern compressor" (loop detection, `!`, `@`, `<>`, `*`, euclid, scale degrees with `.scale()`, chord symbols).
   - Optionally a small local model distilled from the Strudel-Synth data (CC-BY), or Decomposer used offline for "tidy up".
4. **Perform-mode preset choice** (which instrument a hum or imitation "belongs to") has research but no product: QBV (Greif 2024, AIMLA 2025), drum sample retrieval by vocalisation, Hum to Search embeddings, and CLAP preset galaxies. Present an N-best list of presets with audition buttons.
5. **Uncertainty-aware editing** is rare. Only Beatrice (decision cards), g-h-miles/beatbox ("Suggested" labels, correction UI) and Melodyne/Flex blobs expose detection.
   - **Distinctive:** keep the take, the detected events and the code linked on the timeline. Clicking a token in the code highlights the audio region and alternatives.
6. **Local, CPU-only, non-cloud, licence-clean** is a real differentiator:
   - Adobe, Suno, Udio, ElevenLabs and Melograph's analysis are cloud-based.
   - NeuralNote v2's model is NC and GPU-favoured; Udio exports are disabled.
   - Mic→Strudel hobby repos call Gemini, Claude or OpenAI.
7. **Community fit:** framing matters.
   - Position Auralize as a *transcription and authoring aid that outputs human-readable code you own*, with deterministic DSP in the core and accessibility benefits.
   - Do not position it as "AI writes your music".
   - Don't upstream LLM-written code to Strudel (#2095).

### UX lessons distilled

- **Calibrate quickly and per user, with a generic fallback.** Dubler uses ≤12 reps per sound, about 15 s for 3 sounds, and up to 8 sounds; DubBox allows 8 sounds; ArnaudZeh uses ~15 reps; HumBeatz has a "Teach" page.
- **Double triggers are the top complaint.** Use a minimum inter-onset interval, per-class thresholds, and a velocity/energy gate.
- **Assume the user will edit.** "Virtually all MIDI … requires editing" (MusicTech). Provide relabel and nudge tools, and transient-marker editing before conversion (as Ableton does).
- **Expose a "forgiving ↔ precise" control:**
  - Dubler's "Stickiness".
  - strudel-tuner's Good singer / Balanced / Relaxed presets.
  - imitone's range presets and following modes.
  - Key/scale snapping and "sing in notes" for key detection.
- **Free-tempo capture, then auto-BPM, then quantise with strength and swing.** DubBox and Beatrice both work this way.
- **Keep the voice.** Offer the original take, or a time-stretched version, as a sample beside the symbolic code (DubBox "voice warping"; mujic "🎙 sing"; vibe-producing).
- **Show variants, not one answer** (rishikeshl0510's five pattern variants; Genopatch's multiple patches; strudel-tuner's output presets).
- **Use two channels: voice for gesture, preset or text for identity** (Adobe Firefly voice-to-SFX; TRIA's rhythm prompt plus timbre prompt).
- **Make search progress visible for Replicate** (Synplant's growing strands). Make it non-blocking (NeuralNote transcribes in the background and lets you audition partial results).

---

## 6. Reuse shortlist for Auralize (AGPL-3.0 app, CPU-only)

| Need | Candidate | Licence | Note |
|---|---|---|---|
| Browser pitch (live preview) | pitchy | 0BSD | Used by strudel-tuner and others |
| Accurate offline f0 | SwiftF0 (ONNX), PESTO, torchcrepe/CREPE, RMVPE | MIT / LGPL-3 / MIT / Apache-2.0 | Benchmark on hums; melograph found Praat good enough (Praat is GPL [R]) |
| Polyphonic or instrument AMT | Basic Pitch (+ TS port / basicpitch.cpp) | Apache-2.0 (weights too) | MuScriptor is better but **CC BY-NC**: research only |
| Onsets, features, rhythm in WASM | essentia.js; meyda; aubio | AGPL-3.0; MIT; GPL-3.0 | All licence-compatible |
| Beats and tempo | beat_this; all-in-one | MIT | — |
| Beatbox classifier and benchmark | Beatrice (Gaussian/MFCC + AVP runner); Delgado's code; AVP dataset | MIT; Apache-2.0; CC-BY-4.0 | Mind Bace US11978473B1 for CNN per-user classifiers |
| Hum→Strudel reference UI and code | strudel-tuner; melograph; mujic | AGPL-3.0; GPL-3.0; AGPL-3.0 | Small but directly on-target |
| MIDI→Strudel | Decomposer (model, code, Strudel-Synth); MIDI-To-Strudel; midi_to_tidalcycles | Apache-2.0 / CC-BY-4.0; GPL-3.0; MIT | Decomposer is 4–8B: offline "tidy" pass only on a CPU laptop |
| Sound matching | Syntheon; SSSSM-DDSP; inver-synth; synth-setter; DDSP | Apache-2.0; MIT; Apache-2.0; GPL-3.0; Apache-2.0 | Must be retargeted to superdough parameters |
| Imitation → preset retrieval | LAION-CLAP; voogle; QBV papers | CC0; MIT; QBV code has no licence | Precompute embeddings for every preset |
| Headless Strudel render (render-compare loop) | wirbel; strudel-render; zaltz | AGPL-3.0 | Watch the upstream offline-render determinism issue #2117 |
