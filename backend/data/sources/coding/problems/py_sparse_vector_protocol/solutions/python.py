class SparseVector:
    __hash__ = None

    def __init__(self, dim, entries=None):
        if dim < 0:
            raise ValueError("dim must be >= 0")
        self._dim = dim
        self._data = {}
        for i, x in (entries or {}).items():
            self[i] = x

    def _index(self, i):
        if not isinstance(i, int) or isinstance(i, bool):
            raise TypeError("indices must be integers")
        if i < 0:
            i += self._dim
        if not 0 <= i < self._dim:
            raise IndexError("index out of range")
        return i

    def __len__(self):
        return self._dim

    def __getitem__(self, i):
        return self._data.get(self._index(i), 0)

    def __setitem__(self, i, x):
        i = self._index(i)
        if x == 0:
            self._data.pop(i, None)
        else:
            self._data[i] = x

    def __iter__(self):
        for i in range(self._dim):
            yield self._data.get(i, 0)

    @property
    def nnz(self):
        return len(self._data)

    def __eq__(self, other):
        if not isinstance(other, SparseVector):
            return NotImplemented
        return self._dim == other._dim and self._data == other._data

    def _check(self, other):
        if not isinstance(other, SparseVector):
            return False
        if other._dim != self._dim:
            raise ValueError("dimension mismatch")
        return True

    def __add__(self, other):
        if not self._check(other):
            return NotImplemented
        result = SparseVector(self._dim, self._data)
        for i, x in other._data.items():
            result[i] = result._data.get(i, 0) + x
        return result

    def __mul__(self, k):
        if not isinstance(k, (int, float)):
            return NotImplemented
        return SparseVector(self._dim, {i: x * k for i, x in self._data.items()})

    __rmul__ = __mul__

    def __matmul__(self, other):
        if not self._check(other):
            return NotImplemented
        small, big = sorted((self._data, other._data), key=len)
        return sum(x * big[i] for i, x in small.items() if i in big)

    def __bool__(self):
        return bool(self._data)

    def __repr__(self):
        body = ", ".join(f"{i}: {self._data[i]!r}" for i in sorted(self._data))
        return f"SparseVector({self._dim}, {{{body}}})"
