class Record:
    __slots__ = ("id", "version", "data")

    def __init__(self, id, version, data):
        self.id = id
        self.version = version
        self.data = data


class NotFoundError(Exception):
    pass


class VersionConflictError(Exception):
    def __init__(self, current):
        super().__init__("version conflict, current=%d" % current)
        self.current = current


class Repository:
    def __init__(self):
        self._rows = {}
        self._next_id = 1

    def create(self, data):
        rid = self._next_id
        self._next_id += 1
        self._rows[rid] = (1, data)
        return Record(rid, 1, data)

    def get(self, id):
        if id not in self._rows:
            raise NotFoundError(id)
        version, data = self._rows[id]
        return Record(id, version, data)

    def _check(self, id, expected_version):
        if id not in self._rows:
            raise NotFoundError(id)
        current = self._rows[id][0]
        if current != expected_version:
            raise VersionConflictError(current)
        return current

    def update(self, id, expected_version, data):
        current = self._check(id, expected_version)
        self._rows[id] = (current + 1, data)
        return Record(id, current + 1, data)

    def delete(self, id, expected_version):
        self._check(id, expected_version)
        del self._rows[id]

    def list_all(self):
        return [Record(i, v, d) for i, (v, d) in sorted(self._rows.items())]
