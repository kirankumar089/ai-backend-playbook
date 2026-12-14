"""Provider client shapes and reliability exercises; all calls end at FakeServer."""
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from typing import Protocol

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import anthropic
import openai
from offline_llm.server import FakeServer, REQUEST_LOG


class ChatProvider(Protocol):
    def complete(self, text: str) -> tuple[str, dict[str, int]]: ...


class AnthropicAdapter:
    def __init__(self, base_url):
        self.client = anthropic.Anthropic(api_key="offline-placeholder", base_url=base_url, max_retries=0)

    def complete(self, text):
        response = self.client.messages.create(
            model="fake-ticket-assistant", max_tokens=80,
            system="You are a ticket helper.", messages=[{"role": "user", "content": text}],
        )
        return response.content[0].text, {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        }

    def stream_text(self, text):
        with self.client.messages.stream(
            model="fake-ticket-assistant", max_tokens=80,
            system="You are a ticket helper.", messages=[{"role": "user", "content": text}],
        ) as stream:
            return "".join(stream.text_stream)


class OpenAIAdapter:
    def __init__(self, base_url):
        self.client = openai.OpenAI(api_key="offline-placeholder", base_url=base_url + "/v1", max_retries=0)

    def complete(self, text):
        response = self.client.chat.completions.create(
            model="fake-ticket-assistant",
            messages=[{"role": "system", "content": "You are a ticket helper."}, {"role": "user", "content": text}],
        )
        usage = {
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens,
        }
        return response.choices[0].message.content, usage

    def stream_text(self, text):
        chunks = self.client.chat.completions.create(
            model="fake-ticket-assistant",
            messages=[{"role": "system", "content": "You are a ticket helper."}, {"role": "user", "content": text}],
            stream=True,
        )
        return "".join(chunk.choices[0].delta.content or "" for chunk in chunks)


def canonical_key(request):
    """Hash a canonical encoding so object key order does not split cache entries."""
    canonical = json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def redact_request(record):
    """Never print authentication header contents from the wire log."""
    headers = dict(record["headers"])
    for name in ("authorization", "x-api-key"):
        if name in headers:
            headers[name] = "<redacted>"
    return {"path": record["path"], "headers": headers, "body_keys": sorted(record["body"])}


def token_total(provider, usage):
    if provider == "anthropic":
        return usage["input_tokens"] + usage["output_tokens"]
    return usage["prompt_tokens"] + usage["completion_tokens"]


def has_key_like_string(text):
    patterns = (re.compile(r"sk-[A-Za-z0-9]{20,}"), re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"))
    return any(pattern.search(text) for pattern in patterns)


def check_key_like_strings(folder, pattern="apis_*.py"):
    """Small pre-commit-style scan of the files that match `pattern`. It reports filenames only, never matching text.
    The default pattern is this lesson's own scripts, so the printed count does not change when other scripts are added to the same folder."""
    checked, findings = 0, []
    for path in sorted(Path(folder).glob(pattern)):
        checked += 1
        text = path.read_text(encoding="utf-8")
        if has_key_like_string(text):
            findings.append(path.name)
    return checked, findings


def install_failure_once(server, route, status, failures=1):
    """Wrap only this FakeServer instance's handler to inject local failures."""
    cls = server.httpd.RequestHandlerClass
    original = getattr(cls, route)
    calls = {"count": 0}

    def injected(self, body):
        calls["count"] += 1
        if calls["count"] <= failures:
            if route == "_anthropic":
                payload = {"type": "error", "error": {"type": "rate_limit_error", "message": "local retry test"}}
            else:
                payload = {"error": {"type": "server_error", "message": "local retry test"}}
            return self._send_json(payload, status)
        return original(self, body)

    setattr(cls, route, injected)
    return calls


def install_slow_once(server, route, delay):
    cls = server.httpd.RequestHandlerClass
    original = getattr(cls, route)
    calls = {"count": 0}

    def slow(self, body):
        calls["count"] += 1
        if calls["count"] == 1:
            time.sleep(delay)
        return original(self, body)

    setattr(cls, route, slow)
    return calls


def main():
    user_text = "Please help with this urgent ticket."
    with FakeServer() as server:
        adapters = {"anthropic": AnthropicAdapter(server.url), "openai": OpenAIAdapter(server.url)}
        usage_by_adapter = {}
        for name, adapter in adapters.items():
            text, usage = adapter.complete(user_text)
            usage_by_adapter[name] = usage
            print(name, "plain:", text)
            print(name, "usage fields:", ",".join(sorted(usage)))
            print(name, "stream:", adapter.stream_text(user_text))

        anth = next(item for item in REQUEST_LOG if item["path"] == "/v1/messages")
        oa = next(item for item in REQUEST_LOG if item["path"] == "/v1/chat/completions")
        print("redacted wire:", json.dumps(redact_request(anth), sort_keys=True))
        print("redacted wire:", json.dumps(redact_request(oa), sort_keys=True))

        anth_tokens = token_total("anthropic", usage_by_adapter["anthropic"])
        oa_tokens = token_total("openai", usage_by_adapter["openai"])
        tenant_usage = {"tenant-blue": anth_tokens + oa_tokens}
        tenant_budget = 100
        print("tenant token units:", tenant_usage["tenant-blue"], "of", tenant_budget)

        request = {"model": "fake-ticket-assistant", "system": "You are a ticket helper.", "messages": [{"role": "user", "content": user_text}]}
        changed_order = {"messages": request["messages"], "system": request["system"], "model": request["model"]}
        cache = {canonical_key(request): "cached-answer"}
        print("canonical cache hit after key reordering:", canonical_key(changed_order) in cache)
        changed = {**request, "system": "Different system"}
        print("canonical cache miss after prompt change:", canonical_key(changed) not in cache)

        scan_count, findings = check_key_like_strings(Path(__file__).parent)
        check_script = Path(__file__).parent / "apis_secret_scan_selftest.py"
        try:
            check_script.write_text('SAMPLE = "sk-' + "A" * 24 + '"\\n', encoding="utf-8")
            positive_detected = has_key_like_string(check_script.read_text(encoding="utf-8"))
        finally:
            check_script.unlink(missing_ok=True)
        print("key scan:", scan_count, "Python files checked; findings:", len(findings), "synthetic canary detected:", positive_detected)

        retry_calls = install_failure_once(server, "_anthropic", 429, failures=2)
        retry_client = anthropic.Anthropic(api_key="offline-placeholder", base_url=server.url, max_retries=2)
        retry_reply = retry_client.messages.create(
            model="fake-ticket-assistant", max_tokens=40,
            messages=[{"role": "user", "content": "Please help with this urgent ticket."}],
        )
        print("Anthropic injected 429 then retry:", retry_reply.stop_reason, "local attempts:", retry_calls["count"])

        openai_retry_calls = install_failure_once(server, "_openai", 500)
        retry_openai = openai.OpenAI(api_key="offline-placeholder", base_url=server.url + "/v1", max_retries=2)
        retry_openai.chat.completions.create(
            model="fake-ticket-assistant", messages=[{"role": "user", "content": "Please help with this urgent ticket."}],
        )
        print("OpenAI injected 500 then retry: local attempts:", openai_retry_calls["count"])

        slow_calls = install_slow_once(server, "_openai", 0.2)
        timeout_client = openai.OpenAI(api_key="offline-placeholder", base_url=server.url + "/v1", max_retries=0, timeout=0.05)
        try:
            timeout_client.chat.completions.create(
                model="fake-ticket-assistant", messages=[{"role": "user", "content": "Please help with this urgent ticket."}],
            )
        except openai.APITimeoutError:
            print("OpenAI slow local response: APITimeoutError; first attempt timed out:", slow_calls["count"] >= 1)
        else:
            print("OpenAI slow local response: no timeout")

        try:
            adapters["openai"].client.chat.completions.create(
                model="fake-ticket-assistant", messages=[{"role": "user", "content": "help " * 3000}],
            )
        except openai.BadRequestError as exc:
            print("OpenAI oversized prompt:", type(exc).__name__, "status:", exc.status_code, "code:", exc.code)

if __name__ == "__main__":
    main()
