import random


def call_with_retry(client, prompt, max_attempts, base_delay, max_delay, seed, sleep):
    rng = random.Random(seed)
    for attempt in range(1, max_attempts + 1):
        try:
            return client.complete(prompt)
        except Exception as exc:
            if not getattr(exc, "retryable", False) or attempt == max_attempts:
                raise
            delay = min(max_delay, base_delay * 2 ** (attempt - 1))
            wait = delay * (0.5 + 0.5 * rng.random())
            hint = getattr(exc, "retry_after", None)
            if hint is not None:
                wait = max(wait, hint)
            sleep(wait)
