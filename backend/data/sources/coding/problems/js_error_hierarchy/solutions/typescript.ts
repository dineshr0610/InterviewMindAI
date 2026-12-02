interface AppErrorOptions {
  code?: string;
  cause?: unknown;
}

// independent approach: the name comes from this.constructor.name, toJSON is overridden per class,
// and causeChain is recursive with an explicit visited array
class AppError extends Error {
  code: string;

  constructor(message: string, { code = "APP_ERROR", cause }: AppErrorOptions = {}) {
    super(message);
    if (cause !== undefined) {
      Object.defineProperty(this, "cause", { value: cause, writable: true, configurable: true, enumerable: false });
    }
    Object.defineProperty(this, "name", { value: this.constructor.name, writable: true, configurable: true, enumerable: false });
    this.code = code;
  }

  toJSON(): Record<string, unknown> {
    return { name: this.name, code: this.code, message: this.message };
  }
}

class HttpError extends AppError {
  status: number;

  constructor(status: number, message: string, options: AppErrorOptions = {}) {
    super(message, { cause: options.cause, code: options.code ?? `HTTP_${status}` });
    this.status = status;
  }

  toJSON(): Record<string, unknown> {
    return { ...super.toJSON(), status: this.status };
  }
}

class NotFoundError extends HttpError {
  constructor(resource: string) {
    super(404, `${resource} not found`, { code: "NOT_FOUND" });
  }
}

class ValidationError extends AppError {
  fields: Record<string, string>;

  constructor(fields: Record<string, string>) {
    super(`invalid: ${Object.keys(fields).join(", ")}`, { code: "VALIDATION" });
    this.fields = Object.assign({}, fields);
  }

  toJSON(): Record<string, unknown> {
    return { ...super.toJSON(), fields: Object.assign({}, this.fields) };
  }
}

function toResponse(err: unknown): { status: number; body: Record<string, unknown> } {
  if (!(err instanceof AppError)) {
    return { status: 500, body: { name: "InternalError", code: "INTERNAL", message: "Internal Server Error" } };
  }
  const status = err instanceof ValidationError ? 422 : err instanceof HttpError ? err.status : 500;
  return { status, body: err.toJSON() };
}

function causeChain(err: unknown, visited: unknown[] = []): string[] {
  if (visited.includes(err)) return [];
  visited.push(err);
  const label = err instanceof Error ? err.name : String(err);
  const next = typeof err === "object" && err !== null ? (err as { cause?: unknown }).cause : undefined;
  return next === undefined ? [label] : [label, ...causeChain(next, visited)];
}
