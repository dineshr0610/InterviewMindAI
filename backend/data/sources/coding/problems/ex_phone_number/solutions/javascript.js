function clean(phrase) {
  if (/[a-zA-Z]/.test(phrase)) return "error: letters not permitted";
  if (/[^0-9 ()\-.+]/.test(phrase)) return "error: punctuations not permitted";
  let d = phrase.replace(/\D/g, "");
  if (d.length < 10) return "error: must not be fewer than 10 digits";
  if (d.length > 11) return "error: must not be greater than 11 digits";
  if (d.length === 11) {
    if (d[0] !== "1") return "error: 11 digits must start with 1";
    d = d.slice(1);
  }
  const word = (c) => (c === "0" ? "zero" : "one");
  if (d[0] < "2") return "error: area code cannot start with " + word(d[0]);
  if (d[3] < "2") return "error: exchange code cannot start with " + word(d[3]);
  return d;
}
