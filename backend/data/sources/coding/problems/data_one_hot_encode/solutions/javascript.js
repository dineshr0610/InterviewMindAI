function oneHotEncode(values, categories) {
  const index = new Map(categories.map((c, i) => [c, i]));
  return values.map((v) => {
    const row = new Array(categories.length).fill(0);
    if (index.has(v)) row[index.get(v)] = 1;
    return row;
  });
}
