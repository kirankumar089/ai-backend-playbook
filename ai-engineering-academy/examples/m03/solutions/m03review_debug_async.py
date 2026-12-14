"""
Module 3 REVIEW (m03review) - debugging scenario 5: a blocking call inside async code.

    python solutions/m03review_debug_async.py      (run from examples/m03)

THE BUG (taught in m03/async-and-apis): four ticket lookups are gathered, and
each one does time.sleep(0.25) inside its async def - as if it were
asyncio.sleep. time.sleep blocks the ONE thread the event loop runs on, so the
four waits run one after another instead of overlapping: gathered waits take
about FOUR times as long as they should, and every other coroutine freezes too.

The seconds printed below are REAL but machine-specific (this capture is marked
timing=True): read the RATIO, not the digits. Deterministic in everything else.
"""
import asyncio
import time


async def lookup_blocking(ticket_id):
    time.sleep(0.25)                     # the bug: blocks the whole event loop
    return ticket_id


async def lookup_async(ticket_id):
    await asyncio.sleep(0.25)            # the fix: a yield point, the loop can switch
    return ticket_id


async def main():
    tickets = ["T-101", "T-102", "T-103", "T-104"]

    start = time.perf_counter()
    results = await asyncio.gather(*[lookup_blocking(t) for t in tickets])
    blocking_elapsed = time.perf_counter() - start
    print(f"four 0.25 s waits gathered, time.sleep version:   {blocking_elapsed:.2f} s")
    print(f"    results: {results}")

    start = time.perf_counter()
    results = await asyncio.gather(*[lookup_async(t) for t in tickets])
    async_elapsed = time.perf_counter() - start
    print(f"four 0.25 s waits gathered, asyncio.sleep version: {async_elapsed:.2f} s")
    print(f"    results: {results}")

    print()
    print(f"the symptom: the 'concurrent' version took about "
          f"{blocking_elapsed / async_elapsed:.0f}x longer than the fixed one.")
    print("    four waits of 0.25 s should overlap to about 0.25 s total; instead they")
    print("    ran back to back, about 1 s total - and while each sleep ran, every")
    print("    other coroutine, health check and heartbeat on the loop was frozen.")
    print()
    print("the diagnosis: async def does NOT create a thread. Everything runs on one")
    print("thread, and the loop can only switch at an await. time.sleep never yields,")
    print("so the loop cannot run anyone else: 'async' bought nothing. The same applies")
    print("to a slow CPU-bound loop, requests/httpx sync calls, or any blocking I/O")
    print("inside async code.")
    print()
    print("the fix: await asyncio.sleep(...) for waits; an async client (httpx.AsyncClient)")
    print("for HTTP. A CPU-bound or blocking library call belongs in a separate process")
    print("or thread, never inline in the loop.")
    print()
    print("prevention: when a gathered batch takes roughly the SUM of its waits instead")
    print("of the longest one, look for a blocking call in the coroutine. The lesson's")
    print("measured capture (m03/pycore2_async_basics) shows this exact bug: the four")
    print("gathered time.sleep waits ran serialised, the asyncio.sleep waits overlapped.")


if __name__ == "__main__":
    asyncio.run(main())
