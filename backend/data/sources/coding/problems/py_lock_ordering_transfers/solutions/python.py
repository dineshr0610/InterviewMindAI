import contextlib
import threading


class InsufficientFunds(Exception):
    pass


def transfer(src, dst, amount):
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise ValueError("amount must be a positive integer")
    if src.id == dst.id:
        raise ValueError("cannot transfer to the same account")
    first, second = sorted((src, dst), key=lambda a: a.id)
    with first.lock:
        with second.lock:
            if src.balance < amount:
                raise InsufficientFunds(f"account {src.id} has {src.balance}, needs {amount}")
            src.balance -= amount
            dst.balance += amount


def audit(accounts):
    with contextlib.ExitStack() as stack:
        for account in sorted(accounts, key=lambda a: a.id):
            stack.enter_context(account.lock)
        return sum(a.balance for a in accounts)
