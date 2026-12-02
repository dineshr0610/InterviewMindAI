import json


def _no_constants(name):
    raise ValueError(name)


def _parse_args(text):
    if text.strip(" \t\r\n") == "":
        return {}
    try:
        value = json.loads(text, parse_constant=_no_constants)
    except ValueError:
        return {"_raw": text}
    return value if isinstance(value, dict) else {"_raw": text}


def assemble_stream(events):
    seen, unique = set(), []
    for ev in events:
        if ev["seq"] not in seen:
            seen.add(ev["seq"])
            unique.append(ev)
    unique.sort(key=lambda ev: ev["seq"])
    choices = {}
    for ev in unique:
        kind = ev.get("type")
        if kind == "error":
            for st in choices.values():
                if st["finish"] is None:
                    st["finish"] = "error"
            break
        c = ev.get("choice")
        st = choices.setdefault(c, {"text": [], "calls": {}, "finish": None})
        if st["finish"] is not None:
            continue
        if kind == "text":
            st["text"].append(ev["delta"])
        elif kind == "tool_start":
            if ev["call"] not in st["calls"]:
                st["calls"][ev["call"]] = [ev["id"], ev["name"], []]
        elif kind == "tool_args":
            call = st["calls"].get(ev["call"])
            if call is not None:
                call[2].append(ev["delta"])
        elif kind == "finish":
            st["finish"] = ev["reason"]
    out = []
    for c in sorted(choices):
        st = choices[c]
        calls = [{"id": cid, "name": name, "arguments": _parse_args("".join(parts))}
                 for _, (cid, name, parts) in sorted(st["calls"].items())]
        out.append({"choice": c, "text": "".join(st["text"]), "tool_calls": calls, "finish_reason": st["finish"]})
    return out
