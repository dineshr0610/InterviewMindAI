def run_buffer(capacity, operations):
    buf = [0] * capacity
    head = size = 0
    out = []
    for op in operations:
        parts = op.split()
        if parts[0] == "read":
            if size == 0:
                out.append("empty")
            else:
                out.append(str(buf[head]))
                head = (head + 1) % capacity
                size -= 1
        elif parts[0] == "clear":
            head = size = 0
            out.append("ok")
        else:
            v = int(parts[1])
            if size == capacity:
                if parts[0] == "write":
                    out.append("full")
                    continue
                buf[head] = v
                head = (head + 1) % capacity
            else:
                buf[(head + size) % capacity] = v
                size += 1
            out.append("ok")
    return out
