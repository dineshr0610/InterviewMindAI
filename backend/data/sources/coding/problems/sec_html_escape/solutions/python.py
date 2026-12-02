DANGEROUS_SCHEMES = ("javascript:", "vbscript:", "data:")


def _escape(s, quotes):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if quotes:
        s = s.replace('"', "&quot;").replace("'", "&#x27;")
    return s


def escape_html(text, context):
    if context == "text":
        return _escape(text, False)
    if context == "attr":
        return _escape(text, True)
    if context == "url_attr":
        compact = "".join(ch for ch in text if ord(ch) > 0x20).lower()
        if compact.startswith(DANGEROUS_SCHEMES):
            return "#"
        return _escape(text, True)
    return ""
