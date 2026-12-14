"""
Module 3, lesson "Async programming and calling HTTP APIs" - the timing figure.

    python pycore2_async_fig_timing.py      (run from examples/m03)

Draws the measured wall-clock time of the Meridian 50-ticket lookup job
(50 mock lookups, 0.04 s each) under different concurrency limits, against the
arithmetic ceiling 50/limit x 0.04 s. The mock service and the robust client
are imported from the lesson's own scripts, so the figure and the lesson's
captured output are the same experiment.

Writes assets/img/m03/pycore2_async_fig_timing.png.
"""
import asyncio
import random
import time

import httpx

import pycore2_async_meridian as m          # the mock service + constants
from figstyle import setup, save             # noqa: I100 - local module
import matplotlib.pyplot as plt


async def run_pass(limit):
    """One measured pass of the 50-ticket job with the given limit."""
    ids = [f"T-{i:03d}" for i in range(1, m.N_TICKETS + 1)]
    m.SLOW_ONES.clear()                      # this pass measures the happy path
    rng = random.Random(0)
    transport = httpx.MockTransport(m.handler)
    sem = asyncio.Semaphore(limit)

    async with httpx.AsyncClient(transport=transport,
                                 timeout=httpx.Timeout(2.0)) as client:
        async def fetch(ticket_id):
            async with sem:
                body, _ = await m.get_json(
                    client, "https://api.meridian.example/tickets/" + ticket_id,
                    rng=rng)
                return body

        t0 = time.perf_counter()
        await asyncio.gather(*[fetch(i) for i in ids])
        return time.perf_counter() - t0


async def gather_measurements():
    limits = [1, 2, 5, 10]
    measured = []
    for limit in limits:
        seconds = await run_pass(limit)
        measured.append(seconds)
        print(f"limit {limit:>2}: measured {seconds:.2f} s, "
              f"ceiling {m.N_TICKETS / limit * m.UNIT:.2f} s")
    return limits, measured


def main():
    setup()
    limits, measured = asyncio.run(gather_measurements())
    ceilings = [m.N_TICKETS / k * m.UNIT for k in limits]
    names = [f"limit {k}" for k in limits]

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    x = range(len(limits))
    ax.bar([i - 0.18 for i in x], measured, width=0.36, color="#0891b2",
           edgecolor="black", linewidth=0.6, label="measured (one run)")
    ax.bar([i + 0.18 for i in x], ceilings, width=0.36, color="#f59e0b",
           edgecolor="black", linewidth=0.6, label=f"arithmetic: 50/limit x {m.UNIT:.2f} s")
    for i, (v, c) in enumerate(zip(measured, ceilings)):
        ax.text(i - 0.18, v + max(measured) * 0.02, f"{v:.2f} s", ha="center",
                va="bottom", fontsize=9.5, fontweight="bold")
        ax.text(i + 0.18, c + max(measured) * 0.02, f"{c:.2f} s", ha="center",
                va="bottom", fontsize=9.5)
    ax.set_xticks(list(x), names)
    ax.set_ylabel("wall-clock time for the 50-ticket job (s)")
    ax.set_title("The concurrency limit IS the ceiling: waiting overlaps, CPU does not")
    ax.set_ylim(0, max(measured) * 1.25)
    ax.grid(axis="y", alpha=0.4)
    ax.set_axisbelow(True)
    ax.legend()
    fig.tight_layout()
    out = save(fig, "m03/pycore2_async_fig_timing")
    print(f"wrote {out.relative_to(out.parents[2])}")


if __name__ == "__main__":
    main()
