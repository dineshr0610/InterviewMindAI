def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tag = tag.strip().lower()
    if tag not in tags:
        tags.append(tag)
    return tags


class TagIndex:
    _created = 0

    def __init__(self, name):
        self.name = name
        self._tags = {}
        TagIndex._created += 1

    def add(self, tag):
        self._tags[tag.strip().lower()] = True

    def tags(self):
        return sorted(self._tags)

    @classmethod
    def registry_size(cls):
        return cls._created
