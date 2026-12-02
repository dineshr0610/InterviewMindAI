function median(xs) {
  const s = [...xs].sort((a, b) => a - b);
  const n = s.length;
  return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
}

function madAnomalies(values, window, threshold) {
  const out = [];
  for (let i = window; i < values.length; i++) {
    const hist = values.slice(i - window, i);
    const med = median(hist);
    const mad = median(hist.map((x) => Math.abs(x - med)));
    if (mad === 0) {
      if (values[i] !== med) out.push(i);
    } else if (Math.abs((0.6745 * (values[i] - med)) / mad) > threshold) {
      out.push(i);
    }
  }
  return out;
}
