/** Identifies one code document in a project: the song code or one track's code. */
export type DocId = "song" | `track:${string}`;

/** A range of characters in a code document. UTF-16 offsets, end-exclusive. */
export interface SourceSpan {
  doc: DocId;
  start: number;
  end: number;
}
