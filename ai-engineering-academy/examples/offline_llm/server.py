"""
server: a tiny local HTTP server that answers in the SHAPE of three real chat APIs, backed by the scripted FakeChat from fakechat.py.

Why: the real client libraries (the `anthropic` and `openai` packages) can be pointed at any address. Point them at this server and the
code you write is the REAL client code (same imports, same method calls, same response objects); only the thing answering is a stand-in.
Later, real use changes the base address and the key, nothing else.

Three routes, three shapes:
  POST /v1/messages          Anthropic Messages shape   (content blocks, tool_use, stop_reason, usage.input_tokens/output_tokens), streaming as server-sent events
  POST /v1/chat/completions  OpenAI Chat Completions    (choices[0].message.content, usage.prompt_tokens/completion_tokens), streaming as server-sent events
  POST /api/chat             Ollama chat                (message.content, done), streaming as one JSON object per line

IMPORTANT, what this does and does not show. The shapes were taken from each provider's documentation (see the lesson's sources) and from the
output of the real client libraries, which parse these replies without complaint. That shows the shapes are ACCEPTED by the libraries. It
does NOT show that a real provider returns exactly these bytes, headers or error bodies: no real provider was called.

Standard library only (http.server). Binds to 127.0.0.1 on an operating-system-chosen free port, so it is not reachable from other machines.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from offline_llm.fakechat import count_tokens
from offline_llm.scenarios import ticket_assistant

REQUEST_LOG = []        # every request body the server received, newest last (lessons print it to show what really goes over the wire)


def _flatten_openai_to_anthropic(body):
    """OpenAI puts the system prompt inside messages; the stand-in wants it separate. Also turn tool messages into tool_result blocks."""
    system, msgs = "", []
    for m in body.get("messages", []):
        if m["role"] in ("system", "developer"):
            system += m["content"] + "\n"
        else:
            msgs.append({"role": m["role"], "content": m["content"]})
    return system.strip(), msgs


class QuietServer(ThreadingHTTPServer):
    """A ThreadingHTTPServer that stays silent when a client goes away mid-request.

    Several lessons make a client give up on purpose (a timeout, a closed stream). The server's handler thread then fails with
    ConnectionResetError or BrokenPipeError, and Python's default would print a traceback to stderr at a random moment. A
    disconnecting client is expected here, so it is ignored; any other error is still reported as usual.
    """

    daemon_threads = True

    def handle_error(self, request, client_address):
        import sys

        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            return
        super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    model = None         # set by serve()
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):   # keep lesson output clean
        pass

    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def _send_json(self, obj, status=200):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_sse(self, events):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        for name, payload in events:
            chunk = (f"event: {name}\n" if name else "") + "data: " + (payload if isinstance(payload, str) else json.dumps(payload)) + "\n\n"
            raw = chunk.encode("utf-8")
            self.wfile.write(f"{len(raw):x}\r\n".encode() + raw + b"\r\n")
        self.wfile.write(b"0\r\n\r\n")

    def do_POST(self):
        body = self._body()
        REQUEST_LOG.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items() if k.lower() in ("x-api-key", "authorization", "anthropic-version", "content-type")}, "body": body})
        if self.path == "/v1/messages":
            return self._anthropic(body)
        if self.path == "/v1/chat/completions":
            return self._openai(body)
        if self.path == "/api/chat":
            return self._ollama(body)
        self._send_json({"error": {"type": "not_found_error", "message": f"no route {self.path}"}}, 404)

    # ---- Anthropic shape ----------------------------------------------------------------------------------------------
    def _anthropic(self, body):
        system = body.get("system", "")
        if isinstance(system, list):
            system = " ".join(b.get("text", "") for b in system)
        resp = self.model.messages_create(messages=body["messages"], system=system, tools=body.get("tools"), max_tokens=body.get("max_tokens", 1024))
        if resp.get("type") == "error":
            return self._send_json(resp, 400)
        resp["model"] = body.get("model", resp["model"])
        if not body.get("stream"):
            return self._send_json(resp)
        events = [("message_start", {"type": "message_start", "message": {**resp, "content": [], "stop_reason": None, "usage": {"input_tokens": resp["usage"]["input_tokens"], "output_tokens": 0}}})]
        for i, block in enumerate(resp["content"]):
            if block["type"] == "text":
                events.append(("content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}}))
                words = block["text"].split(" ")
                for j, w in enumerate(words):
                    events.append(("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": w + (" " if j < len(words) - 1 else "")}}))
            else:
                events.append(("content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "tool_use", "id": block["id"], "name": block["name"], "input": {}}}))
                events.append(("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(block["input"])}}))
            events.append(("content_block_stop", {"type": "content_block_stop", "index": i}))
        events.append(("message_delta", {"type": "message_delta", "delta": {"stop_reason": resp["stop_reason"], "stop_sequence": None}, "usage": {"output_tokens": resp["usage"]["output_tokens"]}}))
        events.append(("message_stop", {"type": "message_stop"}))
        self._send_sse(events)

    # ---- OpenAI shape -------------------------------------------------------------------------------------------------
    def _openai(self, body):
        system, msgs = _flatten_openai_to_anthropic(body)
        resp = self.model.messages_create(messages=msgs, system=system, tools=None, max_tokens=body.get("max_tokens", 1024))
        if resp.get("type") == "error":
            return self._send_json({"error": {"message": resp["error"]["message"], "type": "invalid_request_error", "param": None, "code": "context_length_exceeded"}}, 400)
        text = "".join(b["text"] for b in resp["content"] if b["type"] == "text")
        u = resp["usage"]
        usage = {"prompt_tokens": u["input_tokens"], "completion_tokens": u["output_tokens"], "total_tokens": u["input_tokens"] + u["output_tokens"]}
        base = {"id": "chatcmpl-fake-1", "object": "chat.completion", "created": 0, "model": body.get("model", "fake-ticket-assistant")}
        if not body.get("stream"):
            return self._send_json({**base, "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}], "usage": usage})
        chunk = {**base, "object": "chat.completion.chunk"}
        events = [(None, {**chunk, "choices": [{"index": 0, "delta": {"role": "assistant", "content": ""}, "finish_reason": None}]})]
        words = text.split(" ")
        for j, w in enumerate(words):
            events.append((None, {**chunk, "choices": [{"index": 0, "delta": {"content": w + (" " if j < len(words) - 1 else "")}, "finish_reason": None}]}))
        events.append((None, {**chunk, "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]}))
        events.append((None, "[DONE]"))
        self._send_sse(events)

    # ---- Ollama shape -------------------------------------------------------------------------------------------------
    def _ollama(self, body):
        system, msgs = _flatten_openai_to_anthropic(body)
        resp = self.model.messages_create(messages=msgs, system=system, tools=None)
        if resp.get("type") == "error":
            return self._send_json({"error": resp["error"]["message"]}, 400)
        text = "".join(b["text"] for b in resp["content"] if b["type"] == "text")
        u = resp["usage"]
        extra = {"prompt_eval_count": u["input_tokens"], "eval_count": u["output_tokens"]}
        if body.get("stream", True):
            lines = []
            words = text.split(" ")
            for j, w in enumerate(words):
                lines.append(json.dumps({"model": body.get("model", "fake"), "message": {"role": "assistant", "content": w + (" " if j < len(words) - 1 else "")}, "done": False}))
            lines.append(json.dumps({"model": body.get("model", "fake"), "message": {"role": "assistant", "content": ""}, "done": True, **extra}))
            data = ("\n".join(lines) + "\n").encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self._send_json({"model": body.get("model", "fake"), "message": {"role": "assistant", "content": text}, "done": True, **extra})

    def do_GET(self):
        if self.path == "/api/tags":
            return self._send_json({"models": [{"name": "fake-ticket-assistant"}]})
        self._send_json({"error": "not found"}, 404)


class FakeServer:
    """Context manager: `with FakeServer() as srv:` gives srv.url (like http://127.0.0.1:54321) and stops cleanly afterwards."""

    def __init__(self, model=None):
        self.model = model or ticket_assistant()
        self.httpd = None

    def __enter__(self):
        handler = type("BoundHandler", (Handler,), {"model": self.model})
        self.httpd = QuietServer(("127.0.0.1", 0), handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        REQUEST_LOG.clear()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()
