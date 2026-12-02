from collections import Counter

RANKS = {str(v): v for v in range(2, 11)}
RANKS.update({"J": 11, "Q": 12, "K": 13, "A": 14})


def _key(hand):
    cards = hand.split()
    ranks = [RANKS[c[:-1]] for c in cards]
    suits = {c[-1] for c in cards}
    if sorted(ranks) == [2, 3, 4, 5, 14]:
        ranks = [1 if r == 14 else r for r in ranks]
    groups = sorted(Counter(ranks).items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    counts = [g[1] for g in groups]
    values = [g[0] for g in groups]
    flush = len(suits) == 1
    straight = len(counts) == 5 and max(ranks) - min(ranks) == 4
    if straight and flush:
        cat = 8
    elif counts[0] == 4:
        cat = 7
    elif counts == [3, 2]:
        cat = 6
    elif flush:
        cat = 5
    elif straight:
        cat = 4
    elif counts[0] == 3:
        cat = 3
    elif counts == [2, 2, 1]:
        cat = 2
    elif counts[0] == 2:
        cat = 1
    else:
        cat = 0
    return (cat, values)


def best_hands(hands):
    keys = [_key(h) for h in hands]
    best = max(keys)
    return [h for h, k in zip(hands, keys) if k == best]
