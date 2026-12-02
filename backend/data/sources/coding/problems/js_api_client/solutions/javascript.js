class ApiError extends Error {
  constructor(message, { status, code, details = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

function createApiClient({ baseUrl, fetch, getToken, onUnauthorized }) {
  const base = baseUrl.replace(/\/+$/, "");
  const buildUrl = (path, query) => {
    let url = base + "/" + path.replace(/^\/+/, "");
    const parts = [];
    for (const [k, v] of Object.entries(query || {})) {
      if (v === null || v === undefined) continue;
      for (const item of Array.isArray(v) ? v : [v]) {
        if (item === null || item === undefined) continue;
        parts.push(encodeURIComponent(k) + "=" + encodeURIComponent(String(item)));
      }
    }
    if (parts.length) url += "?" + parts.join("&");
    return url;
  };
  async function request(method, path, { query, body } = {}) {
    const headers = { Accept: "application/json" };
    const token = getToken ? getToken() : null;
    if (token) headers.Authorization = "Bearer " + token;
    const init = { method, headers };
    if (method === "POST" || method === "PUT") {
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(body);
    }
    let res;
    try {
      res = await fetch(buildUrl(path, query), init);
    } catch (e) {
      throw new ApiError(e && e.message ? e.message : String(e), { status: 0, code: "NETWORK", details: null });
    }
    const text = res.status === 204 ? "" : await res.text();
    if (res.ok) {
      if (text === "") return null;
      const type = res.headers.get("content-type") || "";
      return type.includes("application/json") ? JSON.parse(text) : text;
    }
    let parsed;
    let isJson = false;
    try {
      parsed = JSON.parse(text);
      isJson = true;
    } catch (e) {
      isJson = false;
    }
    let code = "HTTP_" + res.status;
    let message;
    let details = null;
    if (isJson) {
      details = parsed;
      if (parsed && parsed.error && typeof parsed.error === "object") {
        code = parsed.error.code || code;
        message = parsed.error.message;
      } else if (parsed && typeof parsed.message === "string") {
        message = parsed.message;
      }
    }
    if (message === undefined) {
      const t = text.trim().slice(0, 200);
      message = t || res.statusText;
    }
    if (res.status === 401 && onUnauthorized) onUnauthorized();
    throw new ApiError(message, { status: res.status, code, details });
  }
  return {
    get: (path, query) => request("GET", path, { query }),
    post: (path, body) => request("POST", path, { body }),
    put: (path, body) => request("PUT", path, { body }),
    delete: (path) => request("DELETE", path),
  };
}
