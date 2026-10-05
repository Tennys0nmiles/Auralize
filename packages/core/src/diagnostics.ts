import type { SourceSpan } from "./source";

export interface Diagnostic {
  severity: "error" | "warning" | "info";
  message: string;
  span?: SourceSpan;
  /** Short fix suggestion, e.g. "did you mean `lpf`?". Fed back to the AI in the repair loop. */
  hint?: string;
}
