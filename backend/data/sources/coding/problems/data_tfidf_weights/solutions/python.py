import math
import re

def tfidf_weights(docs):
    tokenized = [re.findall(r"[a-z0-9]+", d.lower()) for d in docs]
    df = {}
    for toks in tokenized:
        for t in set(toks):
            df[t] = df.get(t, 0) + 1
    vocab = sorted(df)
    n = len(docs)
    idf = {t: math.log((1 + n) / (1 + df[t])) + 1 for t in vocab}
    rows = []
    for toks in tokenized:
        counts = {}
        for t in toks:
            counts[t] = counts.get(t, 0) + 1
        length = len(toks)
        rows.append([counts.get(t, 0) / length * idf[t] if length else 0.0 for t in vocab])
    return rows
