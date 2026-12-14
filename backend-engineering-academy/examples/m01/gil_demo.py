"""
Module 1 / Topic 4 - concurrency is not parallelism, and Python makes the difference visible.

CPU-bound work (pure computation) done 4 times:
  sequential : one after another
  threads    : 4 threads in one process   -> no speedup while the Global Interpreter Lock (GIL) is on
  processes  : 4 processes                -> real parallelism, each process has its own interpreter

Waiting (I/O-bound) work is different: threads DO help there, because a waiting thread releases the GIL.
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

WORKERS = 4
LOOPS = 25_000_000      # large enough that starting a process (~0.1 s) is small next to the work itself


def cpu_bound(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total


def timed(label: str, func) -> float:
    start = time.perf_counter()
    func()
    elapsed = time.perf_counter() - start
    print(f"{label:<12}: {elapsed:5.2f} s")
    return elapsed


def sequential() -> None:
    for _ in range(WORKERS):
        cpu_bound(LOOPS)


def with_threads() -> None:
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        list(pool.map(cpu_bound, [LOOPS] * WORKERS))


def with_processes() -> None:
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        list(pool.map(cpu_bound, [LOOPS] * WORKERS))


if __name__ == "__main__":      # required: worker processes re-import this file on macOS/Windows
    gil = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else True
    print(f"Python {sys.version.split()[0]}, GIL enabled: {gil}")
    base = timed("sequential", sequential)
    t = timed("4 threads", with_threads)
    p = timed("4 processes", with_processes)
    print(f"threads vs sequential  : {base / t:.1f}x    processes vs sequential: {base / p:.1f}x")
