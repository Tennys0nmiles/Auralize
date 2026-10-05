import type {
  Diagnostic,
  DocId,
  EffectSpec,
  Project,
  Score,
  ScoreEvent,
  Section,
  SongSettings,
  TrackId,
} from "@auralize/core";
import type { Program } from "./ast";

export type * from "./ast";

export interface CodeDocument {
  doc: DocId;
  text: string;
}

export interface ParseResult {
  program?: Program;
  diagnostics: Diagnostic[];
}

export interface EvalContext {
  settings: SongSettings;
  trackId: TrackId;
  /** Project seed; seeded operators derive per-track, per-bar seeds from it. */
  seed: number;
  /** Bars to unroll the track's pattern over (from the arrangement or settings). */
  bars: { start: number; end: number; section?: string }[];
  limits: EvalLimits;
}

/** Guards against runaway patterns ("hh*100000"). Exceeding a limit is an error diagnostic. */
export interface EvalLimits {
  maxEventsPerTrack: number;
  maxEvalMillis: number;
}

export interface TrackEvalResult {
  events: ScoreEvent[];
  effects: EffectSpec[];
  diagnostics: Diagnostic[];
}

export interface SongEvalResult {
  sections: Section[];
  /** Which bars each track plays, by track name. */
  trackBars: Record<string, { start: number; end: number; section?: string }[]>;
  diagnostics: Diagnostic[];
}

export interface CompileResult {
  /** Present even with errors in some tracks; failing tracks keep their last good events. */
  score: Score;
  diagnostics: Diagnostic[];
  ok: boolean;
}

/** Signature info for the editor, autocomplete and the AI spec. */
export interface BuiltinDoc {
  name: string;
  kind: "function" | "method";
  signature: string;
  summary: string;
  example: string;
}

/**
 * The pattern language as a service. Pure: no DOM, no I/O, no eval.
 * Implementations interpret the AST against a whitelist of builtins.
 */
export interface LanguageService {
  readonly version: string;
  parse(doc: CodeDocument): ParseResult;
  evaluateTrack(program: Program, ctx: EvalContext): TrackEvalResult;
  evaluateSong(program: Program, settings: SongSettings, trackNames: string[]): SongEvalResult;
  /** Parse + evaluate everything into one Score. Used for playback and to validate proposed ops. */
  compile(project: Project, previous?: Score): CompileResult;
  builtins(): BuiltinDoc[];
  /** The language spec as plain text, for AI context. Must stay in sync with docs/LANGUAGE.md. */
  specText(): string;
}
