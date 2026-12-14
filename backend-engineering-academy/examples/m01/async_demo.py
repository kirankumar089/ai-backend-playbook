"""
Module 1 / Topic 5 - the same "200 requests that wait" idea in Python, plus the classic async mistake.

20 tasks, each waits 0.1 s.
  1. sequential, blocking          -> 20 x 0.1 = ~2.0 s
  2. 20 threads                    -> ~0.1 s   (threads wait in parallel)
  3. asyncio, one thread           -> ~0.1 s   (the event loop switches tasks while they wait)
  4. asyncio but BLOCKING call     -> ~2.0 s   (time.sleep freezes the whole event loop - the bug)
  5. asyncio + to_thread           -> ~0.2 s   (the fix when you must call blocking code)

Why case 5 is not 0.1 s: asyncio.to_thread uses the loop's default thread pool, which has only
min(32, cpu_count + 4) workers (14 on a 10-core machine). 20 blocking tasks therefore run in two waves.
The blocking call no longer freezes the event loop, but the pool size is still a hard limit.
"""
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

TASKS = 20
WAIT = 0.1


def blocking_call() -> None:
    time.sleep(WAIT)


async def non_blocking_call() -> None:
    await asyncio.sleep(WAIT)          # "wake me up in 0.1 s, run someone else meanwhile"


async def broken_async_call() -> None:
    time.sleep(WAIT)                   # BUG: blocks the only thread the event loop has


async def fixed_async_call() -> None:
    await asyncio.to_thread(blocking_call)   # runs the blocking function on a worker thread


def timed(label: str, func) -> None:
    start = time.perf_counter()
    func()
    print(f"{label:<42}: {time.perf_counter() - start:5.2f} s")


def sequential() -> None:
    for _ in range(TASKS):
        blocking_call()


def threaded() -> None:
    with ThreadPoolExecutor(max_workers=TASKS) as pool:
        for _ in range(TASKS):
            pool.submit(blocking_call)


def run_async(coroutine_function):
    async def main():
        await asyncio.gather(*(coroutine_function() for _ in range(TASKS)))
    return lambda: asyncio.run(main())


if __name__ == "__main__":
    print(f"{TASKS} tasks, each waits {WAIT} s")
    timed("1. sequential, blocking", sequential)
    timed("2. thread pool (20 threads)", threaded)
    timed("3. asyncio + await asyncio.sleep", run_async(non_blocking_call))
    timed("4. asyncio + time.sleep (the mistake)", run_async(broken_async_call))
    timed("5. asyncio + asyncio.to_thread (the fix)", run_async(fixed_async_call))
