# Meridian project tracker

Meridian: An enterprise knowledge and automation assistant: it answers questions from company documents, and, with human approval, takes actions in company systems.

Tick a stage only when it runs on your machine and you can explain its architecture. Ticks survive rebuilds.

Stages built: **0 / 18**

- [ ] Stage 1: Python data processing · phase 1, module 3 · Load, clean and summarise a support-ticket dataset with Python, NumPy and Pandas. `project/s1`
- [ ] Stage 2: A prediction model · phase 7, module 5 · Predict how long a ticket will take to resolve, and measure how wrong the model is. `project/s2`
- [ ] Stage 3: A classification system · phase 7, module 5 · Route each ticket to the right team, and choose the metric that matches the cost of a mistake. `project/s3`
- [ ] Stage 4: A neural network · phase 7, module 6 · Replace the classifier with a small PyTorch network, and learn when that is not an improvement. `project/s4`
- [ ] Stage 5: An NLP application · phase 7, module 8 · Classify tickets from their text with TF-IDF, then with embeddings. `project/s5`
- [ ] Stage 6: An LLM chatbot · phase 2, module 10 · A chatbot over a hosted API and a local model, with prompts you can version. `project/s6`
- [ ] Stage 7: Embeddings and semantic search · phase 3, module 11 · Find the knowledge-base article most similar in meaning to a question. `project/s7`
- [ ] Stage 8: Document-based RAG · phase 3, module 11 · Answer questions from uploaded PDFs, with citations and measured retrieval quality. `project/s8`
- [ ] Stage 9: FastAPI integration · phase 3, module 16 · Serve it as a streaming API with authentication, rate limits and cost tracking. `project/s9`
- [ ] Stage 10: Conversation memory · phase 3, module 16 · Hold multi-turn conversations without overflowing the context window. `project/s10`
- [ ] Stage 11: Tool calling · phase 2, module 10 · Let the model look up a ticket, query a database and draft a reply through typed tools. `project/s11`
- [ ] Stage 12: AI agents · phase 4, module 13 · A loop that plans, calls tools, observes and stops, with a human approval gate. `project/s12`
- [ ] Stage 13: MCP integrations · phase 4, module 14 · Move the tools behind an MCP server any compatible client can use. `project/s13`
- [ ] Stage 14: Multi-agent workflows · phase 4, module 13 · A supervisor that delegates research, drafting and review to specialist agents. `project/s14`
- [ ] Stage 15: Evaluation and observability · phase 5, module 18 · A regression suite, traces for every run, and red-team tests for prompt injection. `project/s15`
- [ ] Stage 16: Docker deployment · phase 6, module 17 · Containerise the services and run them reproducibly. `project/s16`
- [ ] Stage 17: Cloud deployment · phase 6, module 17 · Deploy to a cloud environment with secrets, scaling and a rollback path. `project/s17`
- [ ] Stage 18: Production monitoring and optimisation · phase 6, module 17 · Dashboards, drift checks, cost and latency budgets, and a runbook. `project/s18`

## For every stage, record

- What we are building, and why we need it
- Architecture (diagram) and the technologies involved
- The internal execution flow
- Code location and how to run it
- Tests, performance notes, security notes, deployment notes
