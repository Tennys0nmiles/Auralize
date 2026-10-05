import type { TrackId } from "./project";
import type { SourceSpan } from "./source";

/** Time in beats from the start of the song. */
export type Beats = number;

/** A sound name from the language, resolved by the engine's instrument registry (decision D4). */
export type SoundRef = string;

/**
 * One sounding event. The compiled Score is a flat, deterministic list of these,
 * and is all the engine, the track view and the exporters ever see.
 */
export interface ScoreEvent {
  trackId: TrackId;
  start: Beats;
  duration: Beats;
  /** MIDI note number for pitched sounds; absent for unpitched hits (drums). */
  pitch?: number;
  sound: SoundRef;
  /** 0..1 */
  velocity: number;
  /** Per-event sound parameters set in code (cutoff, attack, …). */
  params: Readonly<Record<string, number | string>>;
  /** The code that produced this event, innermost first: the mini-notation token, then the call chain. */
  origin: readonly SourceSpan[];
}

export interface EffectSpec {
  type: string;
  params: Readonly<Record<string, number | string>>;
  origin: readonly SourceSpan[];
}

export interface TrackScore {
  trackId: TrackId;
  events: ScoreEvent[];
  /** Track-level effect chain, in order. */
  effects: EffectSpec[];
}

export interface Section {
  name: string;
  start: Beats;
  end: Beats;
  origin: readonly SourceSpan[];
}

export interface Score {
  bpm: number;
  meter: [number, number];
  lengthBeats: Beats;
  sections: Section[];
  tracks: TrackScore[];
}
