def test_cases():
    return [
        ("1h30m", 5400),
        ("45s", 45),
        ("2h5s", 7205),
        ("0m", 0),
        ("1h1m1s", 3661),
        ("007m", 420),
        ("3h", 10800),
        ("", "ValueError"),
        ("90", "ValueError"),
        ("30m1h", "ValueError"),
        ("1h1h", "ValueError"),
        ("1H", "ValueError"),
        ("-5m", "ValueError"),
        ("1h 30m", "ValueError"),
        ("5d", "ValueError"),
        ("h", "ValueError"),
    ]
