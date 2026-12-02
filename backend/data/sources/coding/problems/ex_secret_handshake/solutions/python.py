def secret_handshake(number: int) -> list[str]:
    actions = [name for bit, name in ((1, "wink"), (2, "double blink"), (4, "close your eyes"), (8, "jump"))
               if number & bit]
    if number & 16:
        actions.reverse()
    return actions
