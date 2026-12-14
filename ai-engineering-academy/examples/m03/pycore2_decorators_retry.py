"""
Module 3, lesson "Decorators, exceptions, file handling and JSON" - decorators that earn their keep.

    python pycore2_decorators_retry.py

Three decorators, built or inspected so nothing is hidden:
  1. timed()   - measure how long one call took (the experiment-workhorse decorator)
  2. retry()   - retry a call with exponential backoff and jitter, driven by a FAKE clock
                 so the whole demonstration runs in microseconds and is deterministic
  3. functools.lru_cache - not written by us, but shown through its hit/miss counters

The fake clock is the testability point: a retry decorator that really sleeps would make
both the test and this captured output slow, and the delays would depend on the machine.
"""
import functools
import random
import time


# ---------------------------------------------------------------- 1. a timing decorator
def timed(func):
    """Print how long one call took. A decorator is just a function that takes a function."""
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"    [timed] {func.__name__} took {elapsed:.6f} s")
        return result
    return wrapper


def demo_timed():
    print("demo 0: the timing decorator")
    @timed
    def count_words(text):
        return {w: text.split().count(w) for w in set(text.split())}

    n = count_words("login broken after password reset password reset again")
    print(f"    result: {dict(sorted(n.items()))}")


# ------------------------------------------------------- 2. retry with backoff and jitter
class FakeClock:
    """Stands in for time. Sleeps are recorded, not slept, and the demo stays instant."""

    def __init__(self):
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(round(seconds, 3))

    def total(self):
        return round(sum(self.sleeps), 3)


class FlakyServiceError(Exception):
    """Raised by our pretend remote service when it is having a bad day."""


def retry(*, attempts, base, factor, cap, clock, rng):
    """Decorator factory: run the function up to `attempts` times.

    The wait before retry number k is a random fraction of base * factor**(k-1), capped
    at `cap`. The random part (jitter) stops many callers from retrying in lockstep.
    `clock` and `rng` are injected, so the test is instant and deterministic.
    """
    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last = None
            for k in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except FlakyServiceError as exc:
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


def demo_recovers():
    print("demo 1: a flaky call that recovers (fake clock, seeded jitter)")
    clock = FakeClock()
    state = {"calls": 0}

    @retry(attempts=6, base=0.2, factor=2.0, cap=1.6, clock=clock, rng=random.Random(7).random)
    def flaky_lookup(ticket_id):
        state["calls"] += 1
        if state["calls"] < 4:
            raise FlakyServiceError(f"simulated outage on call {state['calls']}")
        return {"ticket_id": ticket_id, "priority": "high"}

    result = flaky_lookup("T-00042")
    print(f"    result: {result}")
    print(f"    calls made: {state['calls']}")
    print(f"    sleeps recorded: {clock.sleeps}")
    print(f"    fake total wait: {clock.total()} s")
    print(f"    worst case without jitter: 0.20 + 0.40 + 0.80 = {0.2 + 0.4 + 0.8:.2f} s")


def demo_gives_up():
    print("demo 2: a call that never recovers -> the last exception is chained")
    clock = FakeClock()

    @retry(attempts=3, base=0.2, factor=2.0, cap=1.6, clock=clock, rng=random.Random(7).random)
    def always_down():
        raise FlakyServiceError("simulated outage")

    try:
        always_down()
    except RuntimeError as exc:
        print(f"    caught: {exc}")
        print(f"    direct cause: {type(exc.__cause__).__name__}: {exc.__cause__}")
    print(f"    sleeps recorded: {clock.sleeps}")


# ------------------------------------------------------------- 3. functools.lru_cache
@functools.lru_cache(maxsize=128)
def word_score(word):
    """A pretend-expensive computation; the cache key is the argument AS PASSED."""
    total = sum((ord(ch) - 96) for ch in word.lower() if ch.isalpha())
    return round(total / max(len(word), 1), 2)


def demo_cache():
    print("demo 3: functools.lru_cache, seen through its counters")
    words = ["login", "LOGIN", "outage", "login", "billing", "outage", "login", "spam"]
    scores = [word_score(w) for w in words]
    print(f"    words:  {words}")
    print(f"    scores: {scores}")
    info = word_score.cache_info()
    print(f"    cache_info: hits={info.hits} misses={info.misses} maxsize={info.maxsize} currsize={info.currsize}")
    print(f"    check: {len(words)} calls, {len(set(words))} distinct argument strings "
          f"-> misses={len(set(words))}, hits={len(words) - len(set(words))}")
    print("    'LOGIN' and 'login' are DIFFERENT cache keys: lru_cache keys on the")
    print("    argument as passed, not on what the function does with it (5 stored, not 4).")
    word_score("login")
    info = word_score.cache_info()
    print(f"    after one more exact repeat of 'login': hits={info.hits} misses={info.misses}")
    try:
        word_score(["not", "hashable"])
    except TypeError as exc:
        print(f"    a list argument cannot be a cache key: {type(exc).__name__}")


def demo_wraps():
    print("demo 4: what functools.wraps protects")
    def without_wraps(func):
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        return wrapper

    def with_wraps(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        return wrapper

    @without_wraps
    def a():
        """original docstring A"""
        return "A"

    @with_wraps
    def b():
        """original docstring B"""
        return "B"

    print(f"    without @wraps: __name__={a.__name__!r}, __doc__={a.__doc__!r}")
    print(f"    with    @wraps: __name__={b.__name__!r}, __doc__={b.__doc__!r}")
    print("    the name is what tracebacks, loggers and help() print - without @wraps")
    print("    every decorated function reports itself as 'wrapper'.")


def main():
    demo_timed()
    print()
    demo_recovers()
    print()
    demo_gives_up()
    print()
    demo_cache()
    print()
    demo_wraps()


if __name__ == "__main__":
    main()
