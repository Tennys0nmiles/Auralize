/**
 * The only seam that talks to a language model. Adapters (decision D2) implement this:
 * manual copy/paste, BYOK cloud APIs, a local model, or a hosted proxy. The MCP path is the
 * inverse (an external AI app calls us) and lives in the desktop shell, not here.
 */
export interface ModelProvider {
  readonly id: string;
  readonly label: string;
  readonly capabilities: ProviderCapabilities;
  generate(request: GenerateRequest, signal?: AbortSignal): AsyncIterable<GenerateEvent>;
}

export interface ProviderCapabilities {
  /** Native tool calling. Without it the composer asks for a fenced JSON block of ops instead. */
  toolCalls: boolean;
  streaming: boolean;
  /** Provider can reuse a static prompt prefix cheaply (prompt caching). */
  prefixCaching: boolean;
  maxContextTokens?: number;
}

export type JsonSchema = Record<string, unknown>;

export interface ToolSpec {
  name: string;
  description: string;
  inputSchema: JsonSchema;
}

export type ChatPart =
  | { type: "text"; text: string }
  | { type: "tool_call"; id: string; name: string; input: unknown }
  | { type: "tool_result"; callId: string; output: string; isError?: boolean };

export interface ChatMessage {
  role: "user" | "assistant";
  content: ChatPart[];
}

export interface GenerateRequest {
  /** Static, identical across calls (spec, rules, sound list): the cacheable prefix. */
  system: string;
  tools: ToolSpec[];
  /** Volatile: project snapshot, instruction, prior turns. */
  messages: ChatMessage[];
  maxOutputTokens?: number;
}

export interface TokenUsage {
  inputTokens: number;
  outputTokens: number;
  cachedInputTokens?: number;
}

export type GenerateEvent =
  | { type: "text"; delta: string }
  | { type: "tool_call"; id: string; name: string; input: unknown }
  | {
      type: "done";
      stopReason: "end" | "tool_calls" | "length" | "refused" | "other";
      usage?: TokenUsage;
    }
  | { type: "error"; message: string; retryable: boolean };
