import re
from collections import Counter

_TOKEN = re.compile(r"[a-z0-9]{2,}")

def _tokens(text):
    return _TOKEN.findall(text.lower())

def bag_of_words(train_docs, test_docs, min_df, max_df_ratio, max_features):
    df, total = Counter(), Counter()
    for doc in train_docs:
        toks = _tokens(doc)
        total.update(toks)
        df.update(set(toks))
    limit = max_df_ratio * len(train_docs)
    terms = [t for t in df if min_df <= df[t] <= limit]
    if max_features > 0 and len(terms) > max_features:
        terms = sorted(terms, key=lambda t: (-total[t], t))[:max_features]
    vocab = sorted(terms)
    index = {t: i for i, t in enumerate(vocab)}
    matrix = []
    for doc in test_docs:
        row = [0] * len(vocab)
        for t in _tokens(doc):
            if t in index:
                row[index[t]] += 1
        matrix.append(row)
    return {"vocabulary": vocab, "matrix": matrix}
