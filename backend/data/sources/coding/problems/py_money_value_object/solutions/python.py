from decimal import Decimal, ROUND_HALF_UP
import functools
import re

_CENT = Decimal("0.01")


@functools.total_ordering
class Money:
    __slots__ = ("amount", "currency")

    def __init__(self, amount, currency):
        if isinstance(amount, float) or not isinstance(amount, (str, int, Decimal)):
            raise TypeError("amount must be str, int or Decimal")
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
            raise ValueError("currency must be three upper-case letters")
        object.__setattr__(self, "amount", Decimal(amount).quantize(_CENT, rounding=ROUND_HALF_UP))
        object.__setattr__(self, "currency", currency)

    def __setattr__(self, name, value):
        raise AttributeError("Money is immutable")

    def __repr__(self):
        return f"Money('{self.amount}', '{self.currency}')"

    def __str__(self):
        return f"{self.amount} {self.currency}"

    def __eq__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        return (self.amount, self.currency) == (other.amount, other.currency)

    def __hash__(self):
        return hash((self.amount, self.currency))

    def _same(self, other):
        if not isinstance(other, Money):
            return False
        if other.currency != self.currency:
            raise ValueError("currency mismatch")
        return True

    def __lt__(self, other):
        if not self._same(other):
            return NotImplemented
        return self.amount < other.amount

    def __add__(self, other):
        if not self._same(other):
            return NotImplemented
        return Money(self.amount + other.amount, self.currency)

    def __radd__(self, other):
        if isinstance(other, int) and not isinstance(other, bool) and other == 0:
            return self
        return NotImplemented

    def __sub__(self, other):
        if not self._same(other):
            return NotImplemented
        return Money(self.amount - other.amount, self.currency)

    def __mul__(self, k):
        if isinstance(k, float) or not isinstance(k, (int, Decimal)):
            return NotImplemented
        return Money(self.amount * k, self.currency)

    __rmul__ = __mul__

    def __neg__(self):
        return Money(-self.amount, self.currency)

    def __bool__(self):
        return self.amount != 0

    def allocate(self, ratios):
        if self.amount < 0:
            raise ValueError("cannot allocate a negative amount")
        cents = int(self.amount * 100)
        total = sum(ratios)
        parts = [cents * r // total for r in ratios]
        for i in range(cents - sum(parts)):
            parts[i] += 1
        return [Money(Decimal(p) / 100, self.currency) for p in parts]
