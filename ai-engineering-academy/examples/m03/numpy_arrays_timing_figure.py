"""NumPy loop-versus-array timings at increasing sizes; machine-specific figure."""
import time

import matplotlib.pyplot as plt
import numpy as np

from figstyle import ROOT, save, setup


def loop_sum(values):
    total = 0.0
    for value in values:
        total += value * value
    return total


def main():
    setup()
    rng = np.random.default_rng(17)
    sizes = [10, 100, 1000, 10000, 100000]
    loop_times = []
    array_times = []
    for size in sizes:
        values = rng.random(size)
        repeats = max(3, 100000 // size)
        start = time.perf_counter()
        for _ in range(repeats):
            loop_sum(values)
        loop_times.append((time.perf_counter() - start) / repeats)
        start = time.perf_counter()
        for _ in range(repeats):
            np.sum(values * values)
        array_times.append((time.perf_counter() - start) / repeats)
    print("timing machine: author environment; each point is mean seconds per call")
    for size, loop_time, array_time in zip(sizes, loop_times, array_times):
        print(f"n={size}: loop={loop_time:.8f} s; array={array_time:.8f} s")
    fig, ax = plt.subplots()
    ax.plot(sizes, loop_times, marker="o", linestyle="-", label="Python loop")
    ax.plot(sizes, array_times, marker="s", linestyle="--", label="NumPy expression")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Number of values (log scale)")
    ax.set_ylabel("Seconds per call (log scale)")
    ax.set_title("Loop and NumPy expression: measured on this machine")
    ax.legend(loc="upper left")
    fig.subplots_adjust(bottom=0.2)
    fig.text(0.5, 0.04, "Machine-specific timing; includes array-expression allocation", ha="center", fontsize=8)
    out = save(fig, "m03/numpy_loop_vector_time")
    print("figure:", out.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
