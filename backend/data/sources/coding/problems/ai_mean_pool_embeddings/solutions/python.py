import numpy as np


def mean_pool(token_embeddings, attention_mask, normalize):
    mask = np.asarray(attention_mask, dtype=float)
    b, t = mask.shape
    emb = np.asarray(token_embeddings, dtype=float).reshape(b, t, -1)
    summed = (emb * mask[:, :, None]).sum(axis=1)
    counts = np.clip(mask.sum(axis=1, keepdims=True), 1.0, None)
    pooled = summed / counts
    if normalize:
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        pooled = pooled / np.where(norms > 0, norms, 1.0)
    return pooled.tolist()
