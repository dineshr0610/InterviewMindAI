class VectorIndex:
    def __init__(self, dim):
        self.dim = dim
        self._items = {}

    def _check(self, vector):
        if len(vector) != self.dim:
            raise ValueError("expected %d dimensions, got %d" % (self.dim, len(vector)))

    def upsert(self, item_id, vector, metadata=None):
        self._check(vector)
        existing = self._items.get(item_id)
        if metadata is None:
            meta = dict(existing[1]) if existing else {}
        else:
            meta = dict(metadata)
        self._items[item_id] = ([float(x) for x in vector], meta)
        return "updated" if existing else "inserted"

    def delete(self, item_id):
        return self._items.pop(item_id, None) is not None

    def get(self, item_id):
        item = self._items.get(item_id)
        if item is None:
            return None
        return list(item[0]), dict(item[1])

    def query(self, vector, k, where=None):
        self._check(vector)
        if k <= 0:
            return []
        where = where or {}
        scored = []
        for item_id, (vec, meta) in self._items.items():
            if all(key in meta and meta[key] == val for key, val in where.items()):
                scored.append((-sum(a * b for a, b in zip(vector, vec)), item_id))
        scored.sort()
        return [(item_id, -neg) for neg, item_id in scored[:k]]

    def __len__(self):
        return len(self._items)

    def __contains__(self, item_id):
        return item_id in self._items
