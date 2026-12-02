function positionalEncoding(positions, dModel) {
  const inv = [];
  for (let j = 0; j < dModel; j++) inv.push(Math.exp(-Math.log(10000) * (2 * Math.floor(j / 2)) / dModel));
  return positions.map((pos) => inv.map((f, j) => (j % 2 === 0 ? Math.sin(pos * f) : Math.cos(pos * f))));
}
