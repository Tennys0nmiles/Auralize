# Decisions

Each open decision lists why it matters, the options, a recommendation and what it
affects. **These are the owner's calls**; the recommendations are only input.

## Decision log (decided)

| # | Decision | Date |
|---|---|---|
| L1 | The AI writes **code**, never audio. Code is the single source of truth. | 2026-10-04 |
| L2 | ~~Our own pattern language~~ → **superseded by L5.** | 2026-10-04 |
| L3 | The AI layer is **provider-agnostic and pluggable**, with a no-AI mode. No provider or API key is assumed; who pays is undecided (see D2). | 2026-10-04 |
| L4 | Running cost must stay near $0: core features run on the user's machine. | 2026-10-04 |
| L5 | **Build on Strudel** (its language + engine). Consequence: Auralize is AGPL-3.0 / open source. Docs still to be revised (LANGUAGE.md, `packages/lang`, D3/D4/D6). | 2026-10-04 |

---

## D1. Website, downloadable app, or both? — OPEN (blocks D3, D8, D2 options)

| | Website (static) | Desktop app (download) |
|---|---|---|
| Getting started | click a link | download + install; OS security prompts |
| Our running cost | ~$0 (free static hosting) | ~$0 (installers hosted on GitHub Releases) |
| Fixed costs | domain (optional) | code signing: Apple Developer Program $99/yr for macOS; Windows needs a paid signing certificate/service, or users see SmartScreen warnings |
| AI options (D2) | manual, BYOK, hosted proxy | all of those, **plus** a local model on the user's machine and **MCP** (the user's own AI app drives Auralize on their subscription) |
| Audio | Web Audio in the browser | same, **or** a native engine (lower latency, the full SuperCollider engine) |
| Mic | browser permission prompt | OS permission; generally lower latency |
| Projects | browser storage + zip export | real folders of text files (git-friendly) |
| Sharing a song | a link (needs a server if hosted) | send the project folder/zip |
| Updates | instant on deploy | needs an auto-updater |
| Build work | one build | one build per OS (Windows/macOS/Linux) + signing + updater |

**Wrapper choice if desktop:**
- **Electron** bundles Chromium. Audio and mic behave the same on every OS; download is
  around 100 MB.
- **Tauri** uses the OS's own webview. Download is around 10 MB, but audio and mic
  behaviour varies by OS (weakest on Linux).

**Recommendation:** keep the code shell-agnostic (already true of this skeleton) and decide
by which AI path matters most.
- If "users' own AI subscription via MCP" or "local model" is attractive, ship **desktop
  first**; a web version can follow from the same code.
- If frictionless sharing matters most, ship **web first**.

## D2. Which AI adapters first, and who pays? — PARTLY DECIDED (L3)

Adapter kinds (each is a plug-in; any subset can ship):

| Adapter | Our cost | User friction | Quality | Needs |
|---|---|---|---|---|
| Manual (copy prompt → paste reply) | $0 | high | depends on their chatbot | nothing |
| BYOK (user's API key, stored locally) | $0 | medium (get a key, pay usage) | high | nothing |
| Local model (on user's machine) | $0 | medium (download a model) | lower for code; good for small edits | desktop or a local runtime |
| MCP (user's AI app drives Auralize) | $0 | low if they already use such an app | high | desktop (D1) |
| Hosted proxy with quotas | **we pay** per use | lowest | high | server, accounts, abuse limits |

**Recommendation:** start with **Manual + BYOK** (both work on web or desktop). Add **MCP**
if D1 = desktop. Defer the hosted proxy until there's a way to pay for it.
**Owner decides:** which provider(s) BYOK supports first, and whether a hosted tier ever
exists.

## D3. Audio backend — OPEN (depends on D1)

| Option | Pros | Cons |
|---|---|---|
| Web Audio library (e.g. Tone.js, MIT) | simple, small, permissive licence | we design every instrument; quality is up to us |
| SuperSonic (SuperCollider engine in WASM) | Sonic Pi's actual synths (MIT) + samples (CC0); actively developed | engine core is GPL-3 (fine if shipped as a separate component with its source; confirm with a licence review); larger download |
| Native engine sidecar (desktop only) | lowest latency, most power | desktop only; GPL obligations when distributing |

**Recommendation:** define instruments behind the registry, then prototype both Web Audio
and SuperSonic with the same 4-track demo and compare sound and load time before choosing.

## D4. Sound names in the language — OPEN (coupled to D3)

- **Neutral** (`kick`, `bass.fm`, `keys.ep`): independent of the backend; we curate them.
- **Sonic Pi names** (`:bd_haus`, `:tb303`): instant familiarity, and AI models already
  know them. Natural if D3 = SuperSonic.

## D5. Language details — OPEN

See the open questions at the end of [LANGUAGE.md](LANGUAGE.md): syntax style, 1 cycle =
1 bar, lambdas, name and extension.

## D6. Auralize's own licence — OPEN

Closed, open source or "open core". **Constraint either way:** avoid AGPL dependencies
(this is why Strudel itself isn't used). If D3 = SuperSonic, keep its GPL core a separate,
replaceable component. Get a licence review before the first public release.

## D7. How AI edits are applied — OPEN

- **Review (diff + accept/reject):** safer and teaches the code.
- **Auto-apply (with undo):** faster to jam.
- Could be a user setting. **Recommendation:** review by default, with a toggle.

## D8. Where projects live — OPEN (depends on D1)

Local only, local + manual zip/share, or cloud sync. Cloud sync is the main thing that
would add server cost and accounts. **Recommendation:** local-only for v1.

## D9. Speech-to-text for "talk to it" — OPEN

| Option | Cost | Notes |
|---|---|---|
| Built-in OS/browser speech recognition | $0 | quality and availability vary by platform; some send audio to the vendor |
| Local speech model (Whisper-class) | $0 | best on desktop; model download |
| Cloud speech API | per minute | simplest, costs money |

**Recommendation:** built-in first, behind the `SpeechToText` interface; local model if
desktop.

## D10. UI framework — minor, can wait until M3

React, Svelte or Solid; any works since packages are framework-free.
**Recommendation:** whichever the owner is most comfortable maintaining.
