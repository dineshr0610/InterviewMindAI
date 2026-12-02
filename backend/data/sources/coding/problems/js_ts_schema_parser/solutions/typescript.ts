type Issue = { path: (string | number)[]; message: string };
type SafeResult<T> = { success: true; data: T } | { success: false; issues: Issue[] };

class SchemaError extends Error {
  issues: Issue[];
  constructor(issues: Issue[]) {
    super(issues.map((i) => `${i.path.join(".")}: ${i.message}`).join("; "));
    this.name = "SchemaError";
    this.issues = issues;
  }
}

type Kind = "string" | "number" | "boolean" | "literal" | "array" | "object" | "union";
type Check = { op: "min" | "max" | "int" | "regex"; arg?: number | string };
interface Def {
  kind: Kind;
  optional: boolean;
  nullable: boolean;
  hasDefault: boolean;
  defaultValue?: unknown;
  checks: Check[];
  trim: boolean;
  literal?: unknown;
  item?: Schema<any>;
  shape?: Record<string, Schema<any>>;
  members?: Schema<any>[];
}

const receivedKind = (x: unknown): string =>
  x === null ? "null" : Array.isArray(x) ? "array" : typeof x === "number" && Number.isNaN(x) ? "nan" : typeof x;

class Schema<T> {
  readonly def: Def;
  constructor(def: Def) {
    this.def = def;
  }
  private with(patch: Partial<Def>): Schema<any> {
    return new Schema({ ...this.def, ...patch, checks: patch.checks ?? this.def.checks.slice() });
  }
  optional(): Schema<T | undefined> { return this.with({ optional: true }); }
  nullable(): Schema<T | null> { return this.with({ nullable: true }); }
  default(value: T): Schema<T> { return this.with({ hasDefault: true, defaultValue: value }); }
  min(n: number): Schema<T> { return this.with({ checks: [...this.def.checks, { op: "min", arg: n }] }); }
  max(n: number): Schema<T> { return this.with({ checks: [...this.def.checks, { op: "max", arg: n }] }); }
  int(): Schema<T> { return this.with({ checks: [...this.def.checks, { op: "int" }] }); }
  regex(pattern: string): Schema<T> { return this.with({ checks: [...this.def.checks, { op: "regex", arg: pattern }] }); }
  trim(): Schema<T> { return this.with({ trim: true }); }

  run(x: unknown, path: (string | number)[], issues: Issue[]): unknown {
    const d = this.def;
    if (x === undefined) {
      if (d.hasDefault) return d.defaultValue;
      if (d.optional) return undefined;
      issues.push({ path, message: "Required" });
      return undefined;
    }
    if (x === null && d.nullable) return null;
    const typeIssue = (expected: string) => issues.push({ path, message: `Expected ${expected}, received ${receivedKind(x)}` });
    switch (d.kind) {
      case "string": {
        if (typeof x !== "string") { typeIssue("string"); return undefined; }
        const v = d.trim ? x.trim() : x;
        for (const c of d.checks) {
          if (c.op === "min" && v.length < (c.arg as number)) issues.push({ path, message: `Must be at least ${c.arg} characters` });
          if (c.op === "max" && v.length > (c.arg as number)) issues.push({ path, message: `Must be at most ${c.arg} characters` });
          if (c.op === "regex" && !new RegExp(c.arg as string).test(v)) issues.push({ path, message: "Invalid format" });
        }
        return v;
      }
      case "number": {
        if (typeof x !== "number" || Number.isNaN(x)) { typeIssue("number"); return undefined; }
        for (const c of d.checks) {
          if (c.op === "min" && x < (c.arg as number)) issues.push({ path, message: `Must be >= ${c.arg}` });
          if (c.op === "max" && x > (c.arg as number)) issues.push({ path, message: `Must be <= ${c.arg}` });
          if (c.op === "int" && !Number.isInteger(x)) issues.push({ path, message: "Expected integer" });
        }
        return x;
      }
      case "boolean":
        if (typeof x !== "boolean") { typeIssue("boolean"); return undefined; }
        return x;
      case "literal":
        if (x !== d.literal) { issues.push({ path, message: `Expected literal ${JSON.stringify(d.literal)}` }); return undefined; }
        return x;
      case "array": {
        if (!Array.isArray(x)) { typeIssue("array"); return undefined; }
        for (const c of d.checks) {
          if (c.op === "min" && x.length < (c.arg as number)) issues.push({ path, message: `Must contain at least ${c.arg} items` });
          if (c.op === "max" && x.length > (c.arg as number)) issues.push({ path, message: `Must contain at most ${c.arg} items` });
        }
        return x.map((item, i) => d.item!.run(item, [...path, i], issues));
      }
      case "object": {
        if (typeof x !== "object" || x === null || Array.isArray(x)) { typeIssue("object"); return undefined; }
        const out: Record<string, unknown> = {};
        for (const key of Object.keys(d.shape!)) {
          const v = d.shape![key].run((x as Record<string, unknown>)[key], [...path, key], issues);
          if (v !== undefined) out[key] = v;
        }
        return out;
      }
      case "union": {
        for (const m of d.members!) {
          const scratch: Issue[] = [];
          const v = m.run(x, path, scratch);
          if (scratch.length === 0) return v;
        }
        issues.push({ path, message: "No union member matched" });
        return undefined;
      }
    }
  }

  safeParse(x: unknown): SafeResult<T> {
    const issues: Issue[] = [];
    const data = this.run(x, [], issues) as T;
    return issues.length ? { success: false, issues } : { success: true, data };
  }

  parse(x: unknown): T {
    const r = this.safeParse(x);
    if (!r.success) throw new SchemaError(r.issues);
    return r.data;
  }
}

const base = (kind: Kind, extra: Partial<Def> = {}): Def => ({ kind, optional: false, nullable: false, hasDefault: false, checks: [], trim: false, ...extra });

const s = {
  string: (): Schema<string> => new Schema(base("string")),
  number: (): Schema<number> => new Schema(base("number")),
  boolean: (): Schema<boolean> => new Schema(base("boolean")),
  literal: <V extends string | number | boolean>(value: V): Schema<V> => new Schema(base("literal", { literal: value })),
  array: <T>(item: Schema<T>): Schema<T[]> => new Schema(base("array", { item })),
  object: <Shape extends Record<string, Schema<any>>>(shape: Shape): Schema<{ [K in keyof Shape]: any }> => new Schema(base("object", { shape })),
  union: <T>(members: Schema<T>[]): Schema<T> => new Schema(base("union", { members })),
};
