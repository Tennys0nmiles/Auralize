import type { ToolSpec } from "./provider";

/**
 * Tools offered to the model. Edit tools map 1:1 onto core ProjectOp; read tools let the
 * composer send a small, focused snapshot and fetch more only when needed (cost control).
 * Inputs are always schema-validated before use.
 */
export const COMPOSER_TOOLS: readonly ToolSpec[] = [
  {
    name: "add_track",
    description: "Create a new track with pattern-language code.",
    inputSchema: {
      type: "object",
      properties: { name: { type: "string" }, code: { type: "string" } },
      required: ["name", "code"],
      additionalProperties: false,
    },
  },
  {
    name: "edit_code",
    description:
      "Precise edit: replace an exact snippet of a track's code. `find` must occur exactly once. Prefer this over replace_code.",
    inputSchema: {
      type: "object",
      properties: {
        trackId: { type: "string" },
        find: { type: "string" },
        replace: { type: "string" },
      },
      required: ["trackId", "find", "replace"],
      additionalProperties: false,
    },
  },
  {
    name: "edit_span",
    description: "Replace the exact span the user selected (given in the request as focus).",
    inputSchema: {
      type: "object",
      properties: { text: { type: "string" } },
      required: ["text"],
      additionalProperties: false,
    },
  },
  {
    name: "replace_code",
    description: "Rewrite a track's whole code. Use only for large changes.",
    inputSchema: {
      type: "object",
      properties: { trackId: { type: "string" }, code: { type: "string" } },
      required: ["trackId", "code"],
      additionalProperties: false,
    },
  },
  {
    name: "remove_track",
    description: "Delete a track.",
    inputSchema: {
      type: "object",
      properties: { trackId: { type: "string" } },
      required: ["trackId"],
      additionalProperties: false,
    },
  },
  {
    name: "set_song_code",
    description: "Replace the arrangement code (sections and which tracks play in each).",
    inputSchema: {
      type: "object",
      properties: { code: { type: "string" } },
      required: ["code"],
      additionalProperties: false,
    },
  },
  {
    name: "set_settings",
    description: "Change tempo, meter, key or default length.",
    inputSchema: {
      type: "object",
      properties: {
        bpm: { type: "number" },
        meter: { type: "array", items: { type: "integer" }, minItems: 2, maxItems: 2 },
        key: { type: "string" },
        lengthBars: { type: "integer" },
      },
      additionalProperties: false,
    },
  },
  {
    name: "read_track",
    description: "Get the full code of a track that was only summarized in the snapshot.",
    inputSchema: {
      type: "object",
      properties: { trackId: { type: "string" } },
      required: ["trackId"],
      additionalProperties: false,
    },
  },
  {
    name: "find_sounds",
    description: "Search available sounds by character, e.g. 'warm bass', 'tight snare'.",
    inputSchema: {
      type: "object",
      properties: { query: { type: "string" }, max: { type: "integer" } },
      required: ["query"],
      additionalProperties: false,
    },
  },
];
