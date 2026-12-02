from collections import OrderedDict


class EmbeddingCache:
    def __init__(self, client, batch_size, max_entries):
        self._client = client
        self._batch_size = batch_size
        self._max = max_entries
        self._store = OrderedDict()

    def embed(self, texts):
        distinct = list(dict.fromkeys(texts))
        found = {}
        misses = []
        for t in distinct:
            if t in self._store:
                self._store.move_to_end(t)
                found[t] = self._store[t]
            else:
                misses.append(t)
        for i in range(0, len(misses), self._batch_size):
            batch = misses[i:i + self._batch_size]
            vectors = self._client.embed_batch(batch)
            for t, v in zip(batch, vectors):
                found[t] = v
                self._store[t] = v
                self._store.move_to_end(t)
                while len(self._store) > self._max:
                    self._store.popitem(last=False)
        return [found[t] for t in texts]

    def cached_texts(self):
        return list(self._store)

    def __len__(self):
        return len(self._store)
