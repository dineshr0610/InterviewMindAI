import unicodedata
import pandas as pd


def _clean(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def city_counts(cities, aliases):
    alias_map = {}
    for variant, canonical in aliases:
        key = " ".join(_clean(variant).split()).lower()
        alias_map[key] = canonical
    s = pd.Series(cities, dtype="object").map(_clean)
    s = s.str.split().str.join(" ").str.lower()
    s = s[s != ""]
    if s.empty:
        return []
    titled = s.map(lambda c: " ".join(w[:1].upper() + w[1:] for w in c.split(" ")))
    final = s.map(alias_map).fillna(titled)
    counts = final.value_counts().reset_index()
    counts.columns = ["city", "n"]
    counts = counts.sort_values(["n", "city"], ascending=[False, True])
    return [[c, int(n)] for c, n in zip(counts["city"], counts["n"])]
