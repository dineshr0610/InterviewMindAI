def chunk_text(text, chunk_size, overlap):
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        return ["INVALID"]
    tokens = text.split()
    chunks = []
    if not tokens:
        return chunks
    step = chunk_size - overlap
    start = 0
    while True:
        chunks.append(" ".join(tokens[start:start + chunk_size]))
        if start + chunk_size >= len(tokens):
            break
        start += step
    return chunks
