import re
from dataclasses import dataclass, field

_RANK = {"alpha": 0, "beta": 1, "rc": 2, "stable": 3}


@dataclass(frozen=True, order=True)
class Release:
    """A deployable release."""

    name: str = field(compare=False)
    version: str = field(compare=False)
    channel: str = field(default="stable", compare=False)
    notes: list = field(default_factory=list, compare=False)
    sort_key: tuple = field(init=False, repr=False)

    def __post_init__(self):
        if not isinstance(self.version, str) or not re.fullmatch(r"[0-9]+(\.[0-9]+)*", self.version):
            raise ValueError(f"invalid version {self.version!r}")
        if self.channel not in _RANK:
            raise ValueError(f"invalid channel {self.channel!r}")
        key = (tuple(int(p) for p in self.version.split(".")), _RANK[self.channel])
        object.__setattr__(self, "sort_key", key)
