from abc import ABC, abstractmethod


class PricingStrategy(ABC):
    @abstractmethod
    def price(self, items):
        """Return the total in cents."""


def _subtotal(items):
    return sum(unit * qty for _, unit, qty in items)


class RegularPricing(PricingStrategy):
    def price(self, items):
        return _subtotal(items)


class PercentOff(PricingStrategy):
    def __init__(self, percent, min_subtotal=0):
        self.percent, self.min_subtotal = percent, min_subtotal

    def price(self, items):
        sub = _subtotal(items)
        if sub >= self.min_subtotal:
            sub -= sub * self.percent // 100
        return sub


class BuyXGetYFree(PricingStrategy):
    def __init__(self, sku, x, y):
        self.sku, self.x, self.y = sku, x, y

    def price(self, items):
        total = 0
        for sku, unit, qty in items:
            if sku == self.sku:
                qty -= (qty // (self.x + self.y)) * self.y
            total += unit * qty
        return total


class TieredDiscount(PricingStrategy):
    def __init__(self, tiers):
        self.tiers = sorted(tiers)

    def price(self, items):
        sub = _subtotal(items)
        percent = 0
        for threshold, pct in self.tiers:
            if threshold <= sub:
                percent = pct
        return sub - sub * percent // 100


class Checkout:
    def __init__(self, strategy):
        self._lines = {}
        self.set_strategy(strategy)

    def set_strategy(self, strategy):
        if not isinstance(strategy, PricingStrategy):
            raise TypeError("strategy must be a PricingStrategy")
        self._strategy = strategy

    def add(self, sku, unit_cents, qty):
        if qty <= 0 or unit_cents < 0:
            raise ValueError("invalid line")
        if sku in self._lines:
            unit, have = self._lines[sku]
            if unit != unit_cents:
                raise ValueError("unit price mismatch")
            self._lines[sku] = (unit, have + qty)
        else:
            self._lines[sku] = (unit_cents, qty)

    def items(self):
        return [(sku, unit, qty) for sku, (unit, qty) in self._lines.items()]

    def total(self):
        return self._strategy.price(self.items())

    def cheapest(self, strategies):
        totals = [s.price(self.items()) for s in strategies]
        return totals.index(min(totals))
