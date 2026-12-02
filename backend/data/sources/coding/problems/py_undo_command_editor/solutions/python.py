class Replace:
    def __init__(self, pos, n, s):
        self.pos, self.n, self.s = pos, n, s
        self.old = None

    def execute(self, text):
        if self.pos < 0 or self.n < 0 or self.pos + self.n > len(text):
            raise IndexError("range outside the document")
        self.old = text[self.pos:self.pos + self.n]
        return text[:self.pos] + self.s + text[self.pos + self.n:]

    def undo(self, text):
        return text[:self.pos] + self.old + text[self.pos + len(self.s):]


class Insert(Replace):
    def __init__(self, pos, s):
        super().__init__(pos, 0, s)


class Delete(Replace):
    def __init__(self, pos, n):
        super().__init__(pos, n, "")

    def execute(self, text):
        if self.n < 1:
            raise IndexError("nothing to delete")
        return super().execute(text)


class Macro:
    def __init__(self, commands):
        self.commands = list(commands)

    def execute(self, text):
        done = []
        try:
            for cmd in self.commands:
                text = cmd.execute(text)
                done.append(cmd)
        except IndexError:
            for cmd in reversed(done):
                text = cmd.undo(text)
            raise
        return text

    def undo(self, text):
        for cmd in reversed(self.commands):
            text = cmd.undo(text)
        return text


class Editor:
    def __init__(self, text="", max_history=None):
        self.text = text
        self.max_history = max_history
        self._undo, self._redo = [], []

    def run(self, command):
        self.text = command.execute(self.text)
        self._undo.append(command)
        self._redo.clear()
        if self.max_history is not None and len(self._undo) > self.max_history:
            del self._undo[0]

    def undo(self):
        if not self._undo:
            return False
        cmd = self._undo.pop()
        self.text = cmd.undo(self.text)
        self._redo.append(cmd)
        return True

    def redo(self):
        if not self._redo:
            return False
        cmd = self._redo.pop()
        self.text = cmd.execute(self.text)
        self._undo.append(cmd)
        return True
