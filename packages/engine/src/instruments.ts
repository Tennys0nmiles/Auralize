import type { SoundRef } from "@auralize/core";

export interface ParamDef {
  name: string;
  min: number;
  max: number;
  default: number;
  unit?: "hz" | "s" | "db" | "linear";
}

/** A playable sound. The description is also shown to the AI so it can pick sounds by character. */
export interface InstrumentDef {
  name: SoundRef;
  kind: "drum" | "synth" | "sampler";
  /** e.g. "warm FM bass, short decay, good for 808-style lines". */
  description: string;
  tags: string[];
  params: ParamDef[];
  pitched: boolean;
}

/** Maps language sound names to backend instruments (naming scheme: decision D4). */
export interface InstrumentRegistry {
  resolve(sound: SoundRef): InstrumentDef | undefined;
  list(): InstrumentDef[];
  /** For "did you mean" diagnostics. */
  suggest(unknown: string, max?: number): SoundRef[];
}
