# The pattern language (draft v0)

> **Archived 2026-10-05.** Superseded by decision L5 (build on Strudel). Kept for reference only.

> **Superseded 2026-10-04 (decision L5):** Auralize builds on Strudel's language. Kept for reference until the docs are revised.

Status: **DRAFT for review**, 2026-10-04. The working name and the file extension `.aura`
are placeholders. Open questions are collected at the end.

The language borrows two well-known ideas so that both people and AI models pick it up
quickly:
- **TidalCycles/Strudel-style mini-notation** inside strings, for rhythm and notes.
- **JavaScript-like call chains**, for everything else.

It is our own implementation, written from scratch. No Strudel code is used, which avoids
its AGPL licence.

## Design goals

1. **Traceable:** every event maps to exact characters of code.
2. **Safe:** parsed and interpreted from a whitelist, never `eval`'d.
3. **Deterministic:** the same code and seed give the same events, always.
4. **Small:** the whole spec fits in a few thousand tokens of AI context.
5. **Track-shaped:** one track = one block of code, so the timeline mirrors the code.

## Time model

- **1 cycle = 1 bar.** A pattern string describes one bar, and that bar loops for the
  song's length unless the arrangement says otherwise.
- Time inside the language is measured in bars. The `Score` IR converts it to beats using
  the song's meter and tempo.

## A track

A track's code is a short list of statements. The **last expression is what the track
plays.** `const` names are allowed, to reuse parts.

```js
// Drums: each string is one bar
stack(
  s("bd ~ ~ ~ bd ~ ~ ~ bd ~ ~ ~ bd ~ bd ~"),
  s("~ ~ ~ ~ sd ~ ~ ~ ~ ~ ~ ~ sd ~ ~ ~").gain(0.9),
  s("hh*16").gain(0.5).swing(0.1),
)
```

```js
// Bass: <...> takes the next item each bar; !8 repeats it 8 times in the bar
note("<c2 ab1 bb1 g1>!8")
  .sound("bass.fm")
  .legato(0.8)
  .lpf(900)
```

```js
// Keys: chord symbols, played on a rhythm
chord("<Cm7 Abmaj7 Bbmaj7 G7>")
  .struct("x ~ ~ x ~ ~ x ~")
  .sound("keys.ep")
```

```js
// Melody: scale degrees, so changing key never breaks it
const hook = "0 2 4 <7 6> ~ 4 2 ~"
n(hook).scale("C:minor").octave(4).sound("lead.saw").room(0.3)
```

```js
// Different pattern per song section
bySection({
  verse:  s("bd ~ ~ ~ sd ~ ~ ~"),
  chorus: s("bd ~ bd ~ sd ~ bd sd"),
})
```

## The song (arrangement)

`song.aura` places sections in order and names which tracks play in each.

```js
arrange(
  section("intro",  4, ["keys"]),
  section("verse",  8, ["drums", "bass", "keys"]),
  section("chorus", 8, ["drums", "bass", "keys", "melody"]),
  section("verse",  8, ["drums", "bass", "keys"]),
)
```

Tempo, meter and key are project settings (`project.json`), not code. The UI edits them
directly, and the code can read them (e.g. `.scale(key)` defaults to the song key).

## Mini-notation (inside strings)

| Syntax | Meaning | Example | v0? |
|---|---|---|---|
| `a b c d` | sequence; steps share the bar equally | `"bd sd bd sd"` = 4 quarter notes | ✔ |
| `~` | rest | `"bd ~ sd ~"` | ✔ |
| `[a b]` | sub-group inside one step | `"bd [sd sd] bd sd"` | ✔ |
| `<a b c>` | one item per bar, in turn | `"<c2 ab1>"` = c2 in bar 1, ab1 in bar 2 | ✔ |
| `a*n` | play `a` n times within its step | `"hh*16"` | ✔ |
| `a!n` | repeat `a` as n separate steps | `"<c2 ab1>!8"` | ✔ |
| `[a,b,c]` | play together (chord / layer) | `"[c3,eb3,g3]"` | ✔ |
| `a@n` | give a step n times the length | `"c3@3 eb3"` | later |
| `a/n` | stretch over n bars | `"<c2 ab1>/2"` | later |
| `a?` | randomly drop (seeded) | `"hh*8?"` | later |
| `a(k,n)` | euclidean rhythm: k hits spread over n steps | `"bd(3,8)"` | later |

What an atom means depends on the function reading the string:
- `note()` reads note names (`c3`, `eb3`, `f#4`) or MIDI numbers (`48`).
- `n()` reads scale degrees (`0 2 4 -1`).
- `s()` reads sound names (`bd sd hh oh cp`, variants `bd:2`).
- `chord()` reads chord symbols (`Cm7`, `G7/B`).
- `.struct()` reads `x` for hit and `~` for rest.

## Functions and methods (v0 set)

**Sources:** `note(str)`, `n(str)`, `s(str)`, `chord(str)`, `silence`

**Combine:** `stack(...patterns)` (all at once), `cat(...patterns)` (one per bar),
`bySection({name: pattern})`

**Time:** `.fast(k)`, `.slow(k)`, `.late(bars)`, `.early(bars)`, `.swing(amount)`

**Pitch:** `.scale("C:minor")`, `.transpose(semitones)`, `.octave(k)`

**Rhythm:** `.struct(str)`, `.legato(k)`

**Sound:** `.sound(name)`, `.gain(x)`, `.pan(x)`, `.attack(s)`, `.release(s)`, `.lpf(hz)`,
`.hpf(hz)`, `.room(x)`, `.delay(x)`

**Song:** `arrange(...sections)`, `section(name, bars, trackNames)`

Sound names (`"bass.fm"`, `"keys.ep"`, `bd`, …) are resolved by the engine's instrument
registry. Whether they follow neutral names or Sonic Pi's names is decision **D4**.

## Not allowed (by design)

No loops, no user-defined functions or lambdas (v0), no imports, no access to time, random,
network or files. Randomness only comes from seeded operators (`?`, later), seeded by the
project, the track and the bar.

Runtime and event count are bounded. Unknown names produce an error with a span and a
"did you mean …" hint. These errors are exactly what the AI repair loop feeds back to the
model.

## How the UI uses it

Every event carries `origin` spans (token first, then the call chain). The UI uses them to:
- highlight the token that is playing
- jump from a clicked note to its characters in the code
- scope an AI request ("make *this* note higher") to an exact span, answered with an
  `edit_span` operation

## Open questions (owner to decide)

1. **Syntax style:** keep JS-like chains (above), or use keywords that feel like Sonic Pi
   (`live_loop`, `use_synth`, `with_fx`) on top of the same mini-notation?
2. **Sound naming:** neutral (`bass.fm`) or Sonic Pi names (`:tb303`, `:bd_haus`)? Tied
   to engine choice D3/D4.
3. **1 cycle = 1 bar:** fine as the only rule, or allow per-track cycle lengths?
4. **Lambdas** such as `.every(4, p => p.fast(2))`: allow in v1? They are still safe when
   interpreted, but harder for weaker models.
5. **Name and file extension** for the language.
