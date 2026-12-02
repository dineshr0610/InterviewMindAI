interface El {
  tag: string;
  attrs?: Record<string, string>;
  children?: El[];
}

// independent approach: a character-level tokenizer producing tokens, a recursive-descent parser
// into plain data, and left-to-right evaluation by expanding candidate sets
type Simple =
  | { k: "any" } | { k: "tag"; v: string } | { k: "id"; v: string } | { k: "cls"; v: string }
  | { k: "attr"; name: string; op: string | null; v: string }
  | { k: "first" } | { k: "last" } | { k: "nth"; n: number } | { k: "not"; inner: Simple[] };
type Complex = { compounds: Simple[][]; combs: string[] };

function querySelectorAll(root: El, selector: string): number[] {
  type Info = { el: El; idx: number; parent: Info | null; sibs: Info[]; at: number; kids: Info[] };
  const all: Info[] = [];
  const build = (el: El, parent: Info | null, sibs: Info[], at: number): Info => {
    const me: Info = { el, idx: all.length, parent, sibs, at, kids: [] };
    all.push(me);
    (el.children ?? []).forEach((c, i) => me.kids.push(build(c, me, me.kids, i)));
    return me;
  };
  build(root, null, [], 0);

  const isIdentStart = (c: string | undefined) => c !== undefined && /[A-Za-z_]/.test(c);
  const isIdentChar = (c: string | undefined) => c !== undefined && /[\w-]/.test(c);

  class Parser {
    pos = 0;
    text: string;
    constructor(text: string) { this.text = text; }
    peek(): string | undefined { return this.text[this.pos]; }
    fail(why: string): never { throw new SyntaxError(why); }
    ident(): string {
      if (!isIdentStart(this.peek())) this.fail("identifier expected");
      const start = this.pos;
      while (isIdentChar(this.peek())) this.pos++;
      return this.text.slice(start, this.pos);
    }
    skipSpaces(): boolean {
      const start = this.pos;
      while (this.peek() !== undefined && /\s/.test(this.peek()!)) this.pos++;
      return this.pos > start;
    }
    compound(allowNot: boolean): Simple[] {
      const out: Simple[] = [];
      if (this.peek() === "*") { this.pos++; out.push({ k: "any" }); }
      else if (this.peek() !== undefined && /[A-Za-z]/.test(this.peek()!)) out.push({ k: "tag", v: this.ident().toLowerCase() });
      for (;;) {
        const c = this.peek();
        if (c === "#") { this.pos++; out.push({ k: "id", v: this.ident() }); }
        else if (c === ".") { this.pos++; out.push({ k: "cls", v: this.ident() }); }
        else if (c === "*" ) { this.pos++; out.push({ k: "any" }); }
        else if (c === "[") {
          this.pos++;
          const name = this.ident();
          let op: string | null = null;
          let v = "";
          const c2 = this.peek();
          if (c2 === "=") { op = "="; this.pos++; }
          else if ((c2 === "^" || c2 === "$" || c2 === "*") && this.text[this.pos + 1] === "=") { op = c2 + "="; this.pos += 2; }
          if (op !== null) {
            if (this.peek() === '"') {
              const end = this.text.indexOf('"', this.pos + 1);
              if (end < 0) this.fail("unterminated string");
              v = this.text.slice(this.pos + 1, end);
              this.pos = end + 1;
            } else {
              const start = this.pos;
              while (this.peek() !== undefined && !/[\]\s"]/.test(this.peek()!)) this.pos++;
              v = this.text.slice(start, this.pos);
            }
          }
          if (this.peek() !== "]") this.fail("] expected");
          this.pos++;
          out.push({ k: "attr", name, op, v });
        } else if (c === ":") {
          this.pos++;
          const name = this.ident();
          if (name === "first-child") out.push({ k: "first" });
          else if (name === "last-child") out.push({ k: "last" });
          else if (name === "nth-child") {
            if (this.peek() !== "(") this.fail("( expected");
            this.pos++;
            this.skipSpaces();
            const start = this.pos;
            while (this.peek() !== undefined && /\d/.test(this.peek()!)) this.pos++;
            const digits = this.text.slice(start, this.pos);
            this.skipSpaces();
            if (!/^[1-9]\d*$/.test(digits) || this.peek() !== ")") this.fail("bad nth-child");
            this.pos++;
            out.push({ k: "nth", n: parseInt(digits, 10) });
          } else if (name === "not") {
            if (!allowNot) this.fail("nested not");
            if (this.peek() !== "(") this.fail("( expected");
            this.pos++;
            this.skipSpaces();
            const inner = this.compound(false);
            this.skipSpaces();
            if (this.peek() !== ")") this.fail(") expected");
            this.pos++;
            out.push({ k: "not", inner });
          } else this.fail("unknown pseudo");
        } else break;
      }
      if (out.length === 0) this.fail("empty compound");
      return out;
    }
    complex(): Complex {
      this.skipSpaces();
      const compounds = [this.compound(true)];
      const combs: string[] = [];
      for (;;) {
        const hadSpace = this.skipSpaces();
        const c = this.peek();
        if (c === undefined || c === ",") break;
        let comb = " ";
        if (c === ">" || c === "+" || c === "~") { comb = c; this.pos++; this.skipSpaces(); }
        else if (!hadSpace) this.fail("unexpected character");
        combs.push(comb);
        compounds.push(this.compound(true));
      }
      return { compounds, combs };
    }
    list(): Complex[] {
      const out = [this.complex()];
      while (this.peek() === ",") { this.pos++; out.push(this.complex()); }
      if (this.pos !== this.text.length) this.fail("trailing input");
      return out;
    }
  }

  const test = (s: Simple, x: Info): boolean => {
    const attrs = x.el.attrs ?? {};
    switch (s.k) {
      case "any": return true;
      case "tag": return x.el.tag.toLowerCase() === s.v;
      case "id": return attrs.id === s.v;
      case "cls": return (attrs.class ?? "").split(" ").filter(Boolean).includes(s.v);
      case "attr": {
        if (!(s.name in attrs)) return false;
        const v = String(attrs[s.name]);
        if (s.op === null) return true;
        if (s.op === "=") return v === s.v;
        if (s.v.length === 0) return false;
        return s.op === "^=" ? v.startsWith(s.v) : s.op === "$=" ? v.endsWith(s.v) : v.includes(s.v);
      }
      case "first": return x.parent !== null && x.at === 0;
      case "last": return x.parent !== null && x.at === x.sibs.length - 1;
      case "nth": return x.parent !== null && x.at + 1 === s.n;
      case "not": return !s.inner.every((t) => test(t, x));
    }
  };
  const matches = (compound: Simple[], x: Info) => compound.every((s) => test(s, x));

  const descendants = (x: Info): Info[] => {
    const out: Info[] = [];
    const stack = [...x.kids].reverse();
    while (stack.length) {
      const n = stack.pop()!;
      out.push(n);
      for (let i = n.kids.length - 1; i >= 0; i--) stack.push(n.kids[i]);
    }
    return out;
  };

  const evaluate = (cx: Complex): Set<number> => {
    let current = all.filter((x) => matches(cx.compounds[0], x));
    for (let i = 0; i < cx.combs.length; i++) {
      const next = new Map<number, Info>();
      for (const x of current) {
        let cands: Info[];
        switch (cx.combs[i]) {
          case ">": cands = x.kids; break;
          case "+": cands = x.parent && x.at + 1 < x.sibs.length ? [x.sibs[x.at + 1]] : []; break;
          case "~": cands = x.parent ? x.sibs.slice(x.at + 1) : []; break;
          default: cands = descendants(x);
        }
        for (const c of cands) if (!next.has(c.idx) && matches(cx.compounds[i + 1], c)) next.set(c.idx, c);
      }
      current = [...next.values()];
    }
    return new Set(current.map((x) => x.idx));
  };

  const parsed = new Parser(selector).list();
  const hit = new Set<number>();
  for (const cx of parsed) for (const i of evaluate(cx)) hit.add(i);
  return [...hit].sort((a, b) => a - b);
}
