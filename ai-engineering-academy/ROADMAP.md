# AI Engineering Academy: learning roadmap (build-first path)

22 modules · 247 lessons and reviews. **Build path:** 190 lessons, about 593 hours with Meridian stage time (phases 1 to 8). **Backfill:** 57 lessons, 150.5 hours (phase 9). Hours are planning estimates, not measurements. Open `roadmap.html` for the diagrams.

The order is **build first, look inside later**: phases 1 to 5 reach a RAG service, an agent, MCP and an evaluation suite; the theory (calculus, how models learn, the transformer) comes in phase 7, after you have used what it explains.

## Phases and milestones

A * after a module means only part of it is taught in that phase.

| Phase | Modules | Lessons | Effort | At 10 h/week | Milestone |
|---|---|---|---|---|---|
| 1. Foundations: a working workstation | M1*, M0, M3* | 19 | 48 h | weeks 1-5 | A reproducible Python project on your laptop that loads Meridian's ticket data, cleans and summarises it with Pandas and NumPy, and a one-page note of what a model can and cannot do for Meridian. |
| 2. Your first LLM application | M9*, M10* | 16 | 51.5 h | weeks 5-10 | A chatbot over a hosted API and a local model, returning validated JSON and calling a typed tool, and you can say what a token is and what a request costs. |
| 3. Knowledge systems and a real service | M2*, M8*, M11, M16 | 30 | 103 h | weeks 10-21 | A PDF question-answering service in FastAPI that cites its sources, streams its answers, respects a token budget, and whose retrieval quality you have measured rather than assumed. |
| 4. Agents and MCP | M13, M14 | 27 | 93 h | weeks 21-30 | An agent with tools, memory and a human-approval step, exposed through your own MCP server, whose failures you can debug from its trace. |
| 5. Evaluate and secure | M2*, M4*, M5*, M18 | 15 | 43.5 h | weeks 30-34 | An evaluation suite that catches a deliberate regression, and a prompt-injection test that fails before you fix it and passes after. |
| 6. Ship it and use the ecosystem | M17*, M20, M15 | 26 | 80 h | weeks 34-42 | Meridian deployed with CI, monitoring and a cost budget; you can say what Claude Code, Codex and an agent framework each do, and have judged one framework by porting one component of Meridian. |
| 7. Under the hood | M1*, M2*, M4*, M5*, M6*, M8*, M9* | 33 | 108 h | weeks 42-53 | Train a neural network in PyTorch on your own GPU, diagnose a failing run from its loss curve, and trace one prompt through a transformer on paper. |
| 8. Customise and keep up | M17*, M12, M19 | 24 | 66 h | weeks 53-60 | A LoRA fine-tune on your 6 GB GPU compared honestly with a prompt-only baseline, and a sourced briefing on what changed in AI this quarter. |
| 9. Backfill: when a job or curiosity needs it | M1*, M2*, M3*, M4*, M5*, M6*, M7, M8*, M10*, M21 | 57 | 150.5 h | when needed | No milestone: pick up a lesson when a project or role needs it. Computer vision, the classical-ML algorithm zoo, the history of AI and researcher depth live here. |

## Timeline, honestly

| Milestone | Cumulative hours | Weeks at 10 h/week |
|---|---|---|
| End of phase 1: Foundations: a working workstation | 48 | 5 |
| End of phase 2: Your first LLM application | 99.5 | 10 |
| End of phase 3: Knowledge systems and a real service | 202.5 | 21 |
| End of phase 4: Agents and MCP | 295.5 | 30 |
| End of phase 5: Evaluate and secure | 339 | 34 |
| End of phase 6: Ship it and use the ecosystem | 419 | 42 |
| End of phase 7: Under the hood | 527 | 53 |
| End of phase 8: Customise and keep up | 593 | 60 |

The earlier promise of about 30 weeks summed whole application modules only. It left out the statistics, evaluation metrics and Meridian stage time the application phases need. The real core is 339 hours.

## The order, and why

| # | When | Module | Time | Why here |
|---|---|---|---|---|
| 1 | Phase 1 | M1 Introduction to Artificial Intelligence (3 of 7 lessons) | 7 h | The vocabulary and the failure modes every later lesson uses. Lesson 1 is already written. The two lessons that restate training and data vocabulary move to phase 7, right before machine learning, where they are used. |
| 2 | Phase 1 | M0 Workstation, Hardware & Local AI Setup | 8.5 h | Placed after the first AI ideas on purpose: the memory arithmetic needs the idea of a parameter. Must come before any package install or GPU work. |
| 3 | Phase 1 | M3 Python for AI Engineering (12 of 13 lessons) | 28.5 h | The Python and NumPy/Pandas you need before any model code. (The SciPy/scikit-learn tour is backfill.) |
| 4 | Phase 2 | M9 Transformers and Large Language Models (6 of 15 lessons) | 15 h | Only the half of Module 9 you need to USE an LLM well: what a token is and costs, what a context window is, what temperature does, and what 'fits in 6 GB' means. These lessons must be written without needing attention or neural-network knowledge. The half that looks inside comes later, in phase 7. |
| 5 | Phase 2 | M10 Generative AI Engineering (10 of 12 lessons) | 28.5 h | Your first LLM application: prompts, structured output, tool calling, a hosted API and a local model. |
| 6 | Phase 3 | M2 Mathematics for AI Engineers (3 of 15 lessons) | 7 h | Just the vectors: an embedding is a vector, and similarity is a dot product. The calculus and statistics wait. |
| 7 | Phase 3 | M8 Natural Language Processing (2 of 10 lessons) | 5.5 h | Hybrid search and RAG failure analysis need keyword retrieval (TF-IDF, BM25). Word embeddings wait until phase 7. |
| 8 | Phase 3 | M11 Embeddings, Vector Databases and RAG | 41.5 h | Retrieval-augmented generation: the most common production LLM architecture. |
| 9 | Phase 3 | M16 AI Application Backend Engineering | 33 h | Where your Java and FastAPI experience pays off: streaming, state, retries, cost, tenants. |
| 10 | Phase 4 | M13 Agentic AI and AI Agents | 57 h | An agent is an LLM application plus a loop, so it comes after the application and the service. |
| 11 | Phase 4 | M14 MCP, Tool Integration and the AI Ecosystem | 24 h | Standardise the tools you built for the agent. |
| 12 | Phase 5 | M2 Mathematics for AI Engineers (4 of 15 lessons) | 10 h | The statistics you need to compare two prompts or two models honestly. |
| 13 | Phase 5 | M4 Data Engineering and Data Preparation for AI (1 of 9 lessons) | 2.5 h | Honest evaluation sets, and data leakage. |
| 14 | Phase 5 | M5 Machine Learning Fundamentals (1 of 18 lessons) | 3 h | Precision, recall, F1, ROC and AUC, taught here because evaluating an LLM system needs them. It must be written to need only Lesson 1, not the earlier machine-learning lessons. |
| 15 | Phase 5 | M18 AI Evaluation, Security and Responsible AI | 24 h | Evaluation, red-teaming and prompt injection against the service and agent you built. |
| 16 | Phase 6 | M17 MLOps and LLMOps (6 of 11 lessons) | 17 h | Containers, CI, monitoring and cost: deploy Meridian. The lessons about training pipelines, experiment tracking and GPU clusters wait for phase 8, when you have trained something. |
| 17 | Phase 6 | M20 ChatGPT, OpenAI, Codex, Claude and the AI Tool Ecosystem | 28.5 h | Claude Code and Codex are agent systems with tools, hooks and subagents, so their architecture makes sense now that you have built one. Researched from official documentation on the day it is written. |
| 18 | Phase 6 | M15 AI Engineering Frameworks and Ecosystem | 22.5 h | After you have built agents and RAG by hand: frameworks are easy to judge once you know what they automate. |
| 19 | Phase 7 | M1 Introduction to Artificial Intelligence (2 of 7 lessons) | 5.5 h | Datasets, features, labels, parameters and how training works, now that you have used a trained model and are about to build one. |
| 20 | Phase 7 | M2 Mathematics for AI Engineers (5 of 15 lessons) | 13.5 h | Now the calculus and information theory, with a reason: you have used a trained model and want to know how one is trained. |
| 21 | Phase 7 | M4 Data Engineering and Data Preparation for AI (1 of 9 lessons) | 2.5 h | Encoding and scaling, for tabular models. |
| 22 | Phase 7 | M5 Machine Learning Fundamentals (8 of 18 lessons) | 21 h | How a machine learns, from first principles: loss, optimisation, generalisation, linear and logistic regression, PCA, and the vocabulary of reinforcement learning. |
| 23 | Phase 7 | M6 Deep Learning and Neural Networks (7 of 12 lessons) | 19.5 h | Neural networks by hand, then in PyTorch on your GPU. |
| 24 | Phase 7 | M8 Natural Language Processing (1 of 10 lessons) | 3 h | Word embeddings: the step from TF-IDF to the vectors you already used in RAG. |
| 25 | Phase 7 | M9 Transformers and Large Language Models (9 of 15 lessons) | 27 h | The half of Module 9 that looks inside: embeddings, attention, the transformer, pretraining, RLHF, the KV cache. You have used the thing; now see how it works. |
| 26 | Phase 8 | M17 MLOps and LLMOps (5 of 11 lessons) | 15.5 h | The training half of MLOps, and the capstone 'notebook to production' lesson. It needs a training loop you have written (phase 7). |
| 27 | Phase 8 | M12 Fine-Tuning and Custom AI Models | 24 h | Fine-tuning is the last resort after prompting and RAG, and you can now measure whether it helped (phase 5). |
| 28 | Phase 8 | M19 Latest AI Trends and Emerging Technologies | 26.5 h | A living module, researched from primary sources on the day you reach it, never written from memory. |
| 29 | Backfill | M1 Introduction to Artificial Intelligence (2 of 7 lessons) | 5 h | Optional history of the field, and the Module 1 review. |
| 30 | Backfill | M2 Mathematics for AI Engineers (3 of 15 lessons) | 7 h | Eigenvectors, expected value and correlation: useful, not blocking. |
| 31 | Backfill | M3 Python for AI Engineering (1 of 13 lessons) | 2 h | SciPy and scikit-learn tour. |
| 32 | Backfill | M4 Data Engineering and Data Preparation for AI (7 of 9 lessons) | 18 h | Data engineering beyond what the path needs. |
| 33 | Backfill | M5 Machine Learning Fundamentals (9 of 18 lessons) | 22.5 h | The classical algorithm zoo (trees, forests, SVM, k-NN, Naive Bayes, k-means, boosting) and hyperparameter tuning. Essential for a tabular-ML role; not needed to build LLM applications. |
| 34 | Backfill | M6 Deep Learning and Neural Networks (5 of 12 lessons) | 13 h | Training pathologies, regularisation, a full training project, TensorFlow/Keras. |
| 35 | Backfill | M7 Computer Vision | 29.5 h | Computer vision. Pick it up when a project needs images. |
| 36 | Backfill | M8 Natural Language Processing (7 of 10 lessons) | 18.5 h | Sequence models, attention history, the NLP-to-LLM story, a sentiment project. |
| 37 | Backfill | M10 Generative AI Engineering (2 of 12 lessons) | 5 h | Image diffusion and audio/video generation. |
| 38 | Backfill | M21 Advanced AI Engineering and Research | 30 h | Researcher and infrastructure depth. Skip unless your role needs it. |

## Cross-module lesson requirements (checked by the build)

| Lesson | Needs first |
|---|---|
| `m10/hugging-face-ollama` | `m09/quantization`, `m00/memory-arithmetic` |
| `m09/quantization` | `m00/memory-arithmetic` |
| `m05/what-is-ml` | `m01/how-systems-learn` |
| `m17/experiments-versioning` | `m06/pytorch-training-loop` |
| `m17/pipelines-serving` | `m06/pytorch-training-loop` |
| `m11/embeddings` | `m02/dot-product-matmul` |
| `m11/similarity-search` | `m02/dot-product-matmul` |
| `m11/hybrid-metadata` | `m08/bow-tfidf-ngrams` |
| `m02/hypothesis-testing` | `m02/descriptive-statistics`, `m02/distributions-sampling` |
| `m02/distributions-sampling` | `m02/probability-bayes` |
| `m18/model-llm-evaluation` | `m05/evaluation-metrics`, `m04/splits-leakage` |
| `m18/llm-as-judge` | `m02/hypothesis-testing` |
| `m05/loss-optimization` | `m02/gradient-descent` |
| `m05/logistic-regression` | `m05/linear-regression` |
| `m06/loss-backprop` | `m02/chain-rule` |
| `m06/optimizers` | `m02/gradient-descent` |
| `m08/word-embeddings` | `m06/layers-forward-propagation` |
| `m09/embeddings-positional` | `m08/word-embeddings` |
| `m09/attention-qkv` | `m02/dot-product-matmul`, `m06/layers-forward-propagation` |
| `m09/pretraining-sft` | `m06/optimizers` |
| `m09/rlhf-dpo` | `m05/reinforcement-learning`, `m02/information-theory` |
| `m09/gpu-memory-kv-cache` | `m09/attention-qkv`, `m00/memory-arithmetic` |
| `m12/sft-peft-lora` | `m06/pytorch-training-loop`, `m09/pretraining-sft` |

## Concepts the brief did not list but later lessons need

| Missing concept | Why it is needed | Taught in |
|---|---|---|
| Information theory: entropy, cross-entropy, KL divergence | Every classification loss, LLM perplexity and the RLHF/DPO penalty term use it. | `m02/information-theory` |
| Number formats and memory arithmetic (fp32, fp16, bf16, int8) | You cannot reason about VRAM, quantisation or 'will this model fit?' without it. | `m00/memory-arithmetic` |
| Git, Jupyter, reproducible environments | Experiments that cannot be rerun are not evidence. | `m00/python-environment` |
| Dimensionality reduction (PCA) and visualising embeddings | Used as a black box (with one paragraph of explanation) when you first plot embeddings in phase 3; taught properly in phase 6. | `m05/hierarchical-pca` |
| Reinforcement learning basics (policy, reward) | RLHF and agent training borrow its vocabulary. | `m05/reinforcement-learning` |
| Classical information retrieval (TF-IDF, BM25) | Hybrid search and RAG failure analysis depend on it. | `m08/bow-tfidf-ngrams` |
| Confidence intervals and A/B testing | Comparing two models or prompts without them is guesswork. | `m02/hypothesis-testing` |
| Cost, latency and token economics | A feature that is correct but unaffordable is not shippable. | `m16/routing-cost` |
| Basic graph concepts | Graph RAG and agent workflows (LangGraph) are graphs. | `m11/advanced-rag` |

## Essential for an AI engineer versus a researcher

| Topic | AI engineer | Researcher or infrastructure engineer |
|---|---|---|
| Vectors, dot product, matrix shapes | Essential: you meet them in every embedding and every shape error. | Same, plus decompositions (SVD) and their numerical stability. |
| Eigenvalues and eigenvectors | Intuition only: they explain PCA and why some directions matter. | Derivations and use in analysing training dynamics. |
| Derivatives, chain rule, gradient descent | Essential: it is what 'training' means. Do one backpropagation by hand. | Second-order methods, convergence proofs, loss-landscape geometry. |
| Probability, Bayes, distributions | Essential: softmax, sampling, evaluation and uncertainty all use it. | Measure theory, variational inference, probabilistic models. |
| Entropy, cross-entropy, KL divergence | Essential at the level of 'what the loss measures'. | Derive losses and bounds; information-theoretic analyses. |
| Classical ML algorithms | Know when a gradient-boosted tree beats a neural network on tabular data. | Statistical learning theory, generalisation bounds. |
| Backpropagation and optimisers | Essential: be able to read a training loop and diagnose a bad loss curve. | Design new optimisers, schedules and normalisation schemes. |
| Convolutions and CNNs | Working: use pretrained vision models and transfer learning. | Architecture search, new vision backbones. |
| Self-attention and the transformer | Essential: you will explain it in every interview and debug context-length problems. | Variants (linear, sparse, state-space), scaling-law research. |
| Pretraining, SFT, RLHF, DPO | Essential at the level of 'what each stage changes and costs'. | Design data mixtures, reward models and alignment methods. |
| Prompting, structured output, tool calling | Essential: the daily work of a GenAI engineer. | Mostly not a research topic. |
| Embeddings, vector search, RAG | Essential: the most common production LLM architecture. | Representation learning; new retrieval architectures. |
| Agents, MCP, orchestration | Essential: the fastest-growing application layer. | Planning, long-horizon reasoning, agent training. |
| Evaluation and security | Essential and under-taught: it separates demos from products. | Benchmarks, interpretability, adversarial robustness research. |
| Fine-tuning with LoRA/QLoRA | Working: know when it helps and run one on a single GPU. | Full-scale fine-tuning and training-recipe research. |
| Distributed training, CUDA kernels | Awareness: know that they exist and what they cost. | The core of infrastructure and research-engineering work. |

## The seven roles

| Role | What they do | Skills | Progression |
|---|---|---|---|
| **Machine Learning Engineer** | Builds, trains and ships models, mostly on structured or domain-specific data. | Statistics, classical ML, PyTorch or scikit-learn, feature pipelines, MLOps. | Junior ML engineer, then senior, then staff or ML platform lead. |
| **AI Engineer** | Builds products on top of existing models: APIs, retrieval, evaluation, integration into real systems. | Strong backend skills, LLM APIs, RAG, evaluation, cost and latency management. | AI engineer, senior AI engineer, then AI architect or tech lead. |
| **GenAI Engineer** | An AI engineer focused on generative models: text, image, audio and multimodal applications. | Everything in AI Engineer, plus prompt design, diffusion and speech models, content safety. | GenAI engineer, then lead for a product area. |
| **LLM Engineer** | Works closer to the model: fine-tuning, serving, quantisation, inference performance. | Transformers in depth, PEFT/LoRA, vLLM-style serving, GPU memory, evaluation. | LLM engineer, then LLM platform or applied-research lead. |
| **AI Research Engineer** | Implements and scales research ideas; trains models and runs experiments. | Deep PyTorch, distributed training, reading and reproducing papers, strong mathematics. | Research engineer, then research scientist or research lead. |
| **AI Infrastructure Engineer** | Runs the GPU fleet, training and serving platforms, and their cost. | Kubernetes, CUDA basics, networking, scheduling, observability, capacity planning. | Infrastructure engineer, then platform architect. |
| **Agentic AI Engineer** | Builds systems where models plan and act through tools, with oversight and safety. | AI Engineer skills plus agent design, MCP, state and checkpointing, sandboxing, agent evaluation. | Agentic AI engineer, then agent-platform architect. |

## Your hardware (RTX 4050, 6 GB VRAM)

Arithmetic, not benchmarks. Module 0 teaches you to measure.

| Experiment | Fits? | Why |
|---|---|---|
| Train small neural networks (a few million parameters) | Yes | A million fp32 parameters is 4 MB (1,000,000 × 4 bytes), so the weights are nowhere near 6 GB. |
| Fine-tune a small pretrained image model (ResNet-18 class) | Yes, expected | Weights of a network with around ten million parameters are tens of MB; activations grow with batch size. Module 7 counts the parameters and measures the memory instead of quoting them. |
| Run a 1 to 3 billion parameter language model, 4-bit | Comfortably | Weights about 0.5 byte per parameter: roughly 0.5 to 1.5 GB, plus KV cache. |
| Run a 7 to 8 billion parameter model, 4-bit | Tight | Weights alone about 3.5 to 4 GB; add KV cache and runtime overhead and little of 6 GB remains. Short contexts only. Measure it in Module 0. |
| Run a 7 billion parameter model at 16-bit | No | 7 billion × 2 bytes = 14 GB, more than twice your VRAM. |
| QLoRA fine-tune a small (1 to 3 billion) model | Plausible | 4-bit frozen base plus small trainable adapters. To be confirmed in Module 12 with a real run. |
| QLoRA fine-tune a 7 billion parameter model | Probably not | Base weights, optimiser state, activations and sequence length compete for 6 GB. Use a rented GPU. |
| Train a foundation model | No | Not on any laptop. You learn how it is done in Module 21; you do not do it. |

## Meridian stages

| # | Stage | Module | Built in | What you build |
|---|---|---|---|---|
| 1 | Python data processing | M3 | phase 1 | Load, clean and summarise a support-ticket dataset with Python, NumPy and Pandas. |
| 2 | A prediction model | M5 | phase 7 | Predict how long a ticket will take to resolve, and measure how wrong the model is. |
| 3 | A classification system | M5 | phase 7 | Route each ticket to the right team, and choose the metric that matches the cost of a mistake. |
| 4 | A neural network | M6 | phase 7 | Replace the classifier with a small PyTorch network, and learn when that is not an improvement. |
| 5 | An NLP application | M8 | phase 7 | Classify tickets from their text with TF-IDF, then with embeddings. |
| 6 | An LLM chatbot | M10 | phase 2 | A chatbot over a hosted API and a local model, with prompts you can version. |
| 7 | Embeddings and semantic search | M11 | phase 3 | Find the knowledge-base article most similar in meaning to a question. |
| 8 | Document-based RAG | M11 | phase 3 | Answer questions from uploaded PDFs, with citations and measured retrieval quality. |
| 9 | FastAPI integration | M16 | phase 3 | Serve it as a streaming API with authentication, rate limits and cost tracking. |
| 10 | Conversation memory | M16 | phase 3 | Hold multi-turn conversations without overflowing the context window. |
| 11 | Tool calling | M10 | phase 2 | Let the model look up a ticket, query a database and draft a reply through typed tools. |
| 12 | AI agents | M13 | phase 4 | A loop that plans, calls tools, observes and stops, with a human approval gate. |
| 13 | MCP integrations | M14 | phase 4 | Move the tools behind an MCP server any compatible client can use. |
| 14 | Multi-agent workflows | M13 | phase 4 | A supervisor that delegates research, drafting and review to specialist agents. |
| 15 | Evaluation and observability | M18 | phase 5 | A regression suite, traces for every run, and red-team tests for prompt injection. |
| 16 | Docker deployment | M17 | phase 6 | Containerise the services and run them reproducibly. |
| 17 | Cloud deployment | M17 | phase 6 | Deploy to a cloud environment with secrets, scaling and a rollback path. |
| 18 | Production monitoring and optimisation | M17 | phase 6 | Dashboards, drift checks, cost and latency budgets, and a runbook. |

## Folder structure

```
ai-engineering-academy/
  index.html                dashboard: roadmap, progress, modules, search
  README.md  ROADMAP.md  PROGRESS.md  LEARNING_GUIDELINES.md
  CONCEPT_DEPENDENCIES.md  GLOSSARY.md  PROJECT_TRACKER.md  INTERVIEW_TRACKER.md  LEARNING_NOTES.md
  assets/                   css, js, vendored mermaid + highlight.js (works offline)
  00-setup/                          module 0  Setup  (4/4 written)
  01-ai-fundamentals/                module 1  AI Fundamentals  (7/7 written)
  02-mathematics/                    module 2  Mathematics  (15/15 written)
  03-python-for-ai/                  module 3  Python  (13/13 written)
  04-data-engineering/               module 4  Data  (9/9 written)
  05-machine-learning/               module 5  Machine Learning  (18/18 written)
  06-deep-learning/                  module 6  Deep Learning  (12/12 written)
  07-computer-vision/                module 7  Vision  (11/11 written)
  08-natural-language-processing/    module 8  NLP  (10/10 written)
  09-transformers-and-llms/          module 9  Transformers & LLMs  (15/15 written)
  10-generative-ai/                  module 10 GenAI Engineering  (12/12 written)
  11-embeddings-and-rag/             module 11 Embeddings & RAG  (14/14 written)
  12-fine-tuning/                    module 12 Fine-Tuning  (8/8 written)
  13-agentic-ai/                     module 13 Agents  (18/18 written)
  14-mcp-and-tool-integration/       module 14 MCP  (9/9 written)
  15-ai-frameworks/                  module 15 Frameworks  (9/9 written)
  16-ai-backend-engineering/         module 16 AI Backend  (11/11 written)
  17-mlops-and-llmops/               module 17 MLOps  (11/11 written)
  18-ai-evaluation-and-security/     module 18 Evaluation & Security  (9/9 written)
  19-latest-ai-trends/               module 19 Latest Trends  (11/11 written)
  20-ai-tools-and-ecosystem/         module 20 AI Tools  (11/11 written)
  21-advanced-ai-engineering/        module 21 Advanced  (10/10 written)
  projects/                 Meridian, the running project, stage by stage
  exercises/                every hands-on exercise in one place
  interview-preparation/    questions by module and level; the seven roles compared
  diagrams/                 the ten required diagrams, plus a gallery of every diagram
  research-papers/          notes on papers you have read
  datasets/                 small datasets used by the lessons
  references/               the sources behind the claims, with the date each was checked
  examples/                 runnable code the lessons quote
  src/  tools/              lesson sources, curriculum.py, build.py, verify.py, AUTHORING.md
```
