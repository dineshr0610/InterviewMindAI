import re

_PATTERN = re.compile(r"[a-z]+(?:_[a-z]+)+")


def text_lowercase_underscore(text):
    return _PATTERN.fullmatch(text) is not None
