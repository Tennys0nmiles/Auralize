import type { Beats, Score, TrackId, TrackMix, TrackScore } from "@auralize/core";
import type { InstrumentRegistry } from "./instruments";

export type Unsubscribe = () => void;

export interface Transport {
  play(from?: Beats): void;
  stop(): void;
  seek(position: Beats): void;
  /** null = no loop. */
  setLoop(range: { start: Beats; end: Beats } | null): void;
  setBpm(bpm: number): void;
  readonly playing: boolean;
  /** Current playhead in beats, for the UI cursor and token highlighting. */
  readonly position: Beats;
  onTick(listener: (position: Beats) => void): Unsubscribe;
}

/** Plain PCM, so exporters don't depend on a particular audio API. */
export interface RenderedAudio {
  sampleRate: number;
  channels: Float32Array[];
}

/**
 * Plays a compiled Score. One adapter per backend (decision D3): Web Audio library,
 * SuperSonic (WASM), or a native sidecar on desktop.
 */
export interface AudioEngine {
  readonly backend: string;
  readonly registry: InstrumentRegistry;
  readonly transport: Transport;
  /** Must be called from a user gesture in browsers/webviews (audio autoplay rules). */
  init(): Promise<void>;
  load(score: Score): Promise<void>;
  /** Swap one track's events while playing; takes effect at the next bar line. */
  updateTrack(track: TrackScore): void;
  setMix(trackId: TrackId, mix: TrackMix): void;
  /** Offline render for export; does not affect live playback. */
  render(range?: { start: Beats; end: Beats }): Promise<RenderedAudio>;
  dispose(): Promise<void>;
}
