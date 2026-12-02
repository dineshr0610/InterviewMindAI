import asyncio


async def lookup_all(client, keys, timeout, default):
    distinct = list(dict.fromkeys(keys))

    async def one(key):
        try:
            return await asyncio.wait_for(client.lookup(key), timeout)
        except asyncio.TimeoutError:
            return default
        except Exception as exc:
            return f"error:{type(exc).__name__}"

    values = await asyncio.gather(*(one(k) for k in distinct))
    return dict(zip(distinct, values))
