"""
offline_llm: small, honest stand-ins for a language model, so that phase 2 can be studied with no API key, no network and no GPU.

None of these is a real language model of the kind a provider serves. They are built to be READ: each is small enough to hold in your
head, and each shows one mechanism that the real thing also has. Every lesson that uses them says what the stand-in does NOT show.

    toylm.py        a bigram language model trained on the synthetic tickets: tokens, probabilities, temperature, top-k, top-p, a stop token
    fakechat.py     a scripted "chat model" behind the SAME request and response shape the real chat APIs use, including tool calls
    tokenizer_bpe.py  byte-pair-encoding learned from scratch (the algorithm in Sennrich et al. 2015), plus the real GPT-2 tokenizer as a comparison

Run scripts from the folder that holds them (the lessons say which), with the Phase 1 virtual environment active.
"""
