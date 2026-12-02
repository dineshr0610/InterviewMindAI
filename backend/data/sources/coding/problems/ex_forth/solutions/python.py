def evaluate(instructions):
    words = {}
    stack = []

    def expand(tokens):
        out = []
        for t in tokens:
            out.extend(words.get(t, [t]))
        return out

    def run(t):
        if t.lstrip("-").isdigit() and t != "-":
            stack.append(int(t))
        elif t == "+":
            b = stack.pop(); stack.append(stack.pop() + b)
        elif t == "-":
            b = stack.pop(); stack.append(stack.pop() - b)
        elif t == "*":
            b = stack.pop(); stack.append(stack.pop() * b)
        elif t == "/":
            b = stack.pop(); a = stack.pop(); stack.append(int(a / b))
        elif t == "dup":
            stack.append(stack[-1])
        elif t == "drop":
            stack.pop()
        elif t == "swap":
            stack[-1], stack[-2] = stack[-2], stack[-1]
        elif t == "over":
            stack.append(stack[-2])
        else:
            raise ValueError("undefined operation " + t)

    for line in instructions:
        toks = line.lower().split()
        if toks and toks[0] == ":":
            name, body = toks[1], toks[2:-1]
            words[name] = expand(body)
            continue
        for t in expand(toks):
            run(t)
    return stack
