import re

def ngram_counts(text, n):
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    counts = {}
    for i in range(len(tokens) - n + 1):
        gram = " ".join(tokens[i:i + n])
        counts[gram] = counts.get(gram, 0) + 1
    return [[g, c] for g, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
