type Rule = {
  required?: boolean; minLength?: number; maxLength?: number; pattern?: string;
  matches?: string; min?: number; max?: number; message?: string;
};
type Values = Record<string, any>;
type SubmitResult = { ok: true; result: unknown } | { ok: false; errors: Record<string, string> };

// independent approach: a single immutable state object replaced by an update() helper that
// notifies only when the serialised state changed
function createForm({ initialValues, rules }: { initialValues: Values; rules: Record<string, Rule[]> }) {
  type FormState = { initial: Values; values: Values; touched: string[]; submitted: boolean; submitting: boolean; server: Record<string, string> };
  let st: FormState = { initial: { ...initialValues }, values: { ...initialValues }, touched: [], submitted: false, submitting: false, server: {} };
  let subs: Array<() => void> = [];
  const update = (patch: Partial<FormState>) => {
    const next = { ...st, ...patch };
    const changed = JSON.stringify(next) !== JSON.stringify(st);
    st = next;
    if (changed) subs.slice().forEach((fn) => fn());
  };
  const blank = (v: unknown) => v == null || (typeof v === "string" && v.trim().length === 0);
  const messageFor = (field: string, r: Rule, v: any, vals: Values): string | undefined => {
    const msg = (fallback: string) => r.message ?? fallback;
    if (r.required === true) return blank(v) ? msg(`${field} is required`) : undefined;
    if (blank(v)) return undefined;
    const text = `${v}`;
    if (typeof r.minLength === "number" && text.length < r.minLength) return msg(`${field} must be at least ${r.minLength} characters`);
    if (typeof r.maxLength === "number" && text.length > r.maxLength) return msg(`${field} must be at most ${r.maxLength} characters`);
    if (typeof r.pattern === "string" && !new RegExp(r.pattern).test(text)) return msg(`${field} is invalid`);
    if (typeof r.matches === "string" && v !== vals[r.matches]) return msg(`${field} must match ${r.matches}`);
    if (typeof r.min === "number" || typeof r.max === "number") {
      const num = Number(v);
      if (num !== num) return `${field} must be a number`;
      if (typeof r.min === "number" && num < r.min) return msg(`${field} must be >= ${r.min}`);
      if (typeof r.max === "number" && num > r.max) return msg(`${field} must be <= ${r.max}`);
    }
    return undefined;
  };
  const allErrors = (vals: Values): Record<string, string> => {
    const result: Record<string, string> = {};
    for (const [field, list] of Object.entries(rules)) {
      const hit = list.map((r) => messageFor(field, r, vals[field], vals)).find((m) => m !== undefined);
      if (hit !== undefined) result[field] = hit;
    }
    return result;
  };
  return {
    getValues: (): Values => ({ ...st.values }),
    setValue(field: string, value: unknown): void {
      if (st.values[field] === value) return;
      const server = Object.fromEntries(Object.entries(st.server).filter(([k]) => k !== field));
      update({ values: { ...st.values, [field]: value }, server });
    },
    blur(field: string): void {
      if (!st.touched.includes(field)) update({ touched: [...st.touched, field] });
    },
    getErrors(): Record<string, string> {
      const validation = allErrors(st.values);
      const visible: Record<string, string> = {};
      const order = Object.keys(rules).concat(Object.keys(st.server).filter((k) => !(k in rules)));
      for (const f of order) {
        if (st.server[f] !== undefined) visible[f] = st.server[f];
        else if (validation[f] !== undefined && (st.submitted || st.touched.includes(f))) visible[f] = validation[f];
      }
      return visible;
    },
    isValid: (): boolean => Object.keys(allErrors(st.values)).length === 0,
    isDirty: (): boolean => {
      const keys = new Set([...Object.keys(st.initial), ...Object.keys(st.values)]);
      return [...keys].some((k) => st.values[k] !== st.initial[k]);
    },
    isSubmitting: (): boolean => st.submitting,
    async submit(onSubmit: (values: Values) => Promise<unknown>): Promise<SubmitResult> {
      const errors = allErrors(st.values);
      if (Object.keys(errors).length > 0) {
        update({ submitted: true });
        return { ok: false, errors };
      }
      update({ submitted: true, submitting: true });
      let outcome: SubmitResult;
      try {
        outcome = { ok: true, result: await onSubmit({ ...st.values }) };
      } catch (err: any) {
        if (err && typeof err.fieldErrors === "object" && err.fieldErrors !== null) {
          update({ submitting: false, server: { ...err.fieldErrors } });
          return { ok: false, errors: { ...err.fieldErrors } };
        }
        update({ submitting: false });
        throw err;
      }
      update({ submitting: false });
      return outcome;
    },
    reset(nextInitial?: Values): void {
      const init = nextInitial ? { ...nextInitial } : st.initial;
      st = { ...st };
      const before = JSON.stringify(st);
      st = { initial: init, values: { ...init }, touched: [], submitted: false, submitting: false, server: {} };
      subs.slice().forEach((fn) => fn());
      void before;
    },
    subscribe(listener: () => void): () => void {
      const own = () => listener();
      subs.push(own);
      return () => { subs = subs.filter((s) => s !== own); };
    },
  };
}
