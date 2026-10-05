import type { Beats } from "./score";

/**
 * What the mic pipeline hands to the AI: structured analysis, never raw audio.
 * Timing and pitch are already decided by DSP; the AI only chooses sounds and fits the
 * result into the song.
 */
export type VocalSketch = PercussionSketch | MelodySketch | SoundSketch;

export type HitClass = "kick" | "snare" | "hat" | "open_hat" | "clap" | "tom" | "other";

export interface PercussionSketch {
  kind: "percussion";
  bpm: number;
  meter: [number, number];
  bars: number;
  /** Steps per bar used for quantization, e.g. 16. */
  grid: number;
  hits: { bar: number; step: number; label: HitClass; confidence: number; velocity: number }[];
  /** 0 = straight; detected from timing offsets. */
  swing: number;
  /** Ready-to-use pattern code for the deterministic part, e.g. `s("bd ~ hh ~ sd ~ hh hh")`. */
  notation: string;
}

export interface MelodySketch {
  kind: "melody";
  bpm: number;
  meter: [number, number];
  bars: number;
  notes: { start: Beats; duration: Beats; pitch: number; confidence: number }[];
  detectedKey?: string;
  notation: string;
}

/** A non-musical noise to imitate ("whoosh", "zap", "wub"). */
export interface SoundSketch {
  kind: "sound";
  durationSec: number;
  timbre: TimbreDescriptor;
  /** What the user called it, if they said ("like a laser"). */
  userLabel?: string;
}

export interface TimbreDescriptor {
  /** 0..1, from spectral centroid. */
  brightness: number;
  /** 0..1, from spectral flatness / zero-crossing rate. */
  noisiness: number;
  pitchContour: "none" | "flat" | "rising" | "falling" | "wobble";
  startHz?: number;
  endHz?: number;
  wobbleRateHz?: number;
  attackMs: number;
  decayMs: number;
  /** Plain-language summary for the AI, e.g. ["bright", "noisy", "falling", "short"]. */
  words: string[];
}
