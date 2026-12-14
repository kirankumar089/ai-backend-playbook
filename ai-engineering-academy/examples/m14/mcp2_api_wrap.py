"""mcp2_api_wrap: an HTTP API behind a tool - a timeout, bounded retry with jitter, and
a redacted log line that never contains the API key. Offline: httpx.MockTransport; the
handler raises the same exception a real timeout would."""
import random
import httpx

KEY = "sk-live-EXAMPLE-1234"
calls = {"n": 0}
rng = random.Random(7)  # seeded jitter: the run is deterministic
def flaky_handler(request):  # pretend API: 500 once, then 200; /slow always "times out"
    calls["n"] += 1
    if request.url.path == "/slow":
        raise httpx.ReadTimeout("read timed out")
    if calls["n"] == 1:
        return httpx.Response(500, text="upstream exploded")
    return httpx.Response(200, json={"plan": "pro", "seats": 25})

def redact(text):
    return text.replace(KEY, "sk-live-****")
client = httpx.Client(transport=httpx.MockTransport(flaky_handler), base_url="https://api.example.test",
                     timeout=1.0, headers={"Authorization": "Bearer " + KEY})

def call_api(path, retries=3):
    for attempt in range(1, retries + 1):
        print("GET %s  Authorization: %s" % (path, redact("Bearer " + KEY)))
        try:
            r = client.get(path)
            if r.status_code >= 500 and attempt < retries:  # 5xx: worth another try
                raise httpx.HTTPStatusError("server %d" % r.status_code, request=r.request, response=r)
            return r.json()
        except (httpx.HTTPError, httpx.TimeoutException) as e:
            wait = 0.1 * (2 ** (attempt - 1)) + rng.random() * 0.05
            print("  attempt %d failed (%s); would back off %.2f s" % (attempt, str(e), wait))
    raise RuntimeError("giving up on %s after %d attempts" % (path, retries))

print("flaky endpoint :", call_api("/v1/account"))
try:
    call_api("/slow", retries=2)
except RuntimeError as e:
    print("slow endpoint  : gave up -> %s" % e)
