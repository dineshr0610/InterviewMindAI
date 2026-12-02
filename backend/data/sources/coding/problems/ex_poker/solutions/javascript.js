function bestHands(hands) {
  const val = (r) => ({ J: 11, Q: 12, K: 13, A: 14 }[r] || Number(r));
  // score as a single comparable number in base 15
  const score = (hand) => {
    const cards = hand.split(" ");
    let rs = cards.map((c) => val(c.slice(0, -1))).sort((a, b) => b - a);
    const flush = new Set(cards.map((c) => c.slice(-1))).size === 1;
    if (rs.join(",") === "14,5,4,3,2") rs = [5, 4, 3, 2, 1];
    const cnt = {};
    for (const r of rs) cnt[r] = (cnt[r] || 0) + 1;
    const ordered = rs.slice().sort((a, b) => cnt[b] - cnt[a] || b - a);
    const shape = Object.values(cnt).sort((a, b) => b - a).join("");
    const straight = shape === "11111" && rs[0] - rs[4] === 4;
    let cat;
    if (straight && flush) cat = 8;
    else if (shape === "41") cat = 7;
    else if (shape === "32") cat = 6;
    else if (flush) cat = 5;
    else if (straight) cat = 4;
    else if (shape === "311") cat = 3;
    else if (shape === "221") cat = 2;
    else if (shape === "2111") cat = 1;
    else cat = 0;
    let s = cat;
    for (const r of ordered) s = s * 15 + r;
    return s;
  };
  const scores = hands.map(score);
  const best = Math.max(...scores);
  return hands.filter((h, i) => scores[i] === best);
}
