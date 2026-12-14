# Learning progress tracker

**Written** means the lesson page exists. **Complete** means *you* ticked it after reading it and doing its exercise. Ticks (`[x]`) are preserved across rebuilds, so edit them freely. The browser dashboard keeps its own copy in localStorage; this file is the durable one.

## Where you are

- Lessons written: **247 / 247**
- Lessons you have completed: **0 / 247**
- Next lesson: **What is AI, and how is it different from the software you already write?** (`m01/what-is-ai`, 3 h)
- Written but not yet completed: 247
- What you learned, what to revise, and gaps found: see `LEARNING_NOTES.md`.

## Phase 1: Foundations: a working workstation (core)

> Milestone: A reproducible Python project on your laptop that loads Meridian's ticket data, cleans and summarises it with Pandas and NumPy, and a one-page note of what a model can and cannot do for Meridian.

### Module 1: Introduction to Artificial Intelligence (part: 3 of 7 lessons)

- [ ] What is AI, and how is it different from the software you already write? · 3 h · written `m01/what-is-ai`
- [ ] AI vs machine learning vs deep learning, narrow vs general, predictive vs generative · 2 h · written `m01/ai-ml-dl-landscape`
- [ ] What AI cannot do: limits, failure modes and when not to use it · 2 h · written `m01/limitations`

### Module 0: Workstation, Hardware & Local AI Setup

- [ ] Python, virtual environments, Jupyter and Git on Windows 11 · 2 h · written `m00/python-environment`
- [ ] CPU vs GPU, CUDA and VRAM: what your RTX 4050 laptop can and cannot do · 2.5 h · written `m00/hardware-reality`
- [ ] Bytes, number formats and the arithmetic of model size · 2 h · written `m00/memory-arithmetic`
- [ ] PyTorch with CUDA, and watching the GPU work · 2 h · written `m00/gpu-check`

### Module 3: Python for AI Engineering (part: 12 of 13 lessons)

- [ ] Python fundamentals you must be fluent in · 2 h · written `m03/python-core-review`
- [ ] Classes, dataclasses and type hints for AI codebases · 2 h · written `m03/oop-dataclasses-typehints`
- [ ] Iterators, generators and comprehensions · 2 h · written `m03/iterators-generators-comprehensions`
- [ ] Decorators, exceptions, file handling and JSON · 2.5 h · written `m03/decorators-exceptions-files-json`
- [ ] Dependencies, packaging and project layout · 2 h · written `m03/packaging-project-layout`
- [ ] Async programming and calling HTTP APIs · 2.5 h · written `m03/async-and-apis`
- [ ] NumPy I: arrays, shapes and vectorisation · 2.5 h · written `m03/numpy-arrays`
- [ ] NumPy II: broadcasting, indexing and linear-algebra operations · 2.5 h · written `m03/numpy-broadcasting`
- [ ] Pandas I: Series, DataFrames and selection · 2.5 h · written `m03/pandas-basics`
- [ ] Pandas II: grouping, merging and cleaning · 2.5 h · written `m03/pandas-cleaning`
- [ ] Matplotlib and Seaborn: seeing your data · 2.5 h · written `m03/matplotlib-seaborn`
- [ ] Module review & interview preparation · 3 h · written `m03/interview`

## Phase 2: Your first LLM application (core)

> Milestone: A chatbot over a hosted API and a local model, returning validated JSON and calling a typed tool, and you can say what a token is and what a request costs.

### Module 9: Transformers and Large Language Models (part: 6 of 15 lessons)

- [ ] What a language model is: predicting the next token · 2.5 h · written `m09/language-models`
- [ ] Tokens, vocabulary and token IDs · 2.5 h · written `m09/tokenization-bpe`
- [ ] GPT-style models, parameters and weights · 2.5 h · written `m09/gpt-conceptual`
- [ ] Inference: temperature, top-k, top-p and hallucinations · 3 h · written `m09/inference-sampling`
- [ ] Quantisation and model sizes · 2.5 h · written `m09/quantization`
- [ ] Open-weight and proprietary models, and model limitations · 2 h · written `m09/open-vs-proprietary`

### Module 10: Generative AI Engineering (part: 10 of 12 lessons)

- [ ] Generative vs predictive AI, and the shape of an LLM application · 2 h · written `m10/genai-landscape`
- [ ] Prompt engineering: system prompts, few-shot and reasoning prompts · 3 h · written `m10/prompting`
- [ ] Structured outputs and JSON mode · 2.5 h · written `m10/structured-outputs`
- [ ] Function calling and tool calling · 3 h · written `m10/function-tool-calling`
- [ ] The OpenAI, Anthropic and Gemini APIs side by side · 3 h · written `m10/provider-apis`
- [ ] Hugging Face and running local models with Ollama · 3 h · written `m10/hugging-face-ollama`
- [ ] vLLM, LiteLLM and when to use an API or a local model · 2.5 h · written `m10/serving-litellm-vllm`
- [ ] Multimodal AI, speech-to-text and text-to-speech · 2.5 h · written `m10/multimodal-speech`
- [ ] Project: an LLM chatbot with a local and a hosted backend · 4 h · written `m10/project-llm-chatbot`
- [ ] Module review & interview preparation · 3 h · written `m10/interview`

## Phase 3: Knowledge systems and a real service (core)

> Milestone: A PDF question-answering service in FastAPI that cites its sources, streams its answers, respects a token budget, and whose retrieval quality you have measured rather than assumed.

### Module 2: Mathematics for AI Engineers (part: 3 of 15 lessons)

- [ ] Scalars, vectors, matrices and tensors: data as shapes · 2.5 h · written `m02/scalars-vectors-matrices`
- [ ] The dot product and matrix multiplication · 2.5 h · written `m02/dot-product-matmul`
- [ ] Transpose, shapes and the errors you will meet · 2 h · written `m02/transpose-shape-errors`

### Module 8: Natural Language Processing (part: 2 of 10 lessons)

- [ ] Tokenisation, stemming, lemmatisation and stop words · 2.5 h · written `m08/text-preprocessing`
- [ ] Bag of words, TF-IDF and n-grams · 3 h · written `m08/bow-tfidf-ngrams`

### Module 11: Embeddings, Vector Databases and RAG

- [ ] What embeddings are, and why we turn text into vectors · 3 h · written `m11/embeddings`
- [ ] Cosine similarity, vector dimensions, dense and sparse embeddings · 2.5 h · written `m11/similarity-search`
- [ ] Vector search and approximate nearest neighbours · 2.5 h · written `m11/ann-indexes`
- [ ] Vector databases: Chroma, FAISS, Qdrant, pgvector, Pinecone and Weaviate · 3 h · written `m11/vector-databases`
- [ ] What RAG is, why it exists, and the complete architecture (diagram F) · 3 h · written `m11/rag-architecture`
- [ ] Document ingestion: extraction, chunking and overlap · 3 h · written `m11/ingestion-chunking`
- [ ] Retrieval, reranking and context construction · 3 h · written `m11/retrieval-reranking`
- [ ] Hybrid search and metadata filtering · 2.5 h · written `m11/hybrid-metadata`
- [ ] Grounded generation and citations · 2.5 h · written `m11/generation-citations`
- [ ] Query rewriting and multi-query retrieval · 2.5 h · written `m11/query-transformation`
- [ ] Advanced RAG: Graph RAG and agentic RAG · 3 h · written `m11/advanced-rag`
- [ ] RAG evaluation and common failure scenarios · 3 h · written `m11/rag-evaluation-failures`
- [ ] Project: a document-based AI assistant for PDFs · 5 h · written `m11/project-pdf-assistant`
- [ ] Module review & interview preparation · 3 h · written `m11/interview`

### Module 16: AI Application Backend Engineering

- [ ] Designing AI-powered backend applications · 2.5 h · written `m16/architecture`
- [ ] FastAPI for LLM applications: async calls, timeouts and retries · 3 h · written `m16/fastapi-llm`
- [ ] Streaming responses: Server-Sent Events and WebSockets · 2.5 h · written `m16/streaming`
- [ ] Conversation management, chat history and the context window · 3 h · written `m16/conversations-context`
- [ ] Background jobs and document ingestion pipelines · 3 h · written `m16/background-ingestion`
- [ ] Caching LLM responses, rate limits and retry strategies · 2.5 h · written `m16/caching-rate-limits`
- [ ] Authentication, authorisation and multi-tenancy · 3 h · written `m16/auth-multitenancy`
- [ ] Model routing, token tracking and cost management · 3 h · written `m16/routing-cost`
- [ ] Production error handling and reliability · 2.5 h · written `m16/production-errors`
- [ ] Project: a production-oriented AI backend · 5 h · written `m16/project-ai-backend`
- [ ] Module review & interview preparation · 3 h · written `m16/interview`

## Phase 4: Agents and MCP (core)

> Milestone: An agent with tools, memory and a human-approval step, exposed through your own MCP server, whose failures you can debug from its trace.

### Module 13: Agentic AI and AI Agents

- [ ] What an AI agent is, and how it differs from a chatbot or an LLM application · 2.5 h · written `m13/what-is-agent`
- [ ] The agent loop: plan, reason, act, observe, reflect (diagram G) · 3.5 h · written `m13/agent-loop`
- [ ] Tool use and function calling inside agents · 3 h · written `m13/tools-in-agents`
- [ ] Memory and context management · 3 h · written `m13/memory-context`
- [ ] ReAct and tool-using agents · 2.5 h · written `m13/react-architecture`
- [ ] Planning, task decomposition and reflection · 2.5 h · written `m13/planning-reflection`
- [ ] Multi-agent systems: supervisor-worker, hierarchical and collaborative (diagram H) · 3.5 h · written `m13/multi-agent`
- [ ] Agent frameworks: LangChain, LangGraph, CrewAI, AutoGen and the vendor SDKs · 3 h · written `m13/frameworks-overview`
- [ ] State, checkpointing, long-running agents and human-in-the-loop · 3 h · written `m13/state-checkpointing-hitl`
- [ ] Agent reliability, cost and latency · 2.5 h · written `m13/reliability-cost`
- [ ] Tool permissions, sandboxing, prompt injection and agent security · 3 h · written `m13/agent-security`
- [ ] Agent evaluation and observability · 2.5 h · written `m13/agent-eval-observability`
- [ ] Project: a research assistant · 4 h · written `m13/project-research-assistant`
- [ ] Project: a coding assistant · 4 h · written `m13/project-coding-assistant`
- [ ] Projects: a document-analysis agent and an email assistant · 4 h · written `m13/project-document-email`
- [ ] Projects: a multi-agent research workflow and an autonomous agent with human approval · 5 h · written `m13/project-multi-agent-approval`
- [ ] Why agents fail, how to debug them and when not to use one · 2.5 h · written `m13/when-not-to-use`
- [ ] Module review & interview preparation · 3 h · written `m13/interview`

### Module 14: MCP, Tool Integration and the AI Ecosystem

- [ ] What MCP is and why it was introduced · 2 h · written `m14/why-mcp`
- [ ] MCP architecture: clients, servers, tools, resources and prompts (diagram I) · 3 h · written `m14/mcp-architecture`
- [ ] MCP vs function calling, REST and A2A · 2.5 h · written `m14/mcp-vs-alternatives`
- [ ] Building an MCP server · 3.5 h · written `m14/build-mcp-server`
- [ ] Connecting an MCP server to an AI client · 2.5 h · written `m14/connect-client`
- [ ] Integrations: databases, file systems, APIs and developer tools · 3 h · written `m14/integrations`
- [ ] MCP security · 2.5 h · written `m14/mcp-security`
- [ ] The Agent2Agent protocol · 2 h · written `m14/a2a-protocol`
- [ ] Module review & interview preparation · 3 h · written `m14/interview`

## Phase 5: Evaluate and secure (core)

> Milestone: An evaluation suite that catches a deliberate regression, and a prompt-injection test that fails before you fix it and passes after.

### Module 2: Mathematics for AI Engineers (part: 4 of 15 lessons)

- [ ] Mean, median, mode, variance and standard deviation · 2 h · written `m02/descriptive-statistics`
- [ ] Probability, conditional probability and Bayes' theorem · 3 h · written `m02/probability-bayes`
- [ ] Distributions, the normal distribution and sampling · 2.5 h · written `m02/distributions-sampling`
- [ ] Hypothesis testing, confidence intervals and A/B tests · 2.5 h · written `m02/hypothesis-testing`

### Module 4: Data Engineering and Data Preparation for AI (part: 1 of 9 lessons)

- [ ] Training, validation and test sets, and data leakage · 2.5 h · written `m04/splits-leakage`

### Module 5: Machine Learning Fundamentals (part: 1 of 18 lessons)

- [ ] Evaluating models: cross-validation, precision, recall, F1, ROC and AUC · 3 h · written `m05/evaluation-metrics`

### Module 18: AI Evaluation, Security and Responsible AI

- [ ] Why AI evaluation is difficult · 2 h · written `m18/why-evaluation-hard`
- [ ] Model and LLM evaluation: metrics, benchmarks, human and automated · 3 h · written `m18/model-llm-evaluation`
- [ ] RAG and agent evaluation · 3 h · written `m18/rag-agent-evaluation`
- [ ] LLM-as-a-judge and its limitations · 2.5 h · written `m18/llm-as-judge`
- [ ] Promptfoo, LangSmith and Arize Phoenix · 2.5 h · written `m18/eval-tooling`
- [ ] Prompt injection, jailbreaking and red teaming · 3 h · written `m18/prompt-injection-red-teaming`
- [ ] Data privacy, model security and supply-chain security · 2.5 h · written `m18/privacy-supply-chain`
- [ ] Bias, fairness, governance and responsible AI · 2.5 h · written `m18/responsible-ai`
- [ ] Module review & interview preparation · 3 h · written `m18/interview`

## Phase 6: Ship it and use the ecosystem

> Milestone: Meridian deployed with CI, monitoring and a cost budget; you can say what Claude Code, Codex and an agent framework each do, and have judged one framework by porting one component of Meridian.

### Module 17: MLOps and LLMOps (part: 6 of 11 lessons)

- [ ] What MLOps is, and why ML projects need different operations · 2 h · written `m17/mlops-why`
- [ ] Monitoring: model drift, data drift and performance · 3 h · written `m17/monitoring-drift`
- [ ] Docker for AI · 2.5 h · written `m17/docker-for-ai`
- [ ] CI/CD for machine learning · 2.5 h · written `m17/cicd-for-ml`
- [ ] LLMOps: prompt versioning, evaluation pipelines, observability and cost · 3 h · written `m17/llmops`
- [ ] Deploying Meridian to the cloud · 4 h · written `m17/cloud-deployment`

### Module 20: ChatGPT, OpenAI, Codex, Claude and the AI Tool Ecosystem

- [ ] OpenAI: foundation models, ChatGPT and how a chat product works · 2.5 h · written `m20/openai-ecosystem`
- [ ] ChatGPT tools: projects, memory, deep research, voice, images and GPTs · 2.5 h · written `m20/chatgpt-capabilities`
- [ ] The OpenAI API platform · 3 h · written `m20/openai-platform`
- [ ] Codex and coding-agent workflows · 3 h · written `m20/codex`
- [ ] Anthropic and Claude: models, capabilities and the API · 2.5 h · written `m20/anthropic-claude`
- [ ] Claude Code: architecture and workflow · 3.5 h · written `m20/claude-code`
- [ ] Google: Gemini, Google AI Studio and Gemini CLI · 2 h · written `m20/google-ecosystem`
- [ ] GitHub Copilot, Cursor and Windsurf · 2 h · written `m20/developer-tools`
- [ ] Hugging Face, Ollama, Perplexity and open-source models · 2 h · written `m20/open-ecosystem`
- [ ] Comparisons and a decision guide · 2.5 h · written `m20/comparisons`
- [ ] Module review & interview preparation · 3 h · written `m20/interview`

### Module 15: AI Engineering Frameworks and Ecosystem

- [ ] How to judge a framework · 2 h · written `m15/choosing-frameworks`
- [ ] Hugging Face Transformers · 2.5 h · written `m15/hf-transformers`
- [ ] LangChain and LangGraph · 3 h · written `m15/langchain-langgraph`
- [ ] LlamaIndex and Haystack · 2.5 h · written `m15/llamaindex-haystack`
- [ ] DSPy and Semantic Kernel · 2.5 h · written `m15/dspy-semantic-kernel`
- [ ] Pydantic AI, Instructor and LiteLLM · 2.5 h · written `m15/pydantic-ai-instructor-litellm`
- [ ] MLflow, Weights & Biases and Ray · 2.5 h · written `m15/mlflow-wandb-ray`
- [ ] vLLM and Ollama as serving tools · 2 h · written `m15/vllm-ollama`
- [ ] Module review & interview preparation · 3 h · written `m15/interview`

## Phase 7: Under the hood

> Milestone: Train a neural network in PyTorch on your own GPU, diagnose a failing run from its loss curve, and trace one prompt through a transformer on paper.

### Module 1: Introduction to Artificial Intelligence (part: 2 of 7 lessons)

- [ ] Datasets, features, labels, models and parameters · 2.5 h · written `m01/data-vocabulary`
- [ ] Training, loss and inference: how an AI system learns · 3 h · written `m01/how-systems-learn`

### Module 2: Mathematics for AI Engineers (part: 5 of 15 lessons)

- [ ] Functions, derivatives and slopes · 2.5 h · written `m02/functions-derivatives`
- [ ] Partial derivatives and gradients · 2.5 h · written `m02/partial-derivatives-gradients`
- [ ] The chain rule · 2.5 h · written `m02/chain-rule`
- [ ] Gradient descent from scratch · 3 h · written `m02/gradient-descent`
- [ ] Entropy, cross-entropy and KL divergence · 3 h · written `m02/information-theory`

### Module 4: Data Engineering and Data Preparation for AI (part: 1 of 9 lessons)

- [ ] Encoding, normalisation and standardisation · 2.5 h · written `m04/encoding-scaling`

### Module 5: Machine Learning Fundamentals (part: 8 of 18 lessons)

- [ ] What machine learning is: learning a function from data · 2.5 h · written `m05/what-is-ml`
- [ ] Supervised, unsupervised, semi-supervised, self-supervised and reinforcement learning · 2 h · written `m05/learning-paradigms`
- [ ] Loss functions, cost functions and optimisation · 2.5 h · written `m05/loss-optimization`
- [ ] Linear regression · 3 h · written `m05/linear-regression`
- [ ] Overfitting, underfitting, bias, variance and regularisation · 3 h · written `m05/overfitting-bias-variance`
- [ ] Logistic regression · 3 h · written `m05/logistic-regression`
- [ ] Hierarchical clustering and PCA · 2.5 h · written `m05/hierarchical-pca`
- [ ] Reinforcement learning basics · 2.5 h · written `m05/reinforcement-learning`

### Module 6: Deep Learning and Neural Networks (part: 7 of 12 lessons)

- [ ] Why deep learning, and how it differs from classical machine learning · 2 h · written `m06/why-deep-learning`
- [ ] Artificial neurons and the perceptron · 2.5 h · written `m06/neuron-perceptron`
- [ ] Layers, weights, biases, activations and forward propagation · 3 h · written `m06/layers-forward-propagation`
- [ ] Loss functions and backpropagation by hand (diagram C) · 3.5 h · written `m06/loss-backprop`
- [ ] Optimisers, learning rate, batches and epochs · 3 h · written `m06/optimizers`
- [ ] PyTorch: tensors, autograd and the training loop · 3 h · written `m06/pytorch-training-loop`
- [ ] Training on your RTX 4050: devices, batch size and out-of-memory errors · 2.5 h · written `m06/pytorch-on-gpu`

### Module 8: Natural Language Processing (part: 1 of 10 lessons)

- [ ] Word embeddings: Word2Vec, GloVe and FastText · 3 h · written `m08/word-embeddings`

### Module 9: Transformers and Large Language Models (part: 9 of 15 lessons)

- [ ] Embeddings and positional encoding · 3 h · written `m09/embeddings-positional`
- [ ] Self-attention: queries, keys and values · 3.5 h · written `m09/attention-qkv`
- [ ] Multi-head attention and the transformer block · 3 h · written `m09/multihead-transformer-block`
- [ ] The full architecture: encoder, decoder and decoder-only (diagram D) · 3 h · written `m09/transformer-architecture`
- [ ] Pretraining, fine-tuning, instruction tuning and SFT · 2.5 h · written `m09/pretraining-sft`
- [ ] RLHF and DPO · 3 h · written `m09/rlhf-dpo`
- [ ] What happens when you send a prompt to ChatGPT (diagram E) · 3 h · written `m09/prompt-journey`
- [ ] Why LLMs need GPUs: VRAM, model loading and the KV cache · 3 h · written `m09/gpu-memory-kv-cache`
- [ ] Module review & interview preparation · 3 h · written `m09/interview`

## Phase 8: Customise and keep up

> Milestone: A LoRA fine-tune on your 6 GB GPU compared honestly with a prompt-only baseline, and a sourced briefing on what changed in AI this quarter.

### Module 17: MLOps and LLMOps (part: 5 of 11 lessons)

- [ ] Experiment tracking, data and model versioning, and the model registry · 3 h · written `m17/experiments-versioning`
- [ ] Training and inference pipelines, and model serving · 3 h · written `m17/pipelines-serving`
- [ ] Kubernetes for AI workloads, GPU scheduling and Kubeflow · 3 h · written `m17/kubernetes-gpu`
- [ ] From notebook to production: the whole path (diagram J) · 3.5 h · written `m17/notebook-to-production`
- [ ] Module review & interview preparation · 3 h · written `m17/interview`

### Module 12: Fine-Tuning and Custom AI Models

- [ ] Prompting vs RAG vs fine-tuning: the decision · 2.5 h · written `m12/customize-decision`
- [ ] Dataset preparation for fine-tuning · 3 h · written `m12/datasets`
- [ ] Supervised fine-tuning, PEFT, LoRA and QLoRA · 3.5 h · written `m12/sft-peft-lora`
- [ ] A practical fine-tuning project on a 6 GB GPU · 5 h · written `m12/train-small`
- [ ] Evaluation, checkpoints and model merging · 2.5 h · written `m12/evaluation-checkpoints-merging`
- [ ] Quantisation and deployment · 2.5 h · written `m12/quantize-deploy`
- [ ] Hardware requirements and realistic cost · 2 h · written `m12/hardware-cost`
- [ ] Module review & interview preparation · 3 h · written `m12/interview`

### Module 19: Latest AI Trends and Emerging Technologies

- [ ] How to judge AI news: production, emerging, research or hype · 2 h · written `m19/evaluating-ai-news`
- [ ] Reasoning models and test-time compute · 2.5 h · written `m19/reasoning-test-time-compute`
- [ ] Multimodal LLMs, voice and real-time AI, and video generation · 2.5 h · written `m19/multimodal-voice-video`
- [ ] AI coding agents, autonomous coding and computer-use agents · 2.5 h · written `m19/coding-agents-computer-use`
- [ ] Agent protocols, multi-agent orchestration and context engineering · 2.5 h · written `m19/protocols-context-engineering`
- [ ] Long-context models, small language models, open-weight and on-device AI · 2.5 h · written `m19/long-context-small-local`
- [ ] Efficient inference: quantisation, speculative decoding and mixture of experts · 2.5 h · written `m19/efficient-inference`
- [ ] World models, robotics, embodied and physical AI · 2 h · written `m19/world-models-physical-ai`
- [ ] AI-native software development, synthetic data, evaluation and observability · 2.5 h · written `m19/ai-native-synthetic-data`
- [ ] Emerging research · 2 h · written `m19/research-frontier`
- [ ] Module review & interview preparation · 3 h · written `m19/interview`

## Phase 9: Backfill: when a job or curiosity needs it (backfill: off the path until needed)

> Milestone: No milestone: pick up a lesson when a project or role needs it. Computer vision, the classical-ML algorithm zoo, the history of AI and researcher depth live here.

### Module 1: Introduction to Artificial Intelligence (part: 2 of 7 lessons)

- [ ] A short history of AI: why each wave started and stalled · 2 h · written `m01/history-of-ai`
- [ ] Module review & interview preparation · 3 h · written `m01/interview`

### Module 2: Mathematics for AI Engineers (part: 3 of 15 lessons)

- [ ] Eigenvalues and eigenvectors, intuitively · 2 h · written `m02/eigen-intuition`
- [ ] Expected value, correlation and causation · 2 h · written `m02/expected-value-correlation`
- [ ] Module review & interview preparation · 3 h · written `m02/interview`

### Module 3: Python for AI Engineering (part: 1 of 13 lessons)

- [ ] SciPy and scikit-learn: what each library is for · 2 h · written `m03/scipy-sklearn-map`

### Module 4: Data Engineering and Data Preparation for AI (part: 7 of 9 lessons)

- [ ] What data engineering is: kinds of data and how it is collected · 2 h · written `m04/data-kinds-collection`
- [ ] Cleaning: missing values, duplicates and outliers · 2.5 h · written `m04/cleaning`
- [ ] Exploratory data analysis and visualisation · 2.5 h · written `m04/eda`
- [ ] Feature engineering and feature selection · 2.5 h · written `m04/feature-engineering-selection`
- [ ] Data pipelines and data quality · 2.5 h · written `m04/pipelines-quality`
- [ ] From raw data to model-ready data: a complete worked example · 3 h · written `m04/raw-to-model-ready`
- [ ] Module review & interview preparation · 3 h · written `m04/interview`

### Module 5: Machine Learning Fundamentals (part: 9 of 18 lessons)

- [ ] Decision trees · 3 h · written `m05/decision-trees`
- [ ] Random forests and ensembles · 2.5 h · written `m05/random-forests`
- [ ] Support vector machines · 2.5 h · written `m05/svm`
- [ ] K-nearest neighbours · 2 h · written `m05/knn`
- [ ] Naive Bayes · 2 h · written `m05/naive-bayes`
- [ ] K-means clustering · 2.5 h · written `m05/kmeans`
- [ ] Gradient boosting, XGBoost and LightGBM · 3 h · written `m05/gradient-boosting`
- [ ] Hyperparameter tuning · 2 h · written `m05/hyperparameter-tuning`
- [ ] Module review & interview preparation · 3 h · written `m05/interview`

### Module 6: Deep Learning and Neural Networks (part: 5 of 12 lessons)

- [ ] Vanishing and exploding gradients, and initialisation · 2.5 h · written `m06/training-problems`
- [ ] Regularisation, dropout and batch normalisation · 2.5 h · written `m06/regularization-dropout-batchnorm`
- [ ] Build, train and diagnose a network on a real dataset · 3 h · written `m06/first-network-project`
- [ ] TensorFlow and Keras: reading the code you will meet · 2 h · written `m06/keras-tensorflow`
- [ ] Module review & interview preparation · 3 h · written `m06/interview`

### Module 7: Computer Vision

- [ ] How computers see: pixels, channels and image dimensions · 2 h · written `m07/images-as-numbers`
- [ ] Image preprocessing and augmentation · 2 h · written `m07/preprocessing-augmentation`
- [ ] Convolution, filters and kernels · 3 h · written `m07/convolution-kernels`
- [ ] CNNs: feature maps, pooling and architecture · 3 h · written `m07/cnn-architecture`
- [ ] Image classification and transfer learning · 3 h · written `m07/transfer-learning`
- [ ] Object detection and YOLO fundamentals · 3 h · written `m07/object-detection-yolo`
- [ ] Image segmentation · 2 h · written `m07/segmentation`
- [ ] Vision Transformers and image embeddings · 2.5 h · written `m07/vision-transformers-embeddings`
- [ ] OpenCV in practice · 2 h · written `m07/opencv-practice`
- [ ] Projects: classifier, detector, face-recognition concepts and similarity search · 4 h · written `m07/vision-projects`
- [ ] Module review & interview preparation · 3 h · written `m07/interview`

### Module 8: Natural Language Processing (part: 7 of 10 lessons)

- [ ] Why language is difficult for computers · 2 h · written `m08/why-language-hard`
- [ ] Semantic similarity · 2 h · written `m08/semantic-similarity`
- [ ] Sequence models: RNN, LSTM and GRU · 3 h · written `m08/sequence-models`
- [ ] The attention mechanism · 3 h · written `m08/attention-mechanism`
- [ ] From traditional NLP to modern LLMs · 2 h · written `m08/nlp-to-llm`
- [ ] Project: sentiment analysis and text classification · 3.5 h · written `m08/sentiment-project`
- [ ] Module review & interview preparation · 3 h · written `m08/interview`

### Module 10: Generative AI Engineering (part: 2 of 12 lessons)

- [ ] Diffusion models and Stable Diffusion fundamentals · 3 h · written `m10/diffusion-images`
- [ ] Audio and video generation · 2 h · written `m10/audio-video-generation`

### Module 21: Advanced AI Engineering and Research

- [ ] What an application engineer needs and what a researcher needs · 2 h · written `m21/essential-vs-research`
- [ ] GPU architecture and CUDA fundamentals · 3 h · written `m21/gpu-architecture-cuda`
- [ ] Distributed training: data, tensor and pipeline parallelism · 3.5 h · written `m21/distributed-training`
- [ ] Training optimisation and GPU memory management · 3 h · written `m21/training-optimization`
- [ ] Inference optimisation: continuous batching, the KV cache and serving many users · 3.5 h · written `m21/inference-serving`
- [ ] Model compression, distillation, sparsity and mixture of experts · 3 h · written `m21/compression-moe`
- [ ] Advanced multimodal systems and foundation-model architectures · 3 h · written `m21/advanced-multimodal`
- [ ] Reading and reproducing research papers · 3 h · written `m21/reading-papers`
- [ ] Building custom models and architecture trade-offs · 3 h · written `m21/custom-models-tradeoffs`
- [ ] Module review & interview preparation · 3 h · written `m21/interview`

