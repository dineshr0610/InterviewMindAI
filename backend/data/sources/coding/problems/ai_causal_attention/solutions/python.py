import numpy as np


def masked_attention(q, k, v, key_padding, causal):
    q = np.asarray(q, dtype=float)
    k = np.asarray(k, dtype=float)
    v = np.asarray(v, dtype=float)
    t = q.shape[0]
    scores = q @ k.T / np.sqrt(q.shape[1])
    mask = np.zeros((t, t), dtype=bool)
    mask |= np.asarray(key_padding, dtype=bool)[None, :]
    if causal:
        mask |= np.triu(np.ones((t, t), dtype=bool), 1)
    scores = np.where(mask, -np.inf, scores)
    all_masked = mask.all(axis=1)
    row_max = np.where(all_masked, 0.0, scores.max(axis=1))
    w = np.exp(scores - row_max[:, None])
    w = np.where(mask, 0.0, w)
    sums = w.sum(axis=1, keepdims=True)
    w = np.divide(w, sums, out=np.zeros_like(w), where=sums > 0)
    return (w @ v).tolist()
