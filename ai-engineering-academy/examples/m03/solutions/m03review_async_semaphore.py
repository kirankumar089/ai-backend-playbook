"""
Module 3 REVIEW (m03review) - exercise 6: async gather with a semaphore, no network.

    python solutions/m03review_async_semaphore.py      (run from examples/m03)

The exercise: look up 8 tickets concurrently with at most 3 requests in
flight, retrying seeded 500s with backoff, and hand the results back in the
INPUT order. No network: the server is an httpx.MockTransport handler we own
(exactly as in m03/async-and-apis). The robust client get_json (timeout,
retry, seeded jitter) is imported from the lesson's module rather than
duplicated.

Deterministic: fixed faults, seeded jitter, and the only sleeps are real but
tiny; NOTHING in the printed output is a measured time.
"""
import asyncio
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # examples/m03
from pycore2_async_httpx import get_json                        # noqa: E402

import httpx                                                    # noqa: E402

# the "server": every endpoint answers after a short in-process wait; two of
# them fail a fixed number of times first. Faults are OURS, so the run is
# reproducible - no network, no keys, no clock in the output.
FAULTS = {"/ticket/T-00021": 1, "/ticket/T-00054": 2}     # 500s left per path
VALUES = {"/ticket/T-00007": 7, "/ticket/T-00013": 13, "/ticket/T-00021": 21,
          "/ticket/T-00033": 33, "/ticket/T-00042": 42, "/ticket/T-00054": 54,
          "/ticket/T-00068": 68, "/ticket/T-00099": 99}


async def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    await asyncio.sleep(0.01)                       # a short "network" wait
    if path in FAULTS and FAULTS[path] > 0:
        FAULTS[path] -= 1
        return httpx.Response(500, text="transient")
    return httpx.Response(200, json={"path": path, "value": VALUES[path]})


async def fetch_all(client, paths, *, limit, rng):
    """One task per path; the SEMAPHORE is the only thing holding the line.
    gather() hands the results back in the argument order, whatever order the
    calls finish in - here that is also checked explicitly."""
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
    paths = list(VALUES)                              # input order
    transport = httpx.MockTransport(handler)
    rng = random.Random(42)                           # seeded: reproducible backoff
    async with httpx.AsyncClient(transport=transport,
                                 timeout=httpx.Timeout(2.0)) as client:
        results, max_active = await fetch_all(client, paths, limit=3, rng=rng)

    print("8 lookups, limit=3, seeded faults: value and attempt trace per path")
    for path, body, trace in results:
        print(f"  {path:<16} {'; '.join(trace)}")
        print(f"  {'':<16} value={body['value']}")
    print()
    print("max simultaneously in flight:", max_active, "(the semaphore held the line)")
    print("input order kept:", [r[0] for r in results] == paths)
    print("paths that needed a retry:",
          ", ".join(r[0] for r in results if len(r[2]) > 1) or "none")
    print()
    print("what to notice: the semaphore is a concurrency LIMIT, not a speedup -")
    print("it exists because the server decides how much is abuse; the results come")
    print("back in the order you asked for, because gather promises that; and the")
    print("retried paths were served by the same in-process handler, no network touched.")


if __name__ == "__main__":
    asyncio.run(main())
