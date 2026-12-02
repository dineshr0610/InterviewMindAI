VOID_TAGS = {"br", "hr", "img", "input", "meta", "link"}
WS = " \t\r\n"


def parse_html(html):
    root = {"tag": None, "children": []}
    stack = [root]
    i, n = 0, len(html)

    def is_name_char(ch):
        return ch.isascii() and (ch.isalnum() or ch in "-_:")

    while i < n:
        if html.startswith("<!--", i):
            end = html.find("-->", i + 4)
            i = n if end == -1 else end + 3
        elif html.startswith("</", i):
            end = html.index(">", i)
            name = html[i + 2:end].strip().lower()
            i = end + 1
            for depth in range(len(stack) - 1, 0, -1):
                if stack[depth]["tag"] == name:
                    del stack[depth:]
                    break
        elif html[i] == "<":
            j = i + 1
            while j < n and html[j].isascii() and html[j].isalnum():
                j += 1
            tag = html[i + 1:j].lower()
            attrs = {}
            self_closing = False
            while True:
                while html[j] in WS:
                    j += 1
                if html[j] == ">":
                    j += 1
                    break
                if html.startswith("/>", j):
                    self_closing = True
                    j += 2
                    break
                k = j
                while is_name_char(html[k]):
                    k += 1
                name = html[j:k].lower()
                j = k
                while html[j] in WS:
                    j += 1
                value = ""
                if html[j] == "=":
                    j += 1
                    while html[j] in WS:
                        j += 1
                    quote = html[j]
                    close = html.index(quote, j + 1)
                    value = html[j + 1:close]
                    j = close + 1
                if name not in attrs:
                    attrs[name] = value
            node = {"tag": tag, "attrs": attrs, "children": []}
            stack[-1]["children"].append(node)
            if not self_closing and tag not in VOID_TAGS:
                stack.append(node)
            i = j
        else:
            j = html.find("<", i)
            j = n if j == -1 else j
            text = html[i:j].strip(WS)
            if text:
                stack[-1]["children"].append(text)
            i = j
    return root["children"]
