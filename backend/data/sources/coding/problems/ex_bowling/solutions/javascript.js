function score(rolls) {
  // frame-based state machine: build frames, then score them
  const frames = [];
  let i = 0;
  for (const r of rolls) if (r < 0 || r > 10) return -1;
  while (frames.length < 9) {
    if (i >= rolls.length) return -1;
    if (rolls[i] === 10) { frames.push([10]); i += 1; }
    else {
      if (i + 1 >= rolls.length) return -1;
      if (rolls[i] + rolls[i + 1] > 10) return -1;
      frames.push([rolls[i], rolls[i + 1]]); i += 2;
    }
  }
  const last = rolls.slice(i);
  if (last.length < 2) return -1;
  const [a, b, c] = last;
  if (a === 10) {
    if (last.length !== 3) return -1;
    if (b < 10 && b + c > 10) return -1;
  } else if (a + b === 10) {
    if (last.length !== 3) return -1;
  } else {
    if (a + b > 10 || last.length !== 2) return -1;
  }
  frames.push(last);
  const flat = [].concat(...frames);
  let total = 0, pos = 0;
  for (let f = 0; f < 10; f++) {
    const fr = frames[f];
    const sum = fr.reduce((x, y) => x + y, 0);
    if (f === 9) total += sum;
    else if (fr.length === 1) total += 10 + flat[pos + 1] + flat[pos + 2];
    else if (sum === 10) total += 10 + flat[pos + 2];
    else total += sum;
    pos += fr.length;
  }
  return total;
}
