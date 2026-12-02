function createForm({ initialValues, rules }) {
  let initial = { ...initialValues };
  let values = { ...initial };
  let touched = new Set();
  let submitted = false;
  let submitting = false;
  let serverErrors = {};
  const listeners = new Set();
  const notify = () => { for (const l of [...listeners]) l(); };
  const isEmpty = (v) => v === undefined || v === null || (typeof v === "string" ? v.trim() === "" : false);

  const checkRule = (field, rule, v) => {
    if (rule.required) return isEmpty(v) ? rule.message || field + " is required" : null;
    if (isEmpty(v)) return null;
    const s = String(v);
    if (rule.minLength !== undefined && s.length < rule.minLength) return rule.message || field + " must be at least " + rule.minLength + " characters";
    if (rule.maxLength !== undefined && s.length > rule.maxLength) return rule.message || field + " must be at most " + rule.maxLength + " characters";
    if (rule.pattern !== undefined && !new RegExp(rule.pattern).test(s)) return rule.message || field + " is invalid";
    if (rule.matches !== undefined && v !== values[rule.matches]) return rule.message || field + " must match " + rule.matches;
    if (rule.min !== undefined || rule.max !== undefined) {
      const n = Number(v);
      if (Number.isNaN(n)) return field + " must be a number";
      if (rule.min !== undefined && n < rule.min) return rule.message || field + " must be >= " + rule.min;
      if (rule.max !== undefined && n > rule.max) return rule.message || field + " must be <= " + rule.max;
    }
    return null;
  };
  const validate = () => {
    const errs = {};
    for (const field of Object.keys(rules)) {
      for (const rule of rules[field]) {
        const msg = checkRule(field, rule, values[field]);
        if (msg) { errs[field] = msg; break; }
      }
    }
    return errs;
  };

  return {
    getValues: () => ({ ...values }),
    setValue(field, value) {
      if (values[field] === value) return;
      values = { ...values, [field]: value };
      if (field in serverErrors) { serverErrors = { ...serverErrors }; delete serverErrors[field]; }
      notify();
    },
    blur(field) {
      if (touched.has(field)) return;
      touched.add(field);
      notify();
    },
    getErrors() {
      const errs = validate();
      const out = {};
      const fields = [...Object.keys(rules), ...Object.keys(serverErrors).filter((f) => !(f in rules))];
      for (const f of fields) {
        if (f in serverErrors) out[f] = serverErrors[f];
        else if (f in errs && (submitted || touched.has(f))) out[f] = errs[f];
      }
      return out;
    },
    isValid: () => Object.keys(validate()).length === 0,
    isDirty: () => Object.keys({ ...initial, ...values }).some((k) => values[k] !== initial[k]),
    isSubmitting: () => submitting,
    async submit(onSubmit) {
      const wasSubmitted = submitted;
      submitted = true;
      const errs = validate();
      if (Object.keys(errs).length) {
        if (!wasSubmitted) notify();
        return { ok: false, errors: errs };
      }
      submitting = true;
      notify();
      try {
        const result = await onSubmit({ ...values });
        return { ok: true, result };
      } catch (e) {
        if (e && e.fieldErrors && typeof e.fieldErrors === "object") {
          serverErrors = { ...e.fieldErrors };
          return { ok: false, errors: { ...e.fieldErrors } };
        }
        throw e;
      } finally {
        submitting = false;
        notify();
      }
    },
    reset(nextInitial) {
      if (nextInitial) initial = { ...nextInitial };
      values = { ...initial };
      touched = new Set();
      submitted = false;
      serverErrors = {};
      notify();
    },
    subscribe(listener) {
      const wrapper = () => listener();
      listeners.add(wrapper);
      return () => listeners.delete(wrapper);
    },
  };
}
