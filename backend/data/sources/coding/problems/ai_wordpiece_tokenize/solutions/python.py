import string

PUNCT = set(string.punctuation)


def wordpiece_tokenize(text, vocab, max_chars):
    vocab = set(vocab)
    words = []
    for piece in text.lower().split():
        cur = ""
        for ch in piece:
            if ch in PUNCT:
                if cur:
                    words.append(cur)
                    cur = ""
                words.append(ch)
            else:
                cur += ch
        if cur:
            words.append(cur)
    out = []
    for w in words:
        if len(w) > max_chars:
            out.append("[UNK]")
            continue
        pieces, start, bad = [], 0, False
        while start < len(w):
            end, hit = len(w), None
            while end > start:
                sub = w[start:end] if start == 0 else "##" + w[start:end]
                if sub in vocab:
                    hit = sub
                    break
                end -= 1
            if hit is None:
                bad = True
                break
            pieces.append(hit)
            start = end
        out.extend(["[UNK]"] if bad else pieces)
    return out
