import asyncio


async def fetch_all(client, urls, limit):
    if limit < 1:
        raise ValueError("limit must be >= 1")
    sem = asyncio.Semaphore(limit)
    distinct = list(dict.fromkeys(urls))

    async def one(url):
        async with sem:
            try:
                body = await client.get(url)
            except Exception as exc:
                return {"url": url, "ok": False, "error": type(exc).__name__}
            return {"url": url, "ok": True, "body": body}

    done = await asyncio.gather(*(one(u) for u in distinct))
    by_url = dict(zip(distinct, done))
    return [dict(by_url[u]) for u in urls]
