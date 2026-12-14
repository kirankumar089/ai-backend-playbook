# Local chatbot project

Offline demo of a chatbot with a hosted-shaped backend (the real Anthropic SDK pointed at FakeServer) and an Ollama-shaped backend (httpx to FakeServer). No real provider, model download, API key, network dependency or GPU is used. `offline-placeholder` is a dummy string accepted only by the local test server.

## Setup and run

The examples assume the academy's Python 3.13 environment, with `anthropic`, `httpx`, `tokenizers`, and the academy's `examples/offline_llm` package available. From this directory:

```text
python -m pytest tests
```

To talk to it yourself, open two terminals with the virtual environment active. In the first, from the academy folder, start the stand-in server (it prints its address, for example `http://127.0.0.1:50672`):

```text
python examples/offline_llm/serve.py
```

In the second, from this directory, choose a backend and give it that address (on Windows PowerShell use `$env:CHAT_BACKEND = "local-shaped"` and `$env:CHAT_BASE_URL = "http://127.0.0.1:50672"`; Windows was not tested):

```text
CHAT_BACKEND=local-shaped CHAT_BASE_URL=http://127.0.0.1:50672 python src/chatbot.py
```

`CHAT_BACKEND` is `local-shaped` (Ollama-shaped route) or `hosted-shaped` (Messages route). The replies are the stand-in's hand-written ones, so try `This ticket looks urgent`. The tests do not need this: pytest starts its own server.

## Architecture

```text
Terminal -> Chatbot state + GPT-2 tokenizer budget -> Backend protocol
                                               |-> hosted-shaped: Anthropic SDK -> local FakeServer /v1/messages
                                               `-> local-shaped: httpx -> local FakeServer /api/chat
FakeServer -> scripted FakeChat -> text response
```

The GPT-2 tokenizer file is included with the academy, loaded from disk, and used only as an offline budgeting example. It is not the tokenizer of a real provider. FakeChat is hand-written; passing tests proves the software contract against this stand-in, not language-model behaviour.

## Engineering decisions

Conversation state is a list of role/content messages. Budgeting drops oldest complete turns first and refuses to remove the latest user request. Both backends implement one protocol. The CLI streams text pieces to the terminal and commits the full answer to history only after completion. The retry policy retries only transport-like failures before any visible piece; after partial text is displayed it raises without retrying, to avoid silently duplicating output. Structured logs contain byte lengths, usage reported by the stand-in, attempts and elapsed time; they omit credentials and message bodies.

## Not run here

Real-provider authentication, real model selection, real token counts, provider errors, real response quality, real cost, service latency, and actual local-model inference are not demonstrated. With a real key, use a current provider model identifier and configure the SDK's key and base URL as appropriate; those instructions are not exercised here. With a real Ollama installation, configure its local address and a model that you have deliberately installed; installation and model commands were not tested here. This guide does not ask you to download a model or run a GPU workload.
