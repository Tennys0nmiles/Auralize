import type { SourceSpan } from "@auralize/core";

/**
 * AST for the pattern language. Every node keeps its span: this is what lets a note in the
 * track view point back to exact characters of code.
 */
interface NodeBase {
  span: SourceSpan;
}

export interface Program extends NodeBase {
  kind: "Program";
  body: Statement[];
}

export type Statement = ConstDecl | ExprStatement;

export interface ConstDecl extends NodeBase {
  kind: "ConstDecl";
  name: Identifier;
  value: Expr;
}

export interface ExprStatement extends NodeBase {
  kind: "ExprStatement";
  expr: Expr;
}

export type Expr =
  | Identifier
  | NumberLit
  | StringLit
  | ArrayLit
  | ObjectLit
  | Call
  | MethodCall
  | Unary;

export interface Identifier extends NodeBase {
  kind: "Identifier";
  name: string;
}

export interface NumberLit extends NodeBase {
  kind: "NumberLit";
  value: number;
}

/** A string literal. Strings passed to pattern functions are also parsed as mini-notation. */
export interface StringLit extends NodeBase {
  kind: "StringLit";
  value: string;
  /** Present once a consumer (note/s/n/chord/struct) has parsed the string. */
  mini?: MiniSequence;
}

export interface ArrayLit extends NodeBase {
  kind: "ArrayLit";
  items: Expr[];
}

export interface ObjectLit extends NodeBase {
  kind: "ObjectLit";
  entries: { key: Identifier | StringLit; value: Expr }[];
}

/** `note("c3 e3")`: callee must be a whitelisted function. */
export interface Call extends NodeBase {
  kind: "Call";
  callee: Identifier;
  args: Expr[];
}

/** `pattern.fast(2)`: method must be whitelisted for the receiver's type. */
export interface MethodCall extends NodeBase {
  kind: "MethodCall";
  receiver: Expr;
  method: Identifier;
  args: Expr[];
}

/** Only unary minus, for negative numbers and scale degrees. */
export interface Unary extends NodeBase {
  kind: "Unary";
  op: "-";
  arg: Expr;
}

// ---- mini-notation (inside strings) ----------------------------------------------------

export interface MiniSequence extends NodeBase {
  kind: "MiniSequence";
  steps: MiniStep[];
}

export type MiniStep =
  | MiniAtom
  | MiniRest
  | MiniGroup
  | MiniAlternation
  | MiniStack
  | MiniModified;

/** A note name, number, sound name or chord symbol; interpreted by the consuming function. */
export interface MiniAtom extends NodeBase {
  kind: "MiniAtom";
  text: string;
}

export interface MiniRest extends NodeBase {
  kind: "MiniRest";
}

/** `[a b]`: sub-sequence inside one step. */
export interface MiniGroup extends NodeBase {
  kind: "MiniGroup";
  seq: MiniSequence;
}

/** `<a b>`: one item per bar, in turn. */
export interface MiniAlternation extends NodeBase {
  kind: "MiniAlternation";
  items: MiniStep[];
}

/** `[a,b]`: layers played together. */
export interface MiniStack extends NodeBase {
  kind: "MiniStack";
  layers: MiniSequence[];
}

/** `a*n`, `a!n`, and later `a@n`, `a/n`, `a?`, `a(k,n)`. */
export interface MiniModified extends NodeBase {
  kind: "MiniModified";
  target: MiniStep;
  modifier:
    | { type: "fast"; factor: number }
    | { type: "replicate"; count: number }
    | { type: "weight"; weight: number }
    | { type: "slow"; factor: number }
    | { type: "degrade"; probability: number }
    | { type: "euclid"; hits: number; steps: number; rotate?: number };
}
