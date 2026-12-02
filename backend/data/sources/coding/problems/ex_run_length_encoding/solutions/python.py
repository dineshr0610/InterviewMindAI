import re


def run_length(mode, text):
    if mode == "encode":
        return "".join((str(len(m.group(0))) if len(m.group(0)) > 1 else "") + m.group(1)
                       for m in re.finditer(r"(.)\1*", text, re.S))
    return "".join(ch * int(n or 1) for n, ch in re.findall(r"(\d*)(\D)", text))
