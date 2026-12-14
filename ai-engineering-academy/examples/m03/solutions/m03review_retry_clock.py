"""
Module 3 REVIEW (m03review) - exercise 2: test a retry decorator with a fake clock.

    python solutions/m03review_retry_clock.py      (run from examples/m03)

The exercise: write retry() as a decorator factory with exponential backoff and
jitter, then TEST it with a fake clock and a seeded random generator, so the
test runs instantly and prints the same numbers on every machine. This is the
testability point from m03/decorators-exceptions-files-json: a retry that really
sleeps makes tests slow and machine-dependent; inject the clock and the rng.

Deterministic: the only 'time' in the output comes from FakeClock.sleeps and
random.Random(11); nothing here measures wall time.
"""
import functools
import random


class FakeClock:
    """Stands in for time. Sleeps are recorded, not slept."""

    def __init__(self):
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(round(seconds, 3))

    def total(self):
        return round(sum(self.sleeps), 3)


class TicketServiceError(Exception):
    """Raised by our pretend remote ticket service when it is having a bad day."""


def retry(*, attempts, base, factor, cap, clock, rng):
    """Decorator factory: run the function up to `attempts` times.

    The wait before retry k is a random fraction of base * factor**(k-1),
    capped at `cap` (jitter stops many callers retrying in lockstep).
    clock and rng are injected, so tests are instant and deterministic.
    Gives up with RuntimeError, chained `from` the last underlying exception.
    """
    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last = None
            for k in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except TicketServiceError as exc:
                    last = exc
                    if k == attempts:
                        break
                    limit = min(cap, base * factor ** (k - 1))
                    delay = rng() * limit
                    print(f"    attempt {k} failed: {exc} -> sleep {delay:.3f} s (limit {limit:.2f})")
                    clock.sleep(delay)
            raise RuntimeError(f"gave up after {attempts} attempts") from last
        return wrapper
    return decorate


def main():
    # ---- a call that recovers: two failures, then success -------------------
    print("case 1: recovers on the third attempt (fake clock, seeded jitter)")
    clock = FakeClock()
    state = {"calls": 0}

    @retry(attempts=4, base=0.2, factor=2.0, cap=1.6,
           clock=clock, rng=random.Random(11).random)
    def fetch_ticket(ticket_id):
        state["calls"] += 1
        if state["calls"] < 3:
            raise TicketServiceError(f"simulated outage on call {state['calls']}")
        return {"ticket_id": ticket_id, "priority": "high"}

    result = fetch_ticket("T-00105")
    print(f"    result: {result}")
    print(f"    calls made: {state['calls']}")
    print(f"    sleeps recorded: {clock.sleeps}")
    print(f"    fake total wait: {clock.total()} s")
    # the test can assert on the recorded waits without ever sleeping:
    # retry 1 waits below the 0.20 s limit, retry 2 below the 0.40 s limit
    assert len(clock.sleeps) == 2 and state["calls"] == 3
    assert 0.0 <= clock.sleeps[0] <= 0.2 and 0.0 <= clock.sleeps[1] <= 0.4
    print("    asserts on the recorded waits: PASS (no real sleep happened)")

    # ---- a call that never recovers: the give-up is chained ----------------
    print()
    print("case 2: never recovers -> RuntimeError chained from the last failure")
    clock2 = FakeClock()

    @retry(attempts=3, base=0.2, factor=2.0, cap=1.6,
           clock=clock2, rng=random.Random(11).random)
    def always_down():
        raise TicketServiceError("simulated outage")

    try:
        always_down()
    except RuntimeError as exc:
        print(f"    caught: {exc}")
        print(f"    direct cause: {type(exc.__cause__).__name__}: {exc.__cause__}")
        assert type(exc.__cause__).__name__ == "TicketServiceError"
    print(f"    sleeps recorded: {clock2.sleeps}")

    # ---- what functools.wraps protected ------------------------------------
    print()
    print("case 3: the decorator did not eat the function's identity")
    print(f"    fetch_ticket.__name__ = {fetch_ticket.__name__!r} "
          "(tracebacks, loggers and help() print this name)")
    assert fetch_ticket.__name__ == "fetch_ticket"


if __name__ == "__main__":
    main()
