# Verified facts for Phase 2 (read or measured 12-13 December 2026). Attribute them; do not extend them. Phase-1 facts (phase1-facts.md) still apply.

## THE GROUND RULE FOR PHASE 2: an OFFLINE STUDY GUIDE
The learner chose (13 Dec 2026) a study guide that runs with NO API key, NO network, NO GPU and NO spend. Therefore:
  * every runnable example uses the stand-ins in examples/offline_llm/ (read its docstrings and selftest.py first) or the real client libraries pointed at the local fake
    server (offline_llm/server.py). Never call a real provider, never ask the learner for a key, never download a model.
  * a real provider call may appear ONLY as a clearly labelled block "Not run here: this is what it looks like with a real key" that is NOT executed, NOT captured, and whose
    request SHAPE comes only from the facts below. Never invent a model name, price, limit, free tier, error text or latency. If you need a model name in an example, use the
    stand-in's names (fake-ticket-assistant) or the placeholder "<model-id>".
  * say, in every lesson that uses a stand-in, what the stand-in does NOT show. The toy bigram model does not understand anything; the scripted chat model is hand-written.
  * hallucination, reasoning quality, instruction following, refusal behaviour and prompt sensitivity of REAL models cannot be demonstrated here. Explain the mechanism that
    produces them (what the probabilities are; why fluent text is not true text), cite the primary papers below, and say "not demonstrated here".

## What exists in examples/offline_llm/ (all run, verified, captured: tools/captures/m09_foundation.py, selftest passes 14 lines)
- toylm.py: ToyLM bigram model trained on datasets/tickets_synthetic.csv (118-token vocabulary, 23 tokens can start a ticket). next_probs(prev) -> dict summing to 1;
  apply_temperature(probs, t) (t<=0 means greedy), top_k(probs,k), top_p(probs,p), generate(rng, prompt, temperature, top_k, top_p, max_tokens, trace) ; entropy_bits(probs).
  Measured: after "the" the likeliest next tokens are export 0.124, pro 0.119, logo 0.102, login 0.102, report 0.101 (entropy 3.44 bits). Greedy (temperature 0) text loops
  ("... sort the export feature request : sort the export feature request ...") which is the repetition the nucleus-sampling paper describes for real models.
- tokenizer_bpe.py: byte-pair encoding from scratch (learn_bpe, encode_word, word_frequencies). A tie between equally frequent pairs goes to the pair counted FIRST, exactly the
  rule of the paper's Algorithm 1. Output is identical for PYTHONHASHSEED 1,2,3. On the 1,000 tickets: 116 distinct words, 11,178 word tokens; first merges
  ('e','</w>'), ('t','h'), ('o','r'); 'customers' -> ['c','u','s','t','o','m','er','s</w>']; an unseen word is still encoded (as smaller known pieces).
- fakechat.py: FakeChat scripted chat model (NOT a language model). messages_create(messages=, system=, tools=, max_tokens=) returns an Anthropic-Messages-shaped dict: content
  blocks (text, tool_use), stop_reason ("end_turn"/"tool_use"), usage{input_tokens,output_tokens}; a prompt longer than max_context_tokens returns {"type":"error",...}.
  count_tokens() is a crude word-and-punctuation counter (NOT a real tokenizer). to_openai_style / to_ollama_style reshape a reply.
- scenarios.py: ticket_assistant() with lookup_ticket tool (LOOKUP_TICKET_TOOL schema), TICKETS dict (T-00001..T-00003), lookup_ticket(). Replies depend on the system prompt
  ("terse" -> "Urgent."; "friendly" -> a longer warm reply; neither -> "This ticket looks urgent."), a ticket id triggers a tool_use, a message containing "json" returns JSON text
  (a missing closing brace when the message contains "broken"). It is hand-written.
- server.py: FakeServer() context manager: a local HTTP server (127.0.0.1, free port) answering in three shapes: POST /v1/messages (Anthropic), POST /v1/chat/completions
  (OpenAI), POST /api/chat (Ollama), GET /api/tags; streaming for all three; REQUEST_LOG records every request body and the auth-related headers it received.
  VERIFIED with the REAL client libraries pointed at it (anthropic 2.20.0, openai 3.68.0 in a venv that is NOT the shared one: see below): plain reply, tool call round trip,
  streaming (4 text pieces), and a 400 error all parse correctly and raise the libraries' own typed errors (anthropic.BadRequestError, openai.BadRequestError with code
  'context_length_exceeded'). This shows the SHAPES are accepted by the libraries; it does NOT show a real provider returns these exact bytes.
- Package versions installed in /tmp/scratch/venv313 for phase 2: pydantic 2.14.4, tokenizers 0.23.3, safetensors 0.8.0, anthropic 2.20.0, openai 3.68.0, httpx2 2.18.1 (the
  anthropic 1.x+/2.x SDK is built on httpx2, a different package from httpx; our phase-1 code uses httpx). pip check: no conflicts. The Windows wheel situation (PyPI, 13 Dec):
  anthropic, openai, httpx2, pydantic are pure Python; tokenizers has cp313 Windows wheels; safetensors has a Windows wheel; jiter and pydantic_core have Windows wheels.
- datasets/tickets_synthetic.csv (1,000 invented tickets, 581 distinct texts) is the text corpus for the toy model. examples/m09/data/gpt2_tokenizer.json is the REAL GPT-2
  tokenizer file (3,557,680 bytes, vocab 50,257), saved with tokenizers 0.23.3 from the Hugging Face Hub repo openai-community/gpt2 whose Hub licence tag is mit (read 13 Dec).
  Load it OFFLINE with `Tokenizer.from_file("m09/data/gpt2_tokenizer.json")`. Measured: "The whole site is down, and customers cannot pay!" ->
  ['The','Ġwhole','Ġsite','Ġis','Ġdown',',','Ġand','Ġcustomers','Ġcannot','Ġpay','!'] ids [464,2187,2524,318,866,11,290,4297,2314,1414,0] (the 'Ġ' marks a leading space).
- examples/m09/bpe_paper_listing.py: Algorithm 1 of the BPE paper transcribed and run: merges e+s, es+t, est+</w>, l+o, lo+w, n+e, ne+w, new+est</w>, low+</w>, w+i. NOTE a
  discrepancy found by running it: the paper's Figure 1 caption says its dictionary is {'low','lowest','newer','wider'} and prints merges r·→r·, lo→lo... (r + </w>, l o,
  lo w, e r</w>), but the code listing in the same paper uses {low:5, lower:2, newest:6, widest:3}, and our run of the printed code gives the merges above. No frequency
  assignment of the caption's four words (frequencies 1..7) reproduces the figure under the listing's rule. State this plainly if you use the figure; do not claim the figure
  reproduces.

## Primary sources READ in full or in part (arXiv abstracts via arxiv.org's own API, 13 Dec 2026; full texts where noted). Dates are v1 submission dates.
- Sennrich, Haddow, Birch. "Neural Machine Translation of Rare Words with Subword Units", arXiv 1508.07909, v1 31 Aug 2015. Abstract: NMT models "typically operate with a fixed
  vocabulary, but translation is an open-vocabulary problem"; they make "the NMT model capable of open-vocabulary translation by encoding rare and unknown words as sequences of
  subword units"; they evaluate "a segmentation based on the byte pair encoding compression algorithm". Full text read: BPE (Gage, 1994) "iteratively replaces the most frequent
  pair of bytes in a sequence with a single, unused byte"; "The final symbol vocabulary size is equal to the size of the initial vocabulary, plus the number of merge operations -
  the latter is the only hyperparameter of the algorithm"; at test time words are split to characters and the learned merges are applied; "the OOV 'lower' would be segmented into 'low er·'".
- Holtzman, Buys, Du, Forbes, Choi. "The Curious Case of Neural Text Degeneration", arXiv 1904.09751, v1 22 Apr 2019. Abstract: "using likelihood as a decoding objective leads to
  text that is bland and strangely repetitive"; they propose Nucleus Sampling: "By sampling text from the dynamic nucleus of the probability distribution, which allows for diversity
  while effectively truncating the less reliable tail of the distribution".
- Fan, Lewis, Dauphin. "Hierarchical Neural Story Generation", arXiv 1805.04833, v1 13 May 2018. Full text read: "We generate stories from our models using a top-k random sampling
  scheme... We randomly sample from the k = 10 most likely candidates". (The abstract does not mention top-k; the full text does, in section 5.4.)
- Wei et al. "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models", arXiv 2201.11903, v1 28 Jan 2022: reasoning abilities "emerge naturally in sufficiently large language
  models via a simple method called chain of thought prompting, where a few chain of thought demonstrations are provided as exemplars"; "prompting a 540B-parameter language model with just
  eight chain of thought exemplars achieves state of the art accuracy on the GSM8K benchmark of math word problems, surpassing even finetuned GPT-3 with a verifier".
- Kojima et al. "Large Language Models are Zero-Shot Reasoners", arXiv 2205.11916, v1 24 May 2022: "LLMs are decent zero-shot reasoners by simply adding 'Let's think step by step'
  before each answer".
- Brown et al. "Language Models are Few-Shot Learners" (GPT-3), arXiv 2005.14165, v1 28 May 2020, 31 authors: 175 billion parameters; (abstract) humans "can generally perform a new language
  task from only a few examples or from simple instructions", which motivates few-shot prompting.
- Ji et al. "Survey of Hallucination in Natural Language Generation", arXiv 2202.03629, v1 8 Feb 2022: "deep learning based generation is prone to hallucinate unintended text, which
  degrades the system performance and fails to meet user expectations in many real-world scenarios". (The abstract is all this brief records; do not attribute a taxonomy to it unless you read the paper.)
- Dettmers et al. "LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale", arXiv 2208.07339, v1 15 Aug 2022: Int8 matrix multiplication for feed-forward and attention
  projection layers "cut the memory needed for inference by half while retaining full precision performance"; "a 175B parameter 16/32-bit checkpoint can be loaded, converted to Int8, and
  used immediately without performance degradation"; "emergent outliers" handled by a mixed-precision decomposition.
- Frantar et al. "GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers", arXiv 2210.17323, v1 31 Oct 2022 (abstract read: the cost problem; "even inference for
  large, highly-accurate GPT models may require multiple performant GPUs").
- Radford et al. "Robust Speech Recognition via Large-Scale Weak Supervision" (Whisper), arXiv 2212.04356, v1 6 Dec 2022: trained on "680,000 hours of multilingual and multitask supervision";
  zero-shot transfer "without the need for any fine-tuning".
- Mitchell et al. "Model Cards for Model Reporting", arXiv 1810.03993, v1 5 Oct 2018: "released models be accompanied by documentation detailing their performance characteristics";
  "Model cards are short documents accompanying trained machine learning models".
- Hinton, Vinyals, Dean. "Distilling the Knowledge in a Neural Network", arXiv 1503.02531, v1 9 Mar 2015. The abstract (read in full) is about compressing "the knowledge in an ensemble into a single model" and about specialist models. It does NOT mention softmax or temperature, so do NOT attribute the idea of a softmax temperature to this paper. The origin of the temperature parameter used in sampling is not established by anything we read: say "temperature is a rescaling of the probabilities" and cite nothing for its history.
- Vaswani et al. (arXiv 1706.03762, 12 Jun 2017), InstructGPT (arXiv 2203.02155, 4 Mar 2022: 1.3B InstructGPT preferred over 175B GPT-3), ChatGPT announcement (30 Nov 2022): as in phase1-facts.md.

## Request / response SHAPES of real APIs (documentation read 12-13 Dec 2026; the field names below are the ONLY ones you may state)
- Anthropic Messages (platform.claude.com docs + the Claude API docs bundled with Claude Code + the real SDK): POST /v1/messages; required body fields model, max_tokens, messages
  ([{role, content}]); system prompt is a TOP-LEVEL field "system"; response has content (a LIST of blocks: text, tool_use{id,name,input}), stop_reason, usage{input_tokens, output_tokens}.
  stop_reason values in the bundled docs: end_turn, max_tokens, stop_sequence, tool_use, pause_turn, refusal. A tool result goes back as a USER message whose content is a list
  holding {"type":"tool_result","tool_use_id":<the tool_use id>,"content":...}; a failed tool is reported with "is_error": true. A tool is declared {name, description, input_schema}.
  Measured with the real SDK 2.20.0 against our local server: the SDK sends headers content-type: application/json, user-agent "Anthropic/Python 2.20.0", anthropic-version 2026-10-21
  (that is what this SDK version sends) and an "authorization: Bearer <key>" header (observed, not documented here: the bundled curl guide shows x-api-key; both are accepted by the
  SDK path we observed; state only what was observed). Python: `import anthropic; client = anthropic.Anthropic(api_key=..., base_url=...)`; `client.messages.create(model=, max_tokens=,
  system=, messages=, tools=)`; `client.messages.stream(...)` as a context manager with `.text_stream` and `.get_final_message()`; typed errors e.g. anthropic.BadRequestError.
  The SDK reads ANTHROPIC_API_KEY from the environment if api_key is not given; a "base_url" argument or ANTHROPIC_BASE_URL environment variable redirects it.
  The Anthropic docs the bundled skill lists current model ids (for example claude-opus-5-5) with prices; those change: do NOT quote model ids or prices in lessons except as
  a "<model-id>" placeholder.
- OpenAI Chat Completions (developers.openai.com/api/reference/resources/chat, read 13 Dec): request fields model, messages; message fields role, content; a system message is
  {"role":"system","content":...} and a developer message {"role":"developer","content":...}; the generated text is at choices[0].message.content; usage fields prompt_tokens,
  completion_tokens, total_tokens. Path /v1/chat/completions; authentication header "Authorization: Bearer <key>" (developers.openai.com/api/reference/overview). Base URL: not
  stated on the page we read. Real SDK 3.68.0 against our server: `openai.OpenAI(api_key=, base_url=<server>/v1)`; `client.chat.completions.create(model=, messages=)`; streaming with
  stream=True yields chunks with choices[0].delta.content; openai.BadRequestError exposes .status_code and .code.
- Ollama (github.com/ollama/ollama docs/api.md, read 13 Dec): default server http://localhost:11434; POST /api/chat with {"model","messages":[{"role","content"}],"stream"}; the response
  is {"message":{"role":"assistant","content":...},"done":true} and may include total_duration, load_duration, prompt_eval_count, prompt_eval_duration, eval_count, eval_duration;
  streaming is the default ("stream": false disables it), chunks are JSON objects (the delimiter is NOT stated in the docs; our stand-in uses one JSON object per line and the lesson must
  say that is our choice); GET /api/tags lists local models. Ollama on Windows (docs.ollama.com/windows): Windows 10 22H2 or newer, NVIDIA 551.61 or newer drivers, models and
  configuration under %HOMEPATH%\.ollama, server at http://localhost:11434.
- Gemini (NOT readable from the docs site: every fetch of ai.google.dev redirected to aistudio.google.com and then failed). What we know comes from the INSTALLED google-genai 3.9.0
  library (read its types and source, 13 Dec): request content is a list of Content{role, parts}; a Part has text (also function_call, function_response, inline_data);
  GenerateContentConfig has system_instruction, temperature, top_p, top_k, max_output_tokens, response_mime_type; the REST path pattern in the library is "{model}:generateContent";
  the library sets an x-goog-api-key header; the response has candidates and usage_metadata with prompt_token_count, candidates_token_count, total_token_count (and
  thoughts_token_count, cached_content_token_count, tool_use_prompt_token_count). State that these come from the library, not from reading the docs. Do not show a base URL.
- LiteLLM (docs.litellm.ai, read 13 Dec): "an open-source library that gives you a single, unified interface to call 100+ LLMs ... using the OpenAI format"; usage
  `from litellm import completion`; `completion(model="<provider>/<model>", messages=[...])`; the proxy is "a self-hosted OpenAI-compatible gateway" with "virtual keys, cost tracking,
  and an admin UI". (Its docs example used a made-up looking model id; do not copy any model id.)
- vLLM (docs.vllm.ai, read 13 Dec): "a fast and easy-to-use library for LLM inference and serving"; features: "Efficient management of attention key and value memory with
  PagedAttention", "Continuous batching of incoming requests, chunked prefill, prefix caching", quantization (FP8, MXFP8/MXFP4, NVFP4, INT8, INT4, GPTQ/AWQ, GGUF, ...);
  "OpenAI-compatible API server, plus Anthropic Messages API and gRPC support"; "Support for NVIDIA GPUs, AMD GPUs, and x86/ARM/PowerPC CPUs". The startup command and any
  Windows/Linux requirement were NOT stated on the page we read: say "check the vLLM docs" and never claim Windows support either way.
- Hugging Face transformers 5.27.1 installs next to torch 2.15.0 (CPU) in /tmp/scratch/venv_torch; the gpt2 repo on the Hub has model.safetensors of 548,105,171 bytes (HTTP
  content-length, 13 Dec) plus config.json, merges.txt, tokenizer files; licence tag mit. DO NOT download it in a lesson: the learner would need ~0.5 GB and a network. Describe it and
  show the arithmetic: 548,105,171 bytes at 4 bytes per float32 parameter is about 137 million parameters (state it as arithmetic, and that gpt2's parameter count was not read from
  a source here).
- google-genai, anthropic, openai, httpx2: installed in /tmp/scratch/venv_sdk ONLY (google-genai 3.9.0 is NOT in the shared phase-2 requirements; do not import it in runnable lesson code).

## Things you must NOT state (not verified)
- Any real model's name, size, context window, price, rate limit, latency, benchmark score, release date or capability. Any provider's free tier or terms. Any claim about what ChatGPT,
  Claude or Gemini "can" or "cannot" do. Windows-specific behaviour of Ollama beyond what is quoted above; whether vLLM runs on Windows; the Gemini docs-site wording.
- How a real provider counts tokens (our count_tokens is a crude stand-in; a real count comes from the provider's tokenizer and differs).
- That the toy models behave like real ones in anything but the MECHANISM they implement.
