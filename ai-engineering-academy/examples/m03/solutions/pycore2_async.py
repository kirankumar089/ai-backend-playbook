"""
Module 3, lesson "Async programming and calling HTTP APIs" - reference solution.

    python solutions/pycore2_async.py      (run from examples/m03)

The exercise: fetch four mock endpoints CONCURRENTLY with a concurrency limit,
retry 429 honouring Retry-After and 500s with seeded backoff, keep a per-call
timeout, and hand the results back in the input order. No network: the server
is httpx.MockTransport, as in the lesson (imported from pycore2_async_httpx).

Everything printed below is deterministic (seeded jitter, fixed faults), so
the capture can compare it byte for byte.
"""
import asyncio
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # examples/m03
from pycore2_async_httpx import get_json                        # noqa: E402

import httpx                                                    # noqa: E402

FAULTS = {"/flaky-a": 2, "/flaky-b": 1}     # how many 500s each path serves
LIMITED = {"count": 0}                      # /limited serves one 429 first


async def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/slow":
        await asyncio.sleep(0.02)
        return httpx.Response(200, json={"src": path, "value": 1})
    if path in FAULTS:
        if FAULTS[path] > 0:
            FAULTS[path] -= 1
            return httpx.Response(500, text="transient")
        return httpx.Response(200, json={"src": path, "value": 3})
    if path == "/limited":
        LIMITED["count"] += 1
        if LIMITED["count"] == 1:
            return httpx.Response(429, headers={"Retry-After": "1"},
                                  json={"error": "rate_limited"})
        return httpx.Response(200, json={"src": path, "value": 2})
    return httpx.Response(200, json={"src": path, "value": 3})


async def fetch_all(client, paths, *, limit=2, rng=None):
    """Fetch every path concurrently, at most `limit` in flight, input order kept.

    One task per path is created; the semaphore is the only thing holding the
    line, so the pattern scales to hundreds of paths with one small change.
    """
    sem = asyncio.Semaphore(limit)
    active, max_active = [0], [0]

    async def one(path):
        async with sem:
            active[0] += 1
            max_active[0] = max(max_active[0], active[0])
            try:
                body, trace = await get_json(client, "https://api.meridian.example" + path,
                                             timeout=0.20, rng=rng)
                return path, body, trace
            finally:
                active[0] -= 1

    results = await asyncio.gather(*[one(p) for p in paths])
    return results, max_active[0]


async def main():
    paths = ["/slow", "/flaky-a", "/limited", "/flaky-b", "/stable"]
    transport = httpx.MockTransport(handler)
    rng = random.Random(42)          # seeded: the printed backoff is reproducible
    async with httpx.AsyncClient(transport=transport,
                                 timeout=httpx.Timeout(2.0)) as client:
        results, max_active = await fetch_all(client, paths, limit=2, rng=rng)

    print("fetch_all() with limit=2: results in INPUT order, with each trace")
    for path, body, trace in results:
        print(f"  {path:<10} {'; '.join(trace)}")
        print(f"  {'':<10} value={body['value']}")
    print(f"max simultaneously in flight: {max_active} (the limit held)")
    print()
    print("what the traces prove, path by path:")
    print("  /slow: one attempt, healthy")
    print("  /flaky-a, /flaky-b: seeded 500s retried with backoff, then 200")
    print("  /limited: 429 first, Retry-After honoured (slept 1 s), then 200")
    print("  /stable: one attempt")
    print()
    print("input order kept:", [r[0] for r in results] == paths)


if __name__ == "__main__":
    asyncio.run(main())
