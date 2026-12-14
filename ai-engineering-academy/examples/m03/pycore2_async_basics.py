"""
Module 3, lesson "Async programming and calling HTTP APIs" - the event loop,
measured: what concurrency costs, what a blocking call costs, and the tools
(tasks, gather, timeouts, cancellation, semaphores).

    python pycore2_async_basics.py      (run from examples/m03)

Everything here is standard library; no network, no keys. Timings are printed
with two decimals and DO differ between machines and runs (the capture file
checks only the number of lines): the PATTERN is the durable result -
"one thread, and awaiting is what shares it".
"""
import asyncio
import time

WAIT = 0.25          # seconds, one "unit of work" in section B


async def step(name, steps):
    """Yield control between prints so two coroutines visibly interleave."""
    for i in range(1, steps + 1):
        print(f"    {name} step {i}")
        await asyncio.sleep(0)      # 0 still means: hand control back to the loop


async def demo_one_thread():
    print("A. one thread, two coroutines, explicit hand-backs")
    print("   asyncio.sleep(0) = 'nothing to wait for, just take someone else'")
    await asyncio.gather(step("worker-1", 3), step("worker-2", 3))
    print("   -> the two workers alternate: the loop runs whoever is ready.")
    print("   -> no parallelism: nothing happened at the same instant.")
    print()


async def blocking_wait():
    time.sleep(WAIT)                # blocks THE ONE THREAD the loop runs on


async def awaitable_wait():
    await asyncio.sleep(WAIT)       # tells the loop "I'm waiting, run someone else"


async def demo_blocking_vs_awaiting():
    print(f"B. four waits of {WAIT:.2f} s each, gathered (the measured bug)")
    n = 4
    t0 = time.perf_counter()
    await asyncio.gather(*[blocking_wait() for _ in range(n)])
    blocked = time.perf_counter() - t0
    t0 = time.perf_counter()
    await asyncio.gather(*[awaitable_wait() for _ in range(n)])
    awaitable = time.perf_counter() - t0
    print(f"   {'time.sleep x' + str(n):<28} {blocked:5.2f} s   (serialized: the loop never ran)")
    print(f"   {'asyncio.sleep x' + str(n):<28} {awaitable:5.2f} s   (overlapped: the loop switched)")
    print(f"   -> a blocking call does not just wait - it STOPS EVERYTHING.")
    print("   -> 'async' buys nothing until the blocking call is replaced or moved out.")
    print()


async def lookup(ticket_id, seconds, done_order):
    await asyncio.sleep(seconds)
    done_order.append(ticket_id)                        # completion order
    return f"{ticket_id}={seconds * 100:.0f}ms"         # a fake 'minutes' value


async def demo_gather_order():
    print("C. gather: completion order vs result order")
    done_order = []
    results = await asyncio.gather(
        lookup("T-101", 0.03, done_order),
        lookup("T-102", 0.01, done_order),
        lookup("T-103", 0.02, done_order),
    )
    print(f"   finished in this order:  {', '.join(done_order)}")
    print(f"   gather returns this order: {', '.join(results)}")
    print("   -> the awaitables run in the order given; they FINISH whenever their")
    print("      wait ends; gather hands back a list in the ARGUMENT order.")
    print()


async def demo_tasks_and_timeout():
    print("D. tasks, a timeout, and a cancellation")
    task = asyncio.create_task(asyncio.sleep(0.30), name="slow-job")
    print("   task created (it is already running; nothing awaits it yet)")
    await asyncio.sleep(0.01)
    try:
        async with asyncio.timeout(0.05):               # Python 3.11+
            await task
        print("   slow-job finished (it should not have)")
    except TimeoutError:
        print("   asyncio.timeout(0.05): TimeoutError raised, the job was cancelled")
        try:
            await task
        except asyncio.CancelledError:
            print("   awaiting the cancelled task: CancelledError (the job is gone)")

    task2 = asyncio.create_task(asyncio.sleep(0.30), name="another-job")
    await asyncio.sleep(0.01)
    task2.cancel()                                       # ask the loop to cancel it
    try:
        await task2
    except asyncio.CancelledError:
        print("   task.cancel() then await: CancelledError - cancellations are")
        print("   cooperative: the job stops at its next await point")

    try:
        await asyncio.wait_for(asyncio.sleep(0.30), timeout=0.05)
    except TimeoutError:
        print("   asyncio.wait_for(sleep, 0.05): same TimeoutError, older spelling")
    print()


async def demo_semaphore():
    print("E. a semaphore as a concurrency limit (this is rate limiting)")
    limit, workers, unit = 3, 10, 0.05
    sem = asyncio.Semaphore(limit)
    active, max_active = [0], [0]

    async def work(i):
        async with sem:                                  # at most 3 inside at once
            active[0] += 1
            max_active[0] = max(max_active[0], active[0])
            await asyncio.sleep(unit)
            active[0] -= 1
            return i

    t0 = time.perf_counter()
    done = await asyncio.gather(*[work(i) for i in range(workers)])
    elapsed = time.perf_counter() - t0
    print(f"   {workers} jobs x {unit:.2f} s, semaphore({limit}): {elapsed:.2f} s, "
          f"max simultaneously inside: {max_active[0]}")
    print(f"   -> the limit is enforced by the semaphore, not by luck: no more than")
    print("      3 jobs were 'with the resource' at any instant, and the count proves it.")
    print()


async def main():
    await demo_one_thread()
    await demo_blocking_vs_awaiting()
    await demo_gather_order()
    await demo_tasks_and_timeout()
    await demo_semaphore()
    print("one thread, one loop, many waits in flight: await is the mechanism,")
    print("and a blocking call is the one thing that breaks it.")


if __name__ == "__main__":
    asyncio.run(main())
