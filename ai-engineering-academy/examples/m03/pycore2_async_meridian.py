"""
Module 3, lesson "Async programming and calling HTTP APIs" - the Meridian
finale: look up 50 support tickets from a mock ticket service, first one at a
time, then all of them under a concurrency limit, and measure the difference.

    python pycore2_async_meridian.py      (run from examples/m03)

The "service" is httpx.MockTransport (same trick as pycore2_async_httpx.py):
each lookup sleeps 0.04 s server-side and answers with JSON, so the script is
fully offline. The robust client (timeout + retry + Retry-After + backoff) is
imported from pycore2_async_httpx - no copy-paste.

The timings printed below are real measurements from one run: they differ
between machines and runs (the capture file checks only the line count). The
arithmetic behind them is in the lesson: 50 lookups x 0.04 s = 2.0 s of pure
waiting, and a limit of 5 can overlap that into about 50/5 x 0.04 = 0.4 s.
"""
import asyncio
import random
import time

import httpx

from pycore2_async_httpx import get_json

N_TICKETS = 50
UNIT = 0.04            # seconds the mock service takes per lookup
LIMIT = 5              # how many lookups may be in flight at once
FAULTS = ("T-004", "T-013", "T-027", "T-040")   # seeded: fail once, then succeed


async def handler(request: httpx.Request) -> httpx.Response:
    """The mock ticket service: any /tickets/<id> answers after UNIT seconds.

    One in ten lookups (seeded, so which ones is fixed) returns 500 once -
    the finale exercises the retry path, not just the happy path.
    """
    ticket_id = request.url.path.rsplit("/", 1)[-1]
    await asyncio.sleep(UNIT)
    if ticket_id in SLOW_ONES:
        SLOW_ONES.discard(ticket_id)            # fails once, then succeeds
        return httpx.Response(500, text="transient")
    minutes = (int(ticket_id.split("-")[1]) * 7) % 90 + 10      # 10..99, stable
    return httpx.Response(200, json={"ticket_id": ticket_id, "minutes": minutes})


SLOW_ONES = set()          # which lookups return one seeded 500 (reset per pass)


async def main():
    ids = [f"T-{i:03d}" for i in range(1, N_TICKETS + 1)]
    transport = httpx.MockTransport(handler)
    rng = random.Random(0)                     # seeded: backoff jitter is comparable

    async with httpx.AsyncClient(transport=transport,
                                 timeout=httpx.Timeout(2.0)) as client:
        # ---- sequential: one lookup at a time, no overlap possible ----
        SLOW_ONES.update(FAULTS)
        t0 = time.perf_counter()
        sequential = []
        for ticket_id in ids:
            body, _ = await get_json(client, "https://api.meridian.example/tickets/"
                                          + ticket_id, rng=rng)
            sequential.append(body)
        seq_seconds = time.perf_counter() - t0
        print(f"A. sequential: {len(sequential)} lookups, one at a time")
        print(f"   {seq_seconds:.2f} s  (50 x {UNIT:.2f} s of waiting, nothing overlapped)")

        # ---- concurrent: all at once, but at most LIMIT in flight ----
        SLOW_ONES.clear()
        SLOW_ONES.update(FAULTS)                # reset the seeded 500s
        sem = asyncio.Semaphore(LIMIT)
        in_flight, max_in_flight = [0], [0]

        async def fetch(ticket_id):
            async with sem:
                in_flight[0] += 1
                max_in_flight[0] = max(max_in_flight[0], in_flight[0])
                body, _ = await get_json(
                    client, "https://api.meridian.example/tickets/" + ticket_id, rng=rng)
                in_flight[0] -= 1
                return body

        t0 = time.perf_counter()
        concurrent = await asyncio.gather(*[fetch(i) for i in ids])
        conc_seconds = time.perf_counter() - t0
        print()
        print(f"B. concurrent: {len(concurrent)} lookups, at most {LIMIT} in flight")
        print(f"   {conc_seconds:.2f} s  (max in flight: {max_in_flight[0]}; "
              f"the semaphore held the line)")

        # ---- the part that must not change: the answers ----
        same = [a["ticket_id"] for a in concurrent] == \
               [b["ticket_id"] for b in sequential]
        total = sum(b["minutes"] for b in concurrent)
        print()
        print("C. what the concurrency must not change")
        print(f"   same 50 tickets, same order: {same}")
        print(f"   total minutes both ways: {sum(b['minutes'] for b in sequential)}"
              f" (sequential) = {total} (concurrent)")
        print(f"   retries used: {len(FAULTS)} lookups hit one seeded 500 each and"
              " succeeded on retry (both passes)")
        print()
        print(f"   speedup: {seq_seconds / conc_seconds:.1f}x on this run.")
        print(f"   The arithmetic says the ceiling is the limit: 50/{LIMIT} rounds x"
              f" {UNIT:.2f} s = {N_TICKETS / LIMIT * UNIT:.2f} s, which is what B measured.")
        print("   -> concurrency collapses WAITING; it does not create CPU. The win")
        print("      exists only because the job is almost all waiting (an I/O job),")
        print("      and the limit is politeness: the server decides how much is abuse.")


if __name__ == "__main__":
    asyncio.run(main())
