def train_perceptron(features, labels, learning_rate, max_epochs):
    d = len(features[0])
    w = [0.0] * d
    b = 0.0
    mistakes = 0
    epochs = 0
    while epochs < max_epochs:
        epochs += 1
        errors = 0
        for x, y in zip(features, labels):
            if y * (sum(wj * xj for wj, xj in zip(w, x)) + b) <= 0:
                w = [wj + learning_rate * y * xj for wj, xj in zip(w, x)]
                b += learning_rate * y
                errors += 1
        mistakes += errors
        if errors == 0:
            break
    return {"weights": w, "bias": b, "mistakes": mistakes, "epochs": epochs}
