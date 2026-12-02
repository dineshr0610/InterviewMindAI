from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation


class PaymentProcessor(ABC):
    @abstractmethod
    def pay(self, amount, currency):
        """Return the common result dict."""

    @staticmethod
    def _parse(amount):
        if not isinstance(amount, str) or not amount.replace(".", "", 1).isdigit() or not amount.isascii():
            raise ValueError(f"invalid amount {amount!r}")
        try:
            value = Decimal(amount)
        except InvalidOperation:
            raise ValueError(f"invalid amount {amount!r}") from None
        if value.as_tuple().exponent < -2 or value <= 0 or amount.endswith(".") or amount.startswith("."):
            raise ValueError(f"invalid amount {amount!r}")
        return value

    @staticmethod
    def _result(ok, reference=None, error=None):
        return {"ok": ok, "reference": reference, "error": error}


class LegacyGatewayAdapter(PaymentProcessor):
    _ERRORS = {51: "declined", 91: "unavailable"}

    def __init__(self, gateway):
        self.gateway = gateway

    def pay(self, amount, currency):
        cents = int(self._parse(amount) * 100)
        code, ref = self.gateway.make_payment(cents, currency.upper())
        if code == 0:
            return self._result(True, ref)
        return self._result(False, None, self._ERRORS.get(code, "unavailable"))


class ModernClientAdapter(PaymentProcessor):
    def __init__(self, client):
        self.client = client

    def pay(self, amount, currency):
        value = self._parse(amount)
        try:
            response = self.client.charge(value, currency.upper())
        except CardDeclined:
            return self._result(False, None, "declined")
        except ServiceDown:
            return self._result(False, None, "unavailable")
        return self._result(True, response["id"])
