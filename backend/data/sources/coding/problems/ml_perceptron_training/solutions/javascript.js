function trainPerceptron(features, labels, learningRate, maxEpochs) {
  const w = new Array(features[0].length).fill(0);
  let b = 0, mistakes = 0, epochs = 0;
  while (epochs < maxEpochs) {
    epochs++;
    let errors = 0;
    features.forEach((x, i) => {
      const y = labels[i];
      let s = b;
      for (let j = 0; j < w.length; j++) s += w[j] * x[j];
      if (y * s <= 0) {
        for (let j = 0; j < w.length; j++) w[j] += learningRate * y * x[j];
        b += learningRate * y;
        errors++;
      }
    });
    mistakes += errors;
    if (errors === 0) break;
  }
  return { weights: w, bias: b, mistakes, epochs };
}
