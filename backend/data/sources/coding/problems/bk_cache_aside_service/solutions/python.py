_MISSING = object()


class CachedUserService:
    def __init__(self, db, ttl):
        self._db = db
        self._ttl = ttl
        self._cache = {}

    def get(self, id, now):
        entry = self._cache.get(id)
        if entry is not None and now < entry[1] + self._ttl:
            return None if entry[0] is _MISSING else entry[0]
        value = self._db.read(id)
        self._cache[id] = (_MISSING if value is None else value, now)
        return value

    def update(self, id, value, now):
        self._db.write(id, value)
        self._cache[id] = (value, now)

    def delete(self, id, now):
        self._db.delete(id)
        self._cache.pop(id, None)
