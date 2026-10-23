# Auralize

Make a noise into your mic, and Auralize works out what it sounds like and puts it on a
track timeline as **Strudel code**.

- **Replicate:** the take itself, rebuilt as Strudel synth code (oscillators, filters,
  envelopes, noise), so a "whoosh" comes out as a whoosh you can edit and re-pitch.
- **Perform:** the rhythm and notes you voiced (beatbox, hum, whistle, "da da da") played
  on the preset instrument they most plausibly belong to (drum machines, GM instruments,
  sampled instruments, your own packs).

The code is the source of truth: every track is ordinary [Strudel](https://strudel.cc)
code you can read, edit and play anywhere Strudel runs. Typing or speaking a description
that becomes code is a secondary feature. Auralize is a desktop app, runs locally on a
modest laptop, and needs no AI subscription.

> **Status (2026-10-06):** a working prototype runs locally.
> - **Studio** (`http://127.0.0.1:8770/studio`): record Beat, Line and plain Audio layers over a loop, pick a sound for
>   each (matched instruments, any instrument from the full list, a synth patch fitted to your own voice, or your ★
>   favorites), edit notes and beats with the mouse or keys, adjust
>   a sound with words ("needs more punch"), build loops into a song, and export Strudel code, WAV or MIDI. A
>   first-use setup (about 2 minutes) personalises timing, voice and drum sounds; a fresh guest profile lets other
>   people try it.
> - **Lab** (`http://127.0.0.1:8770`): the testing and labelling tool: each stage on its own (melody, rhythm,
>   Replicate, instruments), ratings and answer keys, a review queue, the Ideas / to-do tab and a Progress tab.
>
> **On a new machine, set it up first: [SETUP.md](SETUP.md)** (`bash setup/setup.sh`).
> Start the Lab with `apps/lab/restart.sh` (port 8770, inside a 4 GB memory cap). Read
> [docs/TECHNICAL.md](docs/TECHNICAL.md) (how each part works), [docs/INTERFACE.md](docs/INTERFACE.md) (the
> product interface and what the Studio does) and [docs/HANDOFF.md](docs/HANDOFF.md) (latest state, top section
> first). Background: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md), [docs/RESEARCH.md](docs/RESEARCH.md).

## Key facts from the research
- Headless Strudel (superdough in Chromium) renders a 1 s candidate in ~6 ms, ~190
  candidates/s on 8 pages, deterministically once one engine quirk is patched. So
  analysis-by-synthesis on the real engine is practical on a laptop.
- A first CMA-ES spike fitted 10 real voice sounds in ~20–35 s each and cut the spectral
  loss by 29% on average from a DSP start. The patch template, not the search, limits
  fidelity, so richer templates come next.
- Beatbox → drums works best with DSP onsets and per-user calibration (k-NN). Two US
  patents (Bace, ByteDance) rule out some neural designs; see
  [docs/research/08-verification.md](docs/research/08-verification.md).
- Hum → `note()` exists in a few tiny 2026 repos; beatbox → Strudel and timbre
  replication don't exist anywhere yet.

## Layout

```
docs/
  HOW_IT_WORKS.md    plain-language guide: how each mode works, what works, choices (start here)
  RESEARCH.md        prior art, reuse table with licences, datasets, measurements, patents
  APPROACH.md        candidate approaches per mode: trade-offs, failure cases, evaluation
  PROTOTYPE.md       recommended direction, first prototype, success/kill criteria, recording protocol
  ARCHITECTURE.md    how the app fits together
  DECISIONS.md       decision log and open decisions
  ROADMAP.md         milestones
  research/          detailed notes: 01 vocal percussion … 08 verification
  archive/           superseded pre-pivot docs (LANGUAGE.md)
apps/lab/            the Lab and the Studio (Python server + two pages), adjust words, MIDI export, benchmarks
spikes/              research scripts and small results (renderer PoC + engine copy, benchmarks, note segmenter)
packages/            pre-pivot TypeScript skeleton (interfaces only)
```

Large files (datasets, models, renders, Node/Chromium installs) live on the external SSD at
`/mnt/data/Auralize/`, not in git.

## Licence
Auralize builds on Strudel and is therefore **AGPL-3.0-or-later**. Shipped sounds and
models must allow commercial use; non-commercial datasets and models are used for research
and evaluation only.
