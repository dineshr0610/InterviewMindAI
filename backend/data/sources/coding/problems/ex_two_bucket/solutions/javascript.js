function measure(bucketOne, bucketTwo, goal, startBucket) {
  const startOne = startBucket === "one";
  const key = (a, b) => a * 100003 + b;
  const seen = new Set();
  let frontier = [startOne ? [bucketOne, 0] : [0, bucketTwo]];
  seen.add(key(frontier[0][0], frontier[0][1]));
  let moves = 1;
  while (frontier.length) {
    // check goal in this layer (in insertion order)
    for (const [a, b] of frontier) {
      if (a === goal) return [moves, 1, b];
      if (b === goal) return [moves, 2, a];
    }
    const next = [];
    for (const [a, b] of frontier) {
      const pourAB = Math.min(a, bucketTwo - b), pourBA = Math.min(b, bucketOne - a);
      const cand = [[bucketOne, b], [a, bucketTwo], [0, b], [a, 0], [a - pourAB, b + pourAB], [a + pourBA, b - pourBA]];
      for (const [x, y] of cand) {
        const bad = startOne ? (x === 0 && y === bucketTwo) : (y === 0 && x === bucketOne);
        const k = key(x, y);
        if (bad || seen.has(k)) continue;
        seen.add(k);
        next.push([x, y]);
      }
    }
    frontier = next;
    moves++;
  }
  return [];
}
