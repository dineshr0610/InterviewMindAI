function checkToken(token, now, issuer, audience, leeway) {
  const parts = token.split(".");
  if (parts.length !== 3 || parts[0] === "" || parts[1] === "") return "malformed";
  const valid = (s) => /^[A-Za-z0-9_-]*$/.test(s) && s.length % 4 !== 1;
  if (!parts.every(valid)) return "malformed";
  const decode = (s) => {
    const bytes = Buffer.from(s, "base64url");
    return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  };
  let header, payload;
  try {
    header = decode(parts[0]);
    payload = decode(parts[1]);
  } catch (e) {
    return "malformed";
  }
  const isObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
  if (!isObject(header) || !isObject(payload)) return "malformed";
  if (!["HS256", "RS256", "ES256"].includes(header.alg)) return "unsupported_alg";
  if (typeof payload.exp !== "number") return "missing_exp";
  if (now >= payload.exp + leeway) return "expired";
  if (typeof payload.nbf === "number" && now + leeway < payload.nbf) return "not_yet_valid";
  if (payload.iss !== issuer) return "bad_issuer";
  const aud = payload.aud;
  if (!(aud === audience || (Array.isArray(aud) && aud.includes(audience)))) return "bad_audience";
  return "valid";
}
