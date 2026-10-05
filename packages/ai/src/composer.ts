import type { Diagnostic, OpBatch, Project, SourceSpan, TrackId, VocalSketch } from "@auralize/core";
import type { ChatMessage, ModelProvider, TokenUsage } from "./provider";

export interface ComposeRequest {
  project: Project;
  /** What the user typed or said. */
  instruction: string;
  /** Narrows the edit: a selected track, or an exact span the user clicked. */
  focus?: { trackId?: TrackId; span?: SourceSpan };
  vocal?: VocalSketch;
  /** Earlier turns of this conversation, for follow-ups like "a bit slower". */
  history?: ChatMessage[];
}

export type ComposeEvent =
  | { type: "message"; text: string }
  | { type: "op_proposed"; batch: OpBatch }
  | { type: "repair"; round: number; diagnostics: Diagnostic[] }
  | { type: "usage"; usage: TokenUsage }
  | { type: "done"; batch?: OpBatch; diagnostics: Diagnostic[] }
  | { type: "error"; message: string };

export interface ComposerConfig {
  /** Max times compile errors are sent back to the model before giving up. */
  maxRepairRounds: number;
  /** Decision D7. */
  applyMode: "review" | "auto";
  /** "focused" sends only focused tracks in full and summarizes the rest (cheaper). */
  context: "focused" | "whole_project";
}

/**
 * Turns an instruction into one validated OpBatch: builds the context (static spec +
 * volatile snapshot), runs the tool loop with the given provider, compiles each proposed
 * op on a scratch copy, and feeds diagnostics back for repair.
 */
export interface Composer {
  compose(
    request: ComposeRequest,
    provider: ModelProvider,
    signal?: AbortSignal,
  ): AsyncIterable<ComposeEvent>;
}

/**
 * No-AI / any-chatbot mode: produce a self-contained prompt the user can paste into any
 * assistant, then parse the reply (a fenced JSON block of ops) back into a batch.
 */
export interface ManualBridge {
  buildPrompt(request: ComposeRequest): string;
  parseReply(reply: string, request: ComposeRequest): { batch?: OpBatch; diagnostics: Diagnostic[] };
}
