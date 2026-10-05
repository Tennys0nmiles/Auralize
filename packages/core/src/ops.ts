import type { SongSettings, TrackId, TrackMix } from "./project";
import type { SourceSpan } from "./source";

/**
 * Every change to a project is one of these. The AI, the mic pipeline and UI gestures all
 * produce ops; ops are validated by compiling the result before they are applied. This gives
 * undo/redo, history and reviewable diffs for free.
 */
export type ProjectOp =
  | { op: "add_track"; name: string; code: string; color?: string; id?: TrackId }
  | { op: "remove_track"; trackId: TrackId }
  | { op: "rename_track"; trackId: TrackId; name: string }
  /** Replace a track's whole code. Prefer the smaller edits below. */
  | { op: "replace_code"; trackId: TrackId; code: string }
  /** Exact find-and-replace; `find` must occur exactly once in the track's code. */
  | { op: "edit_code"; trackId: TrackId; find: string; replace: string }
  /** Replace an exact span, e.g. a note the user clicked. */
  | { op: "edit_span"; span: SourceSpan; text: string }
  | { op: "set_song_code"; code: string }
  | { op: "set_settings"; settings: Partial<SongSettings> }
  | { op: "set_mix"; trackId: TrackId; mix: Partial<TrackMix> };

export type OpAuthor = "user" | "ai" | "vocal";

/** A group of ops applied (and undone) together. */
export interface OpBatch {
  id: string;
  author: OpAuthor;
  /** Human-readable summary, e.g. "Bass: offbeat rhythm in chorus". */
  label: string;
  ops: ProjectOp[];
}
