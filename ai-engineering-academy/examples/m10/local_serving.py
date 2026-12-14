"""Small gateway and queue simulation; no real serving stack or provider."""
from pathlib import Path
import sys
import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.server import FakeServer


def route(server_url, messages, force_fallback=False):
    usage_log = []
    primary = "broken" if force_fallback else "anthropic"
    candidates = [primary, "ollama" if primary == "broken" else "broken"]
    for backend in candidates:
        if backend == "anthropic":
            url, body = server_url + "/v1/messages", {"model": "fake-ticket-assistant", "max_tokens": 80, "messages": messages}
        elif backend == "broken":
            # Deliberate missing route makes failure and fallback deterministic.
            url, body = server_url + "/missing-route", {}
        else:
            url, body = server_url + "/api/chat", {"model": "fake-ticket-assistant", "messages": messages, "stream": False}
        response = httpx.post(url, json=body, timeout=3.0)
        if response.is_success:
            payload = response.json()
            if backend == "anthropic":
                text = "".join(b["text"] for b in payload["content"] if b["type"] == "text")
                usage = payload["usage"]
            else:
                text = payload["message"]["content"]
                usage = {"input_tokens": payload.get("prompt_eval_count", 0), "output_tokens": payload.get("eval_count", 0)}
            usage_log.append({"backend": backend, "input_tokens": usage["input_tokens"], "output_tokens": usage["output_tokens"]})
            return text, backend, usage_log
        usage_log.append({"backend": backend, "status": response.status_code})
    raise RuntimeError("all configured backends failed")


def batch_simulation(arrivals, batch_size, step_time):
    """Fixed-step toy queue: a batch is served per step; not vLLM throughput data."""
    pending = 0
    steps = 0
    for count in arrivals:
        pending += count
        while pending:
            served = min(pending, batch_size)
            pending -= served
            steps += 1
            print(f"step={steps} served={served} waiting={pending}")
    return steps, steps * step_time


def main():
    with FakeServer() as server:
        messages = [{"role": "user", "content": "This ticket looks urgent"}]
        text, backend, log = route(server.url, messages)
        print(f"route={backend}; text={text}")
        print(f"usage_log={log}")
        fallback_text, fallback_backend, fallback_log = route(server.url, messages, force_fallback=True)
        print(f"fallback_backend={fallback_backend}; text={fallback_text}")
        print(f"fallback_log={fallback_log}")
        steps, elapsed = batch_simulation([2, 1, 3], batch_size=2, step_time=1)
        print(f"simulation_steps={steps}; simulated_time={elapsed}")
        print("simulation_only=true; no vLLM performance claim")


if __name__ == "__main__":
    main()
