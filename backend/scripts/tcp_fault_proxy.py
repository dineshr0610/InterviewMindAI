"""Tiny TCP proxy for fault-injection tests (development only).

Forwards 127.0.0.1:<listen> to <host>:<port>. Used to simulate a Supabase outage and recovery without
restarting the backend: stop this proxy (outage), start it again (recovery).

    python scripts/tcp_fault_proxy.py --listen 65432 --target db.<project-ref>.supabase.co:5432
"""

from __future__ import annotations

import argparse
import asyncio


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        writer.close()


async def main(listen: int, host: str, port: int) -> None:
    async def handle(client_r, client_w):
        try:
            up_r, up_w = await asyncio.open_connection(host, port)
        except OSError:
            client_w.close()
            return
        await asyncio.gather(pipe(client_r, up_w), pipe(up_r, client_w))

    server = await asyncio.start_server(handle, "127.0.0.1", listen)
    print(f"proxy 127.0.0.1:{listen} -> {host.split('.')[0]}...:{port}", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", type=int, default=65432)
    ap.add_argument("--target", required=True, help="host:port")
    a = ap.parse_args()
    h, p = a.target.rsplit(":", 1)
    asyncio.run(main(a.listen, h, int(p)))
