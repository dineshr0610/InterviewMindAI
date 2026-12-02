class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;

  constructor(message: string, { status, code, details = null }: { status: number; code: string; details?: unknown }) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

type FetchLike = (url: string, init: { method: string; headers: Record<string, string>; body?: string }) => Promise<Response>;
interface ClientOptions {
  baseUrl: string;
  fetch: FetchLike;
  getToken?: () => string | null | undefined;
  onUnauthorized?: () => void;
}

// independent approach: URLSearchParams-free manual loop with a reduce, error parsing in a separate
// pure function, and the response classified before reading the body
function describeFailure(status: number, statusText: string, raw: string): { code: string; message: string; details: unknown } {
  let body: unknown = undefined;
  let jsonOk = true;
  try { body = JSON.parse(raw); } catch { jsonOk = false; }
  if (jsonOk) {
    const b = body as any;
    if (b !== null && typeof b === "object" && b.error !== null && typeof b.error === "object") {
      return { code: b.error.code ?? `HTTP_${status}`, message: b.error.message ?? (raw.trim().slice(0, 200) || statusText), details: body };
    }
    if (b !== null && typeof b === "object" && typeof b.message === "string") return { code: `HTTP_${status}`, message: b.message, details: body };
    const fallback = raw.trim().slice(0, 200);
    return { code: `HTTP_${status}`, message: fallback.length ? fallback : statusText, details: body };
  }
  const trimmed = raw.trim().slice(0, 200);
  return { code: `HTTP_${status}`, message: trimmed.length ? trimmed : statusText, details: null };
}

function createApiClient({ baseUrl, fetch, getToken, onUnauthorized }: ClientOptions) {
  let root = baseUrl;
  while (root.endsWith("/")) root = root.slice(0, -1);
  const queryString = (q: Record<string, unknown> | undefined): string => {
    const pairs = Object.keys(q ?? {}).reduce<string[]>((acc, key) => {
      const v = (q as Record<string, unknown>)[key];
      const values = v == null ? [] : Array.isArray(v) ? v.filter((x) => x != null) : [v];
      for (const one of values) acc.push(`${encodeURIComponent(key)}=${encodeURIComponent(`${one}`)}`);
      return acc;
    }, []);
    return pairs.length ? `?${pairs.join("&")}` : "";
  };
  async function request(method: string, path: string, opts: { query?: Record<string, unknown>; body?: unknown } = {}): Promise<unknown> {
    let rel = path;
    while (rel.startsWith("/")) rel = rel.slice(1);
    const headers: Record<string, string> = { Accept: "application/json" };
    const tok = getToken?.();
    if (typeof tok === "string" && tok.length > 0) headers.Authorization = `Bearer ${tok}`;
    const hasBody = method === "POST" || method === "PUT";
    if (hasBody) headers["Content-Type"] = "application/json";
    const init: { method: string; headers: Record<string, string>; body?: string } = hasBody
      ? { method, headers, body: JSON.stringify(opts.body) }
      : { method, headers };
    let res: Response;
    try {
      res = await fetch(`${root}/${rel}${method === "GET" ? queryString(opts.query) : ""}`, init);
    } catch (err: any) {
      throw new ApiError(String(err?.message ?? err), { status: 0, code: "NETWORK", details: null });
    }
    const raw = res.status === 204 ? "" : await res.text();
    if (res.status >= 200 && res.status < 300) {
      if (raw.length === 0) return null;
      return (res.headers.get("Content-Type") ?? "").includes("application/json") ? JSON.parse(raw) : raw;
    }
    const info = describeFailure(res.status, res.statusText, raw);
    if (res.status === 401) onUnauthorized?.();
    throw new ApiError(info.message, { status: res.status, code: info.code, details: info.details });
  }
  return {
    get: (path: string, query?: Record<string, unknown>) => request("GET", path, { query }),
    post: (path: string, body: unknown) => request("POST", path, { body }),
    put: (path: string, body: unknown) => request("PUT", path, { body }),
    delete: (path: string) => request("DELETE", path),
  };
}
