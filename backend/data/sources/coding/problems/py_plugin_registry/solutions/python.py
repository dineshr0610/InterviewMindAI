import json


class Exporter:
    registry = {}
    defaults = {}

    def __init_subclass__(cls, name=None, **kwargs):
        super().__init_subclass__(**kwargs)
        if name is None:
            return
        key = name.lower()
        if key in Exporter.registry:
            raise ValueError(f"exporter {key!r} already registered")
        Exporter.registry[key] = cls

    def __init__(self, **options):
        unknown = set(options) - set(self.defaults)
        if unknown:
            raise TypeError(f"unknown options: {sorted(unknown)}")
        self.options = {**self.defaults, **options}

    @classmethod
    def create(cls, name, **options):
        try:
            plugin = Exporter.registry[name.lower()]
        except KeyError:
            raise KeyError(name) from None
        return plugin(**options)

    @classmethod
    def available(cls):
        return sorted(Exporter.registry)

    def export(self, rows):
        raise NotImplementedError


class CsvExporter(Exporter, name="csv"):
    defaults = {"delimiter": ",", "header": True}

    def export(self, rows):
        if not rows:
            return ""
        columns = list(rows[0])
        sep = self.options["delimiter"]
        lines = [sep.join(columns)] if self.options["header"] else []
        for row in rows:
            lines.append(sep.join(str(row[c]) if c in row else "" for c in columns))
        return "\n".join(lines)


class JsonLinesExporter(Exporter, name="jsonl"):
    defaults = {"sort_keys": True}

    def export(self, rows):
        return "\n".join(json.dumps(row, sort_keys=self.options["sort_keys"]) for row in rows)
