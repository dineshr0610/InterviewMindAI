class AppError extends Error {
  constructor(message, { code = "APP_ERROR", cause } = {}) {
    super(message, cause === undefined ? undefined : { cause });
    this.name = new.target.name;
    this.code = code;
  }

  toJSON() {
    const out = { name: this.name, code: this.code, message: this.message };
    if (this instanceof HttpError) out.status = this.status;
    if (this instanceof ValidationError) out.fields = { ...this.fields };
    return out;
  }
}

class HttpError extends AppError {
  constructor(status, message, options = {}) {
    super(message, { code: "HTTP_" + status, ...options });
    this.status = status;
  }
}

class NotFoundError extends HttpError {
  constructor(resource) {
    super(404, resource + " not found", { code: "NOT_FOUND" });
  }
}

class ValidationError extends AppError {
  constructor(fields) {
    super("invalid: " + Object.keys(fields).join(", "), { code: "VALIDATION" });
    this.fields = { ...fields };
  }
}

function toResponse(err) {
  if (err instanceof ValidationError) return { status: 422, body: err.toJSON() };
  if (err instanceof HttpError) return { status: err.status, body: err.toJSON() };
  if (err instanceof AppError) return { status: 500, body: err.toJSON() };
  return { status: 500, body: { name: "InternalError", code: "INTERNAL", message: "Internal Server Error" } };
}

function causeChain(err) {
  const out = [];
  const seen = new Set();
  let cur = err;
  while (true) {
    if (seen.has(cur)) break;
    seen.add(cur);
    out.push(cur instanceof Error ? cur.name : String(cur));
    if (cur === null || typeof cur !== "object" || !("cause" in cur) || cur.cause === undefined) break;
    cur = cur.cause;
  }
  return out;
}
