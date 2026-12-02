import re


def _inline(t):
    t = re.sub(r"__(.+?)__", r"<strong>\1</strong>", t)
    return re.sub(r"_(.+?)_", r"<em>\1</em>", t)


def parse(markdown):
    out = []
    in_list = False
    for line in markdown.split("\n"):
        m = re.match(r"(#{1,6}) (.*)", line)
        if m:
            kind, html = "h", "<h%d>%s</h%d>" % (len(m.group(1)), _inline(m.group(2)), len(m.group(1)))
        elif line.startswith("* "):
            kind, html = "li", "<li>%s</li>" % _inline(line[2:])
        else:
            kind, html = "p", "<p>%s</p>" % _inline(line)
        if kind == "li" and not in_list:
            out.append("<ul>"); in_list = True
        elif kind != "li" and in_list:
            out.append("</ul>"); in_list = False
        out.append(html)
    if in_list:
        out.append("</ul>")
    return "".join(out)
