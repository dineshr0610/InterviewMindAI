class Stream:
    def __iter__(self):
        raise NotImplementedError

    def read_all(self):
        return list(self)


class Source(Stream):
    def __init__(self, lines):
        self.lines = list(lines)

    def __iter__(self):
        yield from self.lines


class _Wrapper(Stream):
    def __init__(self, inner):
        self.inner = inner


class Strip(_Wrapper):
    def __iter__(self):
        for line in self.inner:
            yield line.strip()


class SkipBlank(_Wrapper):
    def __iter__(self):
        for line in self.inner:
            if line.strip():
                yield line


class DropComments(_Wrapper):
    def __init__(self, inner, prefix="#"):
        super().__init__(inner)
        self.prefix = prefix

    def __iter__(self):
        for line in self.inner:
            if line.lstrip().startswith(self.prefix):
                continue
            cut = line.find(" " + self.prefix)
            yield line[:cut].rstrip() if cut != -1 else line


class Numbered(_Wrapper):
    def __init__(self, inner, start=1):
        super().__init__(inner)
        self.start = start

    def __iter__(self):
        for n, line in enumerate(self.inner, self.start):
            yield f"{n}: {line}"


class Head(_Wrapper):
    def __init__(self, inner, n):
        super().__init__(inner)
        self.n = n

    def __iter__(self):
        if self.n <= 0:
            return
        for i, line in enumerate(self.inner, 1):
            yield line
            if i >= self.n:
                return
