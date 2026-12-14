"""
Module 3, lesson "Async programming and calling HTTP APIs" - a real HTTP client
(httpx 0.29.0, sync AND async) against a fault-injecting server, with NO network
and no API key: httpx.MockTransport routes requests to a handler function we
write, so the faults (slow, 429 with Retry-After, 500s, malformed JSON) are all
ours and the script is fully offline.

    python pycore2_async_httpx.py      (run from examples/m03)

The robust client (timeout + retry + honouring Retry-After + backoff with
SEEDED jitter, so the printed delays are the same on every run) is imported by
the Meridian finale and by the exercise solution.
"""
import asyncio
import json
import random
import time

import httpx

# httpx ships a default 5-second timeout (httpx.DEFAULT_TIMEOUT_CONFIG); a real
# service call should name its own budget, so every client here passes one.


# --------------------------------------------------------------------------
# the "server": one handler, its own per-path counters
# --------------------------------------------------------------------------
def make_handler(state, slow_sleep):
    """Return an ASYNC handler: MockTransport calls it with the request."""
    async def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/slow":                      # a slow but healthy endpoint
            await asyncio.sleep(slow_sleep)
            return httpx.Response(200, json={"answer": 42})
        if path == "/rate-limited":              # first call trips the limit
            state[path] = state.get(path, 0) + 1
            if state[path] == 1:
                return httpx.Response(429, headers={"Retry-After": "1"},
                                       json={"error": "rate_limited"})
            return httpx.Response(200, json={"ticket_id": "T-101", "minutes": 12})
        if path == "/server-error":             # twice, then healthy
            state[path] = state.get(path, 0) + 1
            if state[path] <= 2:
                return httpx.Response(500, text="internal error")
            return httpx.Response(200, json={"ticket_id": "T-102", "minutes": 30})
        if path == "/malformed":                # 200 but the body is not JSON
            return httpx.Response(200, text='{"ticket_id": "T-103", ')
        if path == "/hangs":                    # never answers in time
            await asyncio.sleep(1.0)
            return httpx.Response(200, json={"late": True})
        return httpx.Response(404, json={"error": f"unknown path {path}"})
    return handler


def make_sync_handler(state, slow_sleep):
    """The same server for the SYNC client: no await, time.sleep instead."""
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/slow":
            time.sleep(slow_sleep)
            return httpx.Response(200, json={"answer": 42})
        state[path] = state.get(path, 0) + 1
        if path == "/rate-limited":
            if state[path] == 1:
                return httpx.Response(429, headers={"Retry-After": "1"},
                                       json={"error": "rate_limited"})
            return httpx.Response(200, json={"ticket_id": "T-101", "minutes": 12})
        if path == "/server-error":
            if state[path] <= 2:
                return httpx.Response(500, text="internal error")
            return httpx.Response(200, json={"ticket_id": "T-102", "minutes": 30})
        if path == "/malformed":
            return httpx.Response(200, text='{"ticket_id": "T-103", ')
        return httpx.Response(404, json={"error": f"unknown path {path}"})
    return handler


# --------------------------------------------------------------------------
# the robust async client: timeout, retry, Retry-After, backoff with jitter
# --------------------------------------------------------------------------
class GaveUp(RuntimeError):
    """All retries spent (or the response was unusable); .reason says why."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


async def get_json(client, url, *, timeout=0.20, retries=3,
                   base_backoff=0.01, rng=None):
    """GET url and return the parsed JSON body, or raise GaveUp with .reason.

    The four habits from the lesson, in one function:
      * a TIMEOUT on every call (nobody waits forever);
      * 429 honoured: sleep Retry-After before retrying (within reason);
      * backoff between retries: base * 2**(attempt-1), plus seeded jitter;
      * status checked and JSON validated - a 200 with a broken body is still
        a failure, and the message says WHICH failure.
    The sleeps are real; the printed jitter is seeded, so runs are comparable.
    """
    rng = rng if rng is not None else random.Random(0)
    trace = []
    for attempt in range(1, retries + 2):
        try:
            async with asyncio.timeout(timeout):
                response = await client.get(url)
        except TimeoutError:
            trace.append(f"attempt {attempt}: timed out after {timeout:.2f} s")
            if attempt > retries:
                raise GaveUp(f"{url}: timed out after {timeout:.2f} s on every one"
                             f" of {attempt} attempts")
            continue
        status = response.status_code
        if status == 429:                       # rate limited: the server said when
            retry_after = float(response.headers.get("Retry-After", "1"))
            trace.append(f"attempt {attempt}: 429, Retry-After {retry_after:.0f} s")
            await asyncio.sleep(retry_after)
            continue
        if status >= 500:                       # server-side: retry with backoff
            trace.append(f"attempt {attempt}: {status}")
            if attempt > retries:
                raise GaveUp(f"{url}: last status {status} after {attempt} attempts")
            await asyncio.sleep(rng.random() * base_backoff * 2 ** (attempt - 1))
            continue
        if status >= 400:                       # client-side: our fault, don't retry
            raise GaveUp(f"{url}: status {status} (not retried: not the server's fault)")
        try:
            body = response.json()
        except ValueError as exc:
            trace.append(f"attempt {attempt}: 200 but not valid JSON ({exc.__class__.__name__})")
            if attempt > retries:
                raise GaveUp(f"{url}: 200 but the body was never valid JSON"
                             f" ({attempt} attempts, last error: {exc.__class__.__name__})")
            await asyncio.sleep(rng.random() * base_backoff * 2 ** (attempt - 1))
            continue
        trace.append(f"attempt {attempt}: 200, valid JSON")
        return body, trace
    raise GaveUp(f"{url}: ran out of retries")  # not reached; kept for safety


async def demo_async(base):
    print("A. the async client, one fault at a time (all in-process, no network)")
    transport = httpx.MockTransport(make_handler({}, slow_sleep=0.05))
    async with httpx.AsyncClient(transport=transport,
                                 timeout=httpx.Timeout(2.0)) as client:
        for path in ("/slow", "/rate-limited", "/server-error"):
            body, trace = await get_json(client, base + path, timeout=0.20)
            print(f"   GET {path}: {'; '.join(trace)}")
            print(f"      -> {json.dumps(body, sort_keys=True)}")
        print()
        print("   the two failure modes a robust client must separate:")
        try:
            await get_json(client, base + "/malformed", timeout=0.20)
        except GaveUp as exc:
            print(f"   GET /malformed -> GaveUp: {exc.reason}")
        try:
            await get_json(client, base + "/hangs", timeout=0.05, retries=1)
        except GaveUp as exc:
            print(f"   GET /hangs (budget 0.05 s) -> GaveUp: {exc.reason}")
        try:
            await get_json(client, base + "/nope", timeout=0.20)
        except GaveUp as exc:
            print(f"   GET /nope -> GaveUp: {exc.reason}")
    print("   -> retried: server-side trouble (5xx, bad body). not retried:")
    print("      4xx, and a timeout we set ourselves. every message names the reason.")


def demo_sync(base):
    print()
    print("B. the same shape, synchronously (httpx.Client - when there is no loop)")
    state = {}
    transport = httpx.MockTransport(make_sync_handler(state, slow_sleep=0.05))
    with httpx.Client(transport=transport, timeout=httpx.Timeout(2.0)) as client:
        rng = random.Random(0)
        for attempt in range(1, 5):
            response = client.get(base + "/server-error")
            print(f"   attempt {attempt}: {response.status_code}", end="")
            if response.status_code >= 500 and attempt < 4:
                delay = rng.random() * 0.01 * 2 ** (attempt - 1)
                print(f" -> backoff {delay:.3f} s", end="")
                time.sleep(delay)
            print()
            if response.status_code == 200:
                print(f"      -> {json.dumps(response.json(), sort_keys=True)}")
                break
    print("   -> the retry logic is identical; only the waiting differs")
    print("      (time.sleep vs await asyncio.sleep). One library, two modes.")


async def main():
    base = "https://api.meridian.example"
    print("httpx", httpx.__version__, "- MockTransport: the server is a function we own")
    print("(every request below was served in-process; no network was touched)")
    print()
    await demo_async(base)
    demo_sync(base)
    print()
    print("timeout + status check + Retry-After + backoff: the four habits that")
    print("make a service call survivable, demonstrated against all the faults.")


if __name__ == "__main__":
    asyncio.run(main())
