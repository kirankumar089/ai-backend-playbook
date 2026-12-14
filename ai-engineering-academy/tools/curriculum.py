"""
Master curriculum for the AI Engineering Academy  -  the ONE place that defines the course shape.

Everything else is generated from this file by tools/build.py:
  assets/js/curriculum.js   (sidebar, dashboard, pager, progress tracking)
  <module>/index.html       (module landing pages)
  ROADMAP.md, PROGRESS.md, CONCEPT_DEPENDENCIES.md, PROJECT_TRACKER.md, INTERVIEW_TRACKER.md

A lesson counts as "ready" automatically when its source file exists; nothing here needs a status flag.
Module numbers (m00..m21) follow the original brief (m00 is the one addition) and never change.
PATH is the recommended order (build-first: use LLMs early, look inside them later) and differs from the numbering.
"""

COURSE = {
    "name": "AI Engineering Academy",
    "mark": "AI",
    "tagline": "From mathematics and Python to LLMs, agents and production AI systems.",
}

PROJECT = {
    "name": "Meridian",
    "tagline": "An enterprise knowledge and automation assistant: it answers questions from company documents, "
               "and, with human approval, takes actions in company systems.",
}

# THE BUILD-FIRST PATH
# ---------------------------------------------------------------------------------------------------------------------
# The learner chose to reach a working LLM application early and to backfill theory afterwards ("use it first, look
# inside it later"). PATH is the one ordered list of what to study: (phase id, module id, which lessons, why here).
#   which lessons:  "*"      every lesson of the module not yet placed and not flagged later=True
#                   [slugs]  exactly these (the token "interview" is the module review)
#                   "later"  every lesson of the module flagged later=True (and the review, if review_later)
# Every lesson must appear exactly once, and tools/build.py checks this. A module can appear in several phases.
# Phases 1-5 are the BUILD-FIRST CORE: a RAG service with tools, an agent, MCP and an evaluation suite.
PATH = [
    ("p1", "m01", ["what-is-ai", "ai-ml-dl-landscape", "limitations"], "The vocabulary and the failure modes every later lesson uses. Lesson 1 is already written. The two lessons that restate training and data vocabulary move to phase 7, right before machine learning, where they are used."),
    ("p1", "m00", "*", "Placed after the first AI ideas on purpose: the memory arithmetic needs the idea of a parameter. Must come before any package install or GPU work."),
    ("p1", "m03", "*", "The Python and NumPy/Pandas you need before any model code. (The SciPy/scikit-learn tour is backfill.)"),
    ("p2", "m09", ["language-models", "tokenization-bpe", "gpt-conceptual", "inference-sampling", "quantization", "open-vs-proprietary"],
     "Only the half of Module 9 you need to USE an LLM well: what a token is and costs, what a context window is, what temperature does, and what 'fits in 6 GB' means. These lessons must be written without needing attention or neural-network knowledge. The half that looks inside comes later, in phase 7."),
    ("p2", "m10", "*", "Your first LLM application: prompts, structured output, tool calling, a hosted API and a local model."),
    ("p3", "m02", ["scalars-vectors-matrices", "dot-product-matmul", "transpose-shape-errors"], "Just the vectors: an embedding is a vector, and similarity is a dot product. The calculus and statistics wait."),
    ("p3", "m08", ["text-preprocessing", "bow-tfidf-ngrams"], "Hybrid search and RAG failure analysis need keyword retrieval (TF-IDF, BM25). Word embeddings wait until phase 7."),
    ("p3", "m11", "*", "Retrieval-augmented generation: the most common production LLM architecture."),
    ("p3", "m16", "*", "Where your Java and FastAPI experience pays off: streaming, state, retries, cost, tenants."),
    ("p4", "m13", "*", "An agent is an LLM application plus a loop, so it comes after the application and the service."),
    ("p4", "m14", "*", "Standardise the tools you built for the agent."),
    ("p5", "m02", ["descriptive-statistics", "probability-bayes", "distributions-sampling", "hypothesis-testing"], "The statistics you need to compare two prompts or two models honestly."),
    ("p5", "m04", ["splits-leakage"], "Honest evaluation sets, and data leakage."),
    ("p5", "m05", ["evaluation-metrics"], "Precision, recall, F1, ROC and AUC, taught here because evaluating an LLM system needs them. It must be written to need only Lesson 1, not the earlier machine-learning lessons."),
    ("p5", "m18", "*", "Evaluation, red-teaming and prompt injection against the service and agent you built."),
    ("p6", "m17", ["mlops-why", "monitoring-drift", "docker-for-ai", "cicd-for-ml", "llmops", "cloud-deployment"], "Containers, CI, monitoring and cost: deploy Meridian. The lessons about training pipelines, experiment tracking and GPU clusters wait for phase 8, when you have trained something."),
    ("p6", "m20", "*", "Claude Code and Codex are agent systems with tools, hooks and subagents, so their architecture makes sense now that you have built one. Researched from official documentation on the day it is written."),
    ("p6", "m15", "*", "After you have built agents and RAG by hand: frameworks are easy to judge once you know what they automate."),
    ("p7", "m01", ["data-vocabulary", "how-systems-learn"], "Datasets, features, labels, parameters and how training works, now that you have used a trained model and are about to build one."),
    ("p7", "m02", "*", "Now the calculus and information theory, with a reason: you have used a trained model and want to know how one is trained."),
    ("p7", "m04", "*", "Encoding and scaling, for tabular models."),
    ("p7", "m05", "*", "How a machine learns, from first principles: loss, optimisation, generalisation, linear and logistic regression, PCA, and the vocabulary of reinforcement learning."),
    ("p7", "m06", "*", "Neural networks by hand, then in PyTorch on your GPU."),
    ("p7", "m08", "*", "Word embeddings: the step from TF-IDF to the vectors you already used in RAG."),
    ("p7", "m09", "*", "The half of Module 9 that looks inside: embeddings, attention, the transformer, pretraining, RLHF, the KV cache. You have used the thing; now see how it works."),
    ("p8", "m17", ["experiments-versioning", "pipelines-serving", "kubernetes-gpu", "notebook-to-production", "interview"], "The training half of MLOps, and the capstone 'notebook to production' lesson. It needs a training loop you have written (phase 7)."),
    ("p8", "m12", "*", "Fine-tuning is the last resort after prompting and RAG, and you can now measure whether it helped (phase 5)."),
    ("p8", "m19", "*", "A living module, researched from primary sources on the day you reach it, never written from memory."),
    ("p9", "m01", "later", "Optional history of the field, and the Module 1 review."),
    ("p9", "m02", "later", "Eigenvectors, expected value and correlation: useful, not blocking."),
    ("p9", "m03", "later", "SciPy and scikit-learn tour."),
    ("p9", "m04", "later", "Data engineering beyond what the path needs."),
    ("p9", "m05", "later", "The classical algorithm zoo (trees, forests, SVM, k-NN, Naive Bayes, k-means, boosting) and hyperparameter tuning. Essential for a tabular-ML role; not needed to build LLM applications."),
    ("p9", "m06", "later", "Training pathologies, regularisation, a full training project, TensorFlow/Keras."),
    ("p9", "m07", "*", "Computer vision. Pick it up when a project needs images."),
    ("p9", "m08", "later", "Sequence models, attention history, the NLP-to-LLM story, a sentiment project."),
    ("p9", "m10", "later", "Image diffusion and audio/video generation."),
    ("p9", "m21", "*", "Researcher and infrastructure depth. Skip unless your role needs it."),
]

# Lesson-level requirements that cross a module boundary. tools/build.py fails if one is not satisfied by PATH order.
LESSON_REQUIRES = {
    "m10/hugging-face-ollama": ["m09/quantization", "m00/memory-arithmetic"],
    "m09/quantization": ["m00/memory-arithmetic"],
    "m05/what-is-ml": ["m01/how-systems-learn"],
    "m17/experiments-versioning": ["m06/pytorch-training-loop"],
    "m17/pipelines-serving": ["m06/pytorch-training-loop"],
    "m11/embeddings": ["m02/dot-product-matmul"],
    "m11/similarity-search": ["m02/dot-product-matmul"],
    "m11/hybrid-metadata": ["m08/bow-tfidf-ngrams"],
    "m02/hypothesis-testing": ["m02/descriptive-statistics", "m02/distributions-sampling"],
    "m02/distributions-sampling": ["m02/probability-bayes"],
    "m18/model-llm-evaluation": ["m05/evaluation-metrics", "m04/splits-leakage"],
    "m18/llm-as-judge": ["m02/hypothesis-testing"],
    "m05/loss-optimization": ["m02/gradient-descent"],
    "m05/logistic-regression": ["m05/linear-regression"],
    "m06/loss-backprop": ["m02/chain-rule"],
    "m06/optimizers": ["m02/gradient-descent"],
    "m08/word-embeddings": ["m06/layers-forward-propagation"],
    "m09/embeddings-positional": ["m08/word-embeddings"],
    "m09/attention-qkv": ["m02/dot-product-matmul", "m06/layers-forward-propagation"],
    "m09/pretraining-sft": ["m06/optimizers"],
    "m09/rlhf-dpo": ["m05/reinforcement-learning", "m02/information-theory"],
    "m09/gpu-memory-kv-cache": ["m09/attention-qkv", "m00/memory-arithmetic"],
    "m12/sft-peft-lora": ["m06/pytorch-training-loop", "m09/pretraining-sft"],
}

PHASES = [
    dict(id="p1", name="Foundations: a working workstation",
         milestone="A reproducible Python project on your laptop that loads Meridian's ticket data, cleans and summarises it with Pandas and NumPy, and a one-page note of what a model can and cannot do for Meridian.",
         blurb="The vocabulary of AI, a working environment and an honest picture of your GPU, and the Python data stack."),
    dict(id="p2", name="Your first LLM application",
         milestone="A chatbot over a hosted API and a local model, returning validated JSON and calling a typed tool, and you can say what a token is and what a request costs.",
         blurb="Just enough about how language models work to use them well, then prompting, structured output, tool calling and local models."),
    dict(id="p3", name="Knowledge systems and a real service",
         milestone="A PDF question-answering service in FastAPI that cites its sources, streams its answers, respects a token budget, and whose retrieval quality you have measured rather than assumed.",
         blurb="Vectors, keyword and semantic retrieval, RAG, and the backend that serves it."),
    dict(id="p4", name="Agents and MCP",
         milestone="An agent with tools, memory and a human-approval step, exposed through your own MCP server, whose failures you can debug from its trace.",
         blurb="Agents, then the Model Context Protocol to standardise their tools."),
    dict(id="p5", name="Evaluate and secure",
         milestone="An evaluation suite that catches a deliberate regression, and a prompt-injection test that fails before you fix it and passes after.",
         blurb="The statistics and metrics to measure an LLM system honestly, then attacks and defences."),
    dict(id="p6", name="Ship it and use the ecosystem",
         milestone="Meridian deployed with CI, monitoring and a cost budget; you can say what Claude Code, Codex and an agent framework each do, and have judged one framework by porting one component of Meridian.",
         blurb="Containers, CI and monitoring, the product ecosystem, and the frameworks that automate the plumbing."),
    dict(id="p7", name="Under the hood",
         milestone="Train a neural network in PyTorch on your own GPU, diagnose a failing run from its loss curve, and trace one prompt through a transformer on paper.",
         blurb="Calculus, how models learn, neural networks, and the transformer: the theory behind what you have been using."),
    dict(id="p8", name="Customise and keep up",
         milestone="A LoRA fine-tune on your 6 GB GPU compared honestly with a prompt-only baseline, and a sourced briefing on what changed in AI this quarter.",
         blurb="Change the model only after prompting and RAG have been measured; keep up with a field that moves monthly."),
    dict(id="p9", name="Backfill: when a job or curiosity needs it",
         milestone="No milestone: pick up a lesson when a project or role needs it. Computer vision, the classical-ML algorithm zoo, the history of AI and researcher depth live here.",
         blurb="Off the path, but still in the academy."),
]
BACKFILL_PHASE = "p9"
CORE_PHASES = ["p1", "p2", "p3", "p4", "p5"]          # the build-first core: a RAG service, an agent, MCP and an evaluation suite

# What an AI *engineer* must know versus what a researcher or infrastructure engineer goes deeper on.
# track: core = essential for an AI/GenAI engineer; working = understand well enough to choose and debug; depth = research or infrastructure specialism.
TRACKS = {"core": "Essential for an AI engineer", "working": "Working knowledge", "depth": "Researcher / infrastructure depth"}

ESSENTIAL_VS_RESEARCH = [
    ("Vectors, dot product, matrix shapes", "Essential: you meet them in every embedding and every shape error.", "Same, plus decompositions (SVD) and their numerical stability."),
    ("Eigenvalues and eigenvectors", "Intuition only: they explain PCA and why some directions matter.", "Derivations and use in analysing training dynamics."),
    ("Derivatives, chain rule, gradient descent", "Essential: it is what 'training' means. Do one backpropagation by hand.", "Second-order methods, convergence proofs, loss-landscape geometry."),
    ("Probability, Bayes, distributions", "Essential: softmax, sampling, evaluation and uncertainty all use it.", "Measure theory, variational inference, probabilistic models."),
    ("Entropy, cross-entropy, KL divergence", "Essential at the level of 'what the loss measures'.", "Derive losses and bounds; information-theoretic analyses."),
    ("Classical ML algorithms", "Know when a gradient-boosted tree beats a neural network on tabular data.", "Statistical learning theory, generalisation bounds."),
    ("Backpropagation and optimisers", "Essential: be able to read a training loop and diagnose a bad loss curve.", "Design new optimisers, schedules and normalisation schemes."),
    ("Convolutions and CNNs", "Working: use pretrained vision models and transfer learning.", "Architecture search, new vision backbones."),
    ("Self-attention and the transformer", "Essential: you will explain it in every interview and debug context-length problems.", "Variants (linear, sparse, state-space), scaling-law research."),
    ("Pretraining, SFT, RLHF, DPO", "Essential at the level of 'what each stage changes and costs'.", "Design data mixtures, reward models and alignment methods."),
    ("Prompting, structured output, tool calling", "Essential: the daily work of a GenAI engineer.", "Mostly not a research topic."),
    ("Embeddings, vector search, RAG", "Essential: the most common production LLM architecture.", "Representation learning; new retrieval architectures."),
    ("Agents, MCP, orchestration", "Essential: the fastest-growing application layer.", "Planning, long-horizon reasoning, agent training."),
    ("Evaluation and security", "Essential and under-taught: it separates demos from products.", "Benchmarks, interpretability, adversarial robustness research."),
    ("Fine-tuning with LoRA/QLoRA", "Working: know when it helps and run one on a single GPU.", "Full-scale fine-tuning and training-recipe research."),
    ("Distributed training, CUDA kernels", "Awareness: know that they exist and what they cost.", "The core of infrastructure and research-engineering work."),
]

ROLES = [
    ("Machine Learning Engineer", "Builds, trains and ships models, mostly on structured or domain-specific data.", "Statistics, classical ML, PyTorch or scikit-learn, feature pipelines, MLOps.", "Junior ML engineer, then senior, then staff or ML platform lead."),
    ("AI Engineer", "Builds products on top of existing models: APIs, retrieval, evaluation, integration into real systems.", "Strong backend skills, LLM APIs, RAG, evaluation, cost and latency management.", "AI engineer, senior AI engineer, then AI architect or tech lead."),
    ("GenAI Engineer", "An AI engineer focused on generative models: text, image, audio and multimodal applications.", "Everything in AI Engineer, plus prompt design, diffusion and speech models, content safety.", "GenAI engineer, then lead for a product area."),
    ("LLM Engineer", "Works closer to the model: fine-tuning, serving, quantisation, inference performance.", "Transformers in depth, PEFT/LoRA, vLLM-style serving, GPU memory, evaluation.", "LLM engineer, then LLM platform or applied-research lead."),
    ("AI Research Engineer", "Implements and scales research ideas; trains models and runs experiments.", "Deep PyTorch, distributed training, reading and reproducing papers, strong mathematics.", "Research engineer, then research scientist or research lead."),
    ("AI Infrastructure Engineer", "Runs the GPU fleet, training and serving platforms, and their cost.", "Kubernetes, CUDA basics, networking, scheduling, observability, capacity planning.", "Infrastructure engineer, then platform architect."),
    ("Agentic AI Engineer", "Builds systems where models plan and act through tools, with oversight and safety.", "AI Engineer skills plus agent design, MCP, state and checkpointing, sandboxing, agent evaluation.", "Agentic AI engineer, then agent-platform architect."),
]

MANDATORY_DIAGRAMS = [
    ("A", "Traditional programming vs machine learning", "m01/what-is-ai"),
    ("B", "Complete machine learning training lifecycle", "m05/what-is-ml"),
    ("C", "Neural network forward propagation and backpropagation", "m06/loss-backprop"),
    ("D", "Transformer architecture", "m09/transformer-architecture"),
    ("E", "How a prompt travels through an LLM", "m09/prompt-journey"),
    ("F", "Complete RAG architecture", "m11/rag-architecture"),
    ("G", "AI agent decision-making and tool-execution loop", "m13/agent-loop"),
    ("H", "Multi-agent communication architecture", "m13/multi-agent"),
    ("I", "MCP client-server communication", "m14/mcp-architecture"),
    ("J", "Complete AI application production architecture", "m17/notebook-to-production"),
]

# Gaps in the original brief that later lessons depend on, and where the academy fills them.
MISSING_PREREQS = [
    ("Information theory: entropy, cross-entropy, KL divergence", "Every classification loss, LLM perplexity and the RLHF/DPO penalty term use it.", "m02/information-theory"),
    ("Number formats and memory arithmetic (fp32, fp16, bf16, int8)", "You cannot reason about VRAM, quantisation or 'will this model fit?' without it.", "m00/memory-arithmetic"),
    ("Git, Jupyter, reproducible environments", "Experiments that cannot be rerun are not evidence.", "m00/python-environment"),
    ("Dimensionality reduction (PCA) and visualising embeddings", "Used as a black box (with one paragraph of explanation) when you first plot embeddings in phase 3; taught properly in phase 6.", "m05/hierarchical-pca"),
    ("Reinforcement learning basics (policy, reward)", "RLHF and agent training borrow its vocabulary.", "m05/reinforcement-learning"),
    ("Classical information retrieval (TF-IDF, BM25)", "Hybrid search and RAG failure analysis depend on it.", "m08/bow-tfidf-ngrams"),
    ("Confidence intervals and A/B testing", "Comparing two models or prompts without them is guesswork.", "m02/hypothesis-testing"),
    ("Cost, latency and token economics", "A feature that is correct but unaffordable is not shippable.", "m16/routing-cost"),
    ("Basic graph concepts", "Graph RAG and agent workflows (LangGraph) are graphs.", "m11/advanced-rag"),
]

# The one evolving project: 18 stages: (number, name, module, phase in which it is built, what you build).
# Numbers are fixed. On the build-first path stages 2 to 5 (the classical and neural models) are built in phase 7, after the application stages.
PROJECT_STAGES = [
    (1, "Python data processing", "m03", "p1", "Load, clean and summarise a support-ticket dataset with Python, NumPy and Pandas."),
    (2, "A prediction model", "m05", "p7", "Predict how long a ticket will take to resolve, and measure how wrong the model is."),
    (3, "A classification system", "m05", "p7", "Route each ticket to the right team, and choose the metric that matches the cost of a mistake."),
    (4, "A neural network", "m06", "p7", "Replace the classifier with a small PyTorch network, and learn when that is not an improvement."),
    (5, "An NLP application", "m08", "p7", "Classify tickets from their text with TF-IDF, then with embeddings."),
    (6, "An LLM chatbot", "m10", "p2", "A chatbot over a hosted API and a local model, with prompts you can version."),
    (7, "Embeddings and semantic search", "m11", "p3", "Find the knowledge-base article most similar in meaning to a question."),
    (8, "Document-based RAG", "m11", "p3", "Answer questions from uploaded PDFs, with citations and measured retrieval quality."),
    (9, "FastAPI integration", "m16", "p3", "Serve it as a streaming API with authentication, rate limits and cost tracking."),
    (10, "Conversation memory", "m16", "p3", "Hold multi-turn conversations without overflowing the context window."),
    (11, "Tool calling", "m10", "p2", "Let the model look up a ticket, query a database and draft a reply through typed tools."),
    (12, "AI agents", "m13", "p4", "A loop that plans, calls tools, observes and stops, with a human approval gate."),
    (13, "MCP integrations", "m14", "p4", "Move the tools behind an MCP server any compatible client can use."),
    (14, "Multi-agent workflows", "m13", "p4", "A supervisor that delegates research, drafting and review to specialist agents."),
    (15, "Evaluation and observability", "m18", "p5", "A regression suite, traces for every run, and red-team tests for prompt injection."),
    (16, "Docker deployment", "m17", "p6", "Containerise the services and run them reproducibly."),
    (17, "Cloud deployment", "m17", "p6", "Deploy to a cloud environment with secrets, scaling and a rollback path."),
    (18, "Production monitoring and optimisation", "m17", "p6", "Dashboards, drift checks, cost and latency budgets, and a runbook."),
]

# Tracking-file tables that are hand-curated rather than derived.
INTERVIEW_AREAS = [
    "AI fundamentals", "Mathematics", "Machine learning", "Deep learning", "NLP", "Transformers and LLMs", "RAG",
    "Agentic AI", "Python coding", "AI system design", "Production troubleshooting", "AI architecture decisions", "Project discussion",
]

CHAINS = [
    ("Prompt to answer", "Tokens → embeddings → attention → transformer blocks → next-token probabilities → sampling → text"),
    ("Learning", "Data → loss function → gradient → gradient descent → backpropagation → training loop → evaluation"),
    ("Knowledge systems", "Embeddings → similarity → vector index → retrieval → context construction → grounded generation → evaluation"),
    ("Agents", "Function calling → tool loop → memory and state → planning → multi-agent coordination → safety and evaluation"),
    ("Production", "API → streaming → state → caching → evaluation → deployment → monitoring → cost control"),
    ("Hardware", "Bytes and number formats → VRAM budget → quantisation → KV cache → serving → cost"),
]

README_RUN = """Module 1 needs only Python 3.9 or newer and no packages. From Module 0 on, the course uses **Python 3.13** in a virtual environment (Module 0 walks you through it, and says why 3.13 and not the newest Python).

```bash
# from the academy folder, with your virtual environment activated
python -m pip install -r requirements/phase1.txt      # NumPy, pandas, Matplotlib, seaborn, httpx, JupyterLab, pytest, mypy
python -m pip install -r requirements/phase2.txt      # (from the LLM lessons on) adds pydantic, tokenizers, safetensors and the anthropic and openai client libraries
python -m pip install -r requirements/phase2-torch.txt  # only for the Hugging Face lesson: adds the CPU build of PyTorch and Transformers
python -m pip install -r requirements/phase3.txt      # (from the RAG and backend lessons on) adds FastAPI, uvicorn, pypdf, FAISS, scikit-learn, SciPy, NLTK and friends
python -m pip install -r requirements/phase4.txt      # (from the agent and MCP lessons on) adds the MCP SDK, the A2A SDK and LangGraph
cd examples/m01
python rule_vs_learned.py                            # Module 1, lesson 1
```

From the LLM lessons on, **nothing needs an API key, a network connection or a GPU**: the examples talk to small stand-ins in `examples/offline_llm/` (a toy language model, a scripted chat model, and a local server that answers in the same request format as real providers). The real client libraries are installed so that you write real client code; where a real provider would answer, the lesson says so and marks that code "Not run here". Each lesson names the file to run. Run example scripts **from their own folder** (`cd examples/m03`), as the lessons do. Outside an activated environment, on Windows use `py` instead of `python`.

Every output a lesson quotes is stored beside the script in `examples/<module>/out/`, together with the Python and package versions it came from, and `python tools/capture.py --check` re-runs them all and fails if one changed. The author's machine is a Mac, so **no quoted output comes from your Windows laptop or your GPU**; where a lesson depends on them it says "not tested". Timings differ on every machine: the *shape* of the result and the *reasons* are what matter."""


def L(slug, title, covers, h=2.0, later=False):
    """One lesson: file slug, title, what it covers from the brief, estimated study hours (reading + hands-on).
    later=True defers the lesson off the build-first path (it stays in the academy, and is done when a job or curiosity needs it)."""
    return dict(slug=slug, title=title, covers=covers, hours=h, later=later)


MODULES = [
    dict(
        id="m00", num=0, slug="00-setup", color="slate", needs=["m01"], track="core", review=False,
        title="Workstation, Hardware & Local AI Setup", short="Setup",
        summary="A reproducible Python environment, and an honest picture of what a laptop with an RTX 4050 and 6 GB of VRAM can and cannot do, before you plan a single experiment.",
        outcomes=["Create, activate and recreate a Python environment, and keep experiments in Git",
                  "Work out in minutes whether a model will fit in 6 GB of VRAM",
                  "Run a computation on the CPU and the GPU and explain the difference you measure"],
        stage=("Stage 0: The workbench", "A Git repository, a virtual environment, and a script that proves your GPU is usable. Nothing about Meridian yet, but every later stage depends on this being reproducible."),
        lessons=[
            L("python-environment", "Python, virtual environments, Jupyter and Git on Windows 11", "Virtual environments; package management; reproducible experiments", 2.0),
            L("hardware-reality", "CPU vs GPU, CUDA and VRAM: what your RTX 4050 laptop can and cannot do", "CPU vs GPU; GPU architecture fundamentals; CUDA; VRAM; realistic hardware expectations", 2.5),
            L("memory-arithmetic", "Bytes, number formats and the arithmetic of model size", "Number formats; model memory; why 6 GB is a hard limit", 2.0),
            L("gpu-check", "PyTorch with CUDA, and watching the GPU work", "PyTorch GPU support; CUDA vs CPU execution; GPU utilisation monitoring", 2.0),
        ]),
    dict(
        id="m01", num=1, slug="01-ai-fundamentals", color="blue", needs=[], track="core", review_later=True,
        title="Introduction to Artificial Intelligence", short="AI Fundamentals",
        summary="What AI is, why it exists, and how building it differs from the software you already write: rules you write by hand versus rules a program finds in data.",
        outcomes=["Explain, with an example, what problem AI solves that ordinary code does not",
                  "Distinguish AI, machine learning and deep learning, and predictive from generative AI",
                  "Describe training and inference, and what a dataset, a feature, a label, a parameter and a hyperparameter are",
                  "Name the ways AI systems fail, and decide when not to use one"],
        stage=("Stage 0: The problem statement", "You define what Meridian must do, what a wrong answer costs, and which parts need AI at all. The first measured experiment: a hand-written rule against a learned one."),
        lessons=[
            L("what-is-ai", "What is AI, and how is it different from the software you already write?", "What is AI; why it was introduced; what problems it solves; traditional programming vs AI programming", 3.0),
            L("history-of-ai", "A short history of AI: why each wave started and stalled", "History and evolution of AI", 2.0, later=True),
            L("ai-ml-dl-landscape", "AI vs machine learning vs deep learning, narrow vs general, predictive vs generative", "AI vs ML vs DL; narrow vs general AI; predictive vs generative AI", 2.0),
            L("data-vocabulary", "Datasets, features, labels, models and parameters", "What is a model; datasets; features and labels; parameters and hyperparameters", 2.5),
            L("how-systems-learn", "Training, loss and inference: how an AI system learns", "What is training; what is inference; how an AI system learns", 3.0),
            L("limitations", "What AI cannot do: limits, failure modes and when not to use it", "Limitations of AI", 2.0),
        ]),
    dict(
        id="m03", num=3, slug="03-python-for-ai", color="green", needs=["m00", "m01"], track="core",
        title="Python for AI Engineering", short="Python",
        summary="The Python you need for AI work: the language features AI code leans on, and the NumPy, Pandas, Matplotlib, Seaborn, SciPy and scikit-learn stack, with a reason for each library.",
        outcomes=["Read and write idiomatic Python with type hints, generators, decorators and async code",
                  "Replace slow Python loops with NumPy vectorisation and know why it is faster",
                  "Load, clean, group and plot a real dataset with Pandas and Matplotlib",
                  "Say which of NumPy, Pandas, SciPy and scikit-learn a given task belongs to"],
        stage=("Stage 1: Python data processing", "Load Meridian's support-ticket dataset, clean it, summarise it and plot it. The first code in the project that touches real-shaped data."),
        lessons=[
            L("python-core-review", "Python fundamentals you must be fluent in", "Python fundamentals; functions and modules", 2.0),
            L("oop-dataclasses-typehints", "Classes, dataclasses and type hints for AI codebases", "Object-oriented programming; type hints", 2.0),
            L("iterators-generators-comprehensions", "Iterators, generators and comprehensions", "Iterators and generators; list comprehensions", 2.0),
            L("decorators-exceptions-files-json", "Decorators, exceptions, file handling and JSON", "Decorators; exception handling; file handling; JSON handling", 2.5),
            L("packaging-project-layout", "Dependencies, packaging and project layout", "Virtual environments; package management", 2.0),
            L("async-and-apis", "Async programming and calling HTTP APIs", "Async programming; working with APIs", 2.5),
            L("numpy-arrays", "NumPy I: arrays, shapes and vectorisation", "NumPy", 2.5),
            L("numpy-broadcasting", "NumPy II: broadcasting, indexing and linear-algebra operations", "NumPy", 2.5),
            L("pandas-basics", "Pandas I: Series, DataFrames and selection", "Pandas", 2.5),
            L("pandas-cleaning", "Pandas II: grouping, merging and cleaning", "Pandas; real datasets", 2.5),
            L("matplotlib-seaborn", "Matplotlib and Seaborn: seeing your data", "Matplotlib; Seaborn", 2.5),
            L("scipy-sklearn-map", "SciPy and scikit-learn: what each library is for", "SciPy; scikit-learn; how libraries fit an AI project", 2.0, later=True),
        ]),
    dict(
        id="m02", num=2, slug="02-mathematics", color="amber", needs=["m01", "m03"], track="working", review_later=True,
        title="Mathematics for AI Engineers", short="Mathematics",
        summary="Only the mathematics that AI uses: vectors and matrices, derivatives and the chain rule, probability and information theory. Each idea starts with an everyday example and ends with running code.",
        outcomes=["Predict the shape of a matrix product and fix shape errors on sight",
                  "Compute a gradient by hand and use it to run gradient descent",
                  "Apply Bayes' theorem and read a probability distribution",
                  "Explain what cross-entropy and KL divergence measure"],
        stage=("Stage 1b: Measuring things properly", "You compute summary statistics and distributions of Meridian's ticket data and decide which quantities are worth predicting."),
        lessons=[
            L("scalars-vectors-matrices", "Scalars, vectors, matrices and tensors: data as shapes", "Scalars; vectors; matrices; tensors; dimensions and shapes", 2.5),
            L("dot-product-matmul", "The dot product and matrix multiplication", "Dot product; matrix multiplication; matrix operations", 2.5),
            L("transpose-shape-errors", "Transpose, shapes and the errors you will meet", "Transpose; dimensions and shapes", 2.0),
            L("eigen-intuition", "Eigenvalues and eigenvectors, intuitively", "Eigenvalues and eigenvectors; why linear algebra matters in ML and DL", 2.0, later=True),
            L("functions-derivatives", "Functions, derivatives and slopes", "What is a function; variables; derivatives", 2.5),
            L("partial-derivatives-gradients", "Partial derivatives and gradients", "Partial derivatives; gradients", 2.5),
            L("chain-rule", "The chain rule", "Chain rule; why derivatives matter in training", 2.5),
            L("gradient-descent", "Gradient descent from scratch", "Gradient descent", 3.0),
            L("descriptive-statistics", "Mean, median, mode, variance and standard deviation", "Mean, median, mode; variance; standard deviation", 2.0),
            L("probability-bayes", "Probability, conditional probability and Bayes' theorem", "Probability; conditional probability; Bayes' theorem", 3.0),
            L("distributions-sampling", "Distributions, the normal distribution and sampling", "Probability distributions; normal distribution; sampling", 2.5),
            L("expected-value-correlation", "Expected value, correlation and causation", "Expected value; correlation vs causation", 2.0, later=True),
            L("hypothesis-testing", "Hypothesis testing, confidence intervals and A/B tests", "Hypothesis testing (plus confidence intervals, missing from the brief)", 2.5),
            L("information-theory", "Entropy, cross-entropy and KL divergence", "Information theory (missing from the brief; needed for losses, LLMs, RLHF)", 3.0),
        ]),
    dict(
        id="m04", num=4, slug="04-data-engineering", color="teal", needs=["m02", "m03"], track="core", review_later=True,
        title="Data Engineering and Data Preparation for AI", short="Data",
        summary="Why most AI projects are data projects: collecting, cleaning, exploring and splitting data without fooling yourself, and turning raw records into model-ready features.",
        outcomes=["Clean a messy dataset and justify every change you made",
                  "Split data so that your evaluation is honest, and recognise data leakage",
                  "Build a repeatable preprocessing pipeline from raw file to model input"],
        stage=("Stage 1c: Model-ready data", "Meridian's ticket data goes from a raw export to a clean, split, versioned dataset that every later model trains on."),
        lessons=[
            L("data-kinds-collection", "What data engineering is: kinds of data and how it is collected", "Data engineering; structured vs unstructured; numerical vs categorical; collection", 2.0, later=True),
            L("cleaning", "Cleaning: missing values, duplicates and outliers", "Data cleaning; missing values; duplicates; outlier detection", 2.5, later=True),
            L("eda", "Exploratory data analysis and visualisation", "EDA; visualisation", 2.5, later=True),
            L("encoding-scaling", "Encoding, normalisation and standardisation", "Preprocessing; encoding; normalisation; standardisation", 2.5),
            L("feature-engineering-selection", "Feature engineering and feature selection", "Feature engineering; feature selection", 2.5, later=True),
            L("splits-leakage", "Training, validation and test sets, and data leakage", "Train/validation/test datasets; data leakage", 2.5),
            L("pipelines-quality", "Data pipelines and data quality", "Data pipelines; data quality", 2.5, later=True),
            L("raw-to-model-ready", "From raw data to model-ready data: a complete worked example", "The complete process on a real dataset", 3.0, later=True),
        ]),
    dict(
        id="m05", num=5, slug="05-machine-learning", color="violet", needs=["m02", "m04"], track="core", review_later=True,
        title="Machine Learning Fundamentals", short="Machine Learning",
        summary="How a machine learns, from first principles: loss, optimisation, generalisation, evaluation, and the classical algorithms that still win on tabular data.",
        outcomes=["Explain how a model's parameters are found, and why a model that fits the training data can still be useless",
                  "Choose and justify an evaluation metric from the cost of each kind of error",
                  "Implement linear regression, logistic regression and k-means from scratch before using scikit-learn",
                  "Pick between a linear model, a tree ensemble and a neural network for a tabular problem"],
        stage=("Stages 2 and 3: Predict and classify", "Meridian gets its first learned components: a regression model for resolution time and a classifier that routes tickets, evaluated against a plain baseline."),
        lessons=[
            L("what-is-ml", "What machine learning is: learning a function from data", "What is ML; how a machine learns; traditional programming vs ML; the training lifecycle (diagram B)", 2.5),
            L("learning-paradigms", "Supervised, unsupervised, semi-supervised, self-supervised and reinforcement learning", "The learning paradigms", 2.0),
            L("loss-optimization", "Loss functions, cost functions and optimisation", "Loss functions; cost functions; optimisation; gradient descent", 2.5),
            L("linear-regression", "Linear regression", "Linear regression; regression", 3.0),
            L("overfitting-bias-variance", "Overfitting, underfitting, bias, variance and regularisation", "Overfitting and underfitting; bias and variance; regularisation", 3.0),
            L("evaluation-metrics", "Evaluating models: cross-validation, precision, recall, F1, ROC and AUC", "Training and testing; cross-validation; accuracy, precision, recall, F1; confusion matrix; ROC and AUC", 3.0),
            L("logistic-regression", "Logistic regression", "Logistic regression; classification", 3.0),
            L("decision-trees", "Decision trees", "Decision trees", 3.0, later=True),
            L("random-forests", "Random forests and ensembles", "Random forest", 2.5, later=True),
            L("svm", "Support vector machines", "Support vector machines", 2.5, later=True),
            L("knn", "K-nearest neighbours", "K-nearest neighbours", 2.0, later=True),
            L("naive-bayes", "Naive Bayes", "Naive Bayes", 2.0, later=True),
            L("kmeans", "K-means clustering", "K-means; clustering", 2.5, later=True),
            L("hierarchical-pca", "Hierarchical clustering and PCA", "Hierarchical clustering; dimensionality reduction (PCA, missing from the brief)", 2.5),
            L("gradient-boosting", "Gradient boosting, XGBoost and LightGBM", "Gradient boosting; XGBoost; LightGBM", 3.0, later=True),
            L("hyperparameter-tuning", "Hyperparameter tuning", "Hyperparameter tuning", 2.0, later=True),
            L("reinforcement-learning", "Reinforcement learning basics", "Reinforcement learning (the vocabulary RLHF borrows)", 2.5),
        ]),
    dict(
        id="m06", num=6, slug="06-deep-learning", color="pink", needs=["m05"], track="core", review_later=True,
        title="Deep Learning and Neural Networks", short="Deep Learning",
        summary="Neurons, layers, backpropagation and optimisers, built by hand first and then in PyTorch, with attention to why training fails and how to see it.",
        outcomes=["Compute a forward and backward pass through a small network by hand",
                  "Write a PyTorch training loop and explain each line",
                  "Diagnose exploding loss, vanishing gradients and overfitting from a training curve",
                  "Train on your GPU and recognise an out-of-memory error before it happens"],
        stage=("Stage 4: A neural network", "Meridian's ticket classifier becomes a small PyTorch network. You compare it with the classical model and learn why the simpler one sometimes wins."),
        lessons=[
            L("why-deep-learning", "Why deep learning, and how it differs from classical machine learning", "What is deep learning; why we need it; ML vs DL", 2.0),
            L("neuron-perceptron", "Artificial neurons and the perceptron", "Artificial neurons; biological analogy; perceptron", 2.5),
            L("layers-forward-propagation", "Layers, weights, biases, activations and forward propagation", "Neural networks; input, hidden and output layers; weights and biases; activation functions; forward propagation", 3.0),
            L("loss-backprop", "Loss functions and backpropagation by hand (diagram C)", "Loss functions; backpropagation", 3.5),
            L("optimizers", "Optimisers, learning rate, batches and epochs", "Gradient descent; optimisers; learning rate; epochs and batches; batch size", 3.0),
            L("pytorch-training-loop", "PyTorch: tensors, autograd and the training loop", "PyTorch", 3.0),
            L("training-problems", "Vanishing and exploding gradients, and initialisation", "Vanishing and exploding gradients; model initialisation", 2.5, later=True),
            L("regularization-dropout-batchnorm", "Regularisation, dropout and batch normalisation", "Regularisation; dropout; batch normalisation", 2.5, later=True),
            L("first-network-project", "Build, train and diagnose a network on a real dataset", "Practical deep learning", 3.0, later=True),
            L("keras-tensorflow", "TensorFlow and Keras: reading the code you will meet", "TensorFlow; Keras", 2.0, later=True),
            L("pytorch-on-gpu", "Training on your RTX 4050: devices, batch size and out-of-memory errors", "PyTorch GPU support; VRAM", 2.5),
        ]),
    dict(
        id="m07", num=7, slug="07-computer-vision", color="red", needs=["m06"], track="working",
        title="Computer Vision", short="Vision",
        summary="How a computer reads an image: pixels, convolutions, CNNs, transfer learning and detection, and how image models connect to the multimodal systems that follow.",
        outcomes=["Explain what a convolution computes and why it suits images",
                  "Fine-tune a pretrained image classifier on a small dataset",
                  "Describe how object detection and segmentation differ from classification",
                  "Build an image-similarity search from image embeddings"],
        stage=("Supporting stage: images", "No new Meridian stage. You apply image embeddings to screenshot attachments on tickets, which previews the embeddings idea used for text later."),
        lessons=[
            L("images-as-numbers", "How computers see: pixels, channels and image dimensions", "Pixels; channels; image dimensions", 2.0),
            L("preprocessing-augmentation", "Image preprocessing and augmentation", "Image preprocessing", 2.0),
            L("convolution-kernels", "Convolution, filters and kernels", "Convolution operations; filters and kernels", 3.0),
            L("cnn-architecture", "CNNs: feature maps, pooling and architecture", "CNN; pooling; feature maps", 3.0),
            L("transfer-learning", "Image classification and transfer learning", "Image classification; transfer learning", 3.0),
            L("object-detection-yolo", "Object detection and YOLO fundamentals", "Object detection; YOLO", 3.0),
            L("segmentation", "Image segmentation", "Image segmentation", 2.0),
            L("vision-transformers-embeddings", "Vision Transformers and image embeddings", "Vision Transformers; image embeddings", 2.5),
            L("opencv-practice", "OpenCV in practice", "OpenCV", 2.0),
            L("vision-projects", "Projects: classifier, detector, face-recognition concepts and similarity search", "Image classifier; object detection system; face recognition concepts; image similarity search", 4.0),
        ]),
    dict(
        id="m08", num=8, slug="08-natural-language-processing", color="blue", needs=["m03"], track="core", review_later=True,
        title="Natural Language Processing", short="NLP",
        summary="Why language is hard for computers, and the road from bag-of-words to embeddings, recurrent networks and attention: the history that makes transformers make sense.",
        outcomes=["Preprocess text and build TF-IDF features",
                  "Explain what a word embedding captures and what it misses",
                  "Describe the problem that attention solved in sequence models",
                  "Build a text classifier and compare it with a baseline"],
        stage=("Stage 5: An NLP application", "Meridian classifies tickets from their text, first with TF-IDF and a linear model, then with learned embeddings, and measures what each step bought."),
        lessons=[
            L("why-language-hard", "Why language is difficult for computers", "What is NLP; why language is hard", 2.0, later=True),
            L("text-preprocessing", "Tokenisation, stemming, lemmatisation and stop words", "Text preprocessing; tokenisation; stemming; lemmatisation; stop words", 2.5),
            L("bow-tfidf-ngrams", "Bag of words, TF-IDF and n-grams", "Bag of Words; TF-IDF; N-grams (and the retrieval basics hybrid search needs)", 3.0),
            L("word-embeddings", "Word embeddings: Word2Vec, GloVe and FastText", "Word embeddings; Word2Vec; GloVe; FastText", 3.0),
            L("semantic-similarity", "Semantic similarity", "Semantic similarity", 2.0, later=True),
            L("sequence-models", "Sequence models: RNN, LSTM and GRU", "RNN; LSTM; GRU", 3.0, later=True),
            L("attention-mechanism", "The attention mechanism", "Attention mechanism", 3.0, later=True),
            L("nlp-to-llm", "From traditional NLP to modern LLMs", "Evolution from traditional NLP to modern LLMs", 2.0, later=True),
            L("sentiment-project", "Project: sentiment analysis and text classification", "Sentiment analysis; text classification", 3.5, later=True),
        ]),
    dict(
        id="m09", num=9, slug="09-transformers-and-llms", color="violet", needs=["m00", "m01", "m03"], track="core",
        title="Transformers and Large Language Models", short="Transformers & LLMs",
        summary="What actually happens between pressing Enter in ChatGPT and the first word of the reply: tokens, embeddings, attention, the transformer, training stages, sampling, and the memory arithmetic that decides what runs where.",
        outcomes=["Trace a prompt through tokenisation, embedding, attention and sampling, and draw it",
                  "Explain pretraining, SFT, RLHF and DPO and what each stage changes",
                  "Estimate the VRAM an LLM needs for weights and for its KV cache",
                  "Explain temperature, top-k and top-p, and why hallucinations happen"],
        stage=("Stage 6a: Understanding the engine", "No new Meridian feature. You use the transformer knowledge to predict how much context Meridian can afford, and what it will cost in memory."),
        lessons=[
            L("language-models", "What a language model is: predicting the next token", "What is a language model; what is an LLM; why LLMs were introduced; how a model predicts the next token", 2.5),
            L("tokenization-bpe", "Tokens, vocabulary and token IDs", "Tokens; tokenisation; vocabulary; token IDs", 2.5),
            L("embeddings-positional", "Embeddings and positional encoding", "Embeddings; positional encoding", 3.0),
            L("attention-qkv", "Self-attention: queries, keys and values", "Attention; self-attention; query, key, value", 3.5),
            L("multihead-transformer-block", "Multi-head attention and the transformer block", "Multi-head attention", 3.0),
            L("transformer-architecture", "The full architecture: encoder, decoder and decoder-only (diagram D)", "Transformer architecture; encoder vs decoder; decoder-only models", 3.0),
            L("gpt-conceptual", "GPT-style models, parameters and weights", "GPT architecture at a conceptual level; parameters; model weights; context windows", 2.5),
            L("pretraining-sft", "Pretraining, fine-tuning, instruction tuning and SFT", "Pretraining; fine-tuning; instruction tuning; supervised fine-tuning", 2.5),
            L("rlhf-dpo", "RLHF and DPO", "RLHF; DPO", 3.0),
            L("prompt-journey", "What happens when you send a prompt to ChatGPT (diagram E)", "The complete internal flow of a prompt", 3.0),
            L("inference-sampling", "Inference: temperature, top-k, top-p and hallucinations", "Inference; temperature; top-K and top-P sampling; hallucinations; training vs inference", 3.0),
            L("gpu-memory-kv-cache", "Why LLMs need GPUs: VRAM, model loading and the KV cache", "Why LLMs need GPUs; memory growth with model size; VRAM; model loading; token generation", 3.0),
            L("quantization", "Quantisation and model sizes", "Quantisation", 2.5),
            L("open-vs-proprietary", "Open-weight and proprietary models, and model limitations", "Open-weight vs proprietary models; model limitations", 2.0),
        ]),
    dict(
        id="m10", num=10, slug="10-generative-ai", color="teal", needs=["m09"], track="core",
        title="Generative AI Engineering", short="GenAI Engineering",
        summary="Building on models you do not train: prompting, structured output, tool calling, the main provider APIs, local models, and the image, speech and video models that sit beside text.",
        outcomes=["Design system and user prompts and measure whether a change helped",
                  "Get reliable structured output and call tools safely",
                  "Choose between a hosted API and a local model using cost, privacy and hardware",
                  "Explain how diffusion models generate images"],
        stage=("Stages 6 and 11: Chatbot and tools", "Meridian gets a chatbot over a hosted API and over a local model, then typed tools for looking up tickets and drafting replies."),
        lessons=[
            L("genai-landscape", "Generative vs predictive AI, and the shape of an LLM application", "What is generative AI; generative vs predictive; LLM-based applications; text generation", 2.0),
            L("prompting", "Prompt engineering: system prompts, few-shot and reasoning prompts", "Prompt engineering; system prompts; user prompts; few-shot; chain-of-thought concepts", 3.0),
            L("structured-outputs", "Structured outputs and JSON mode", "Structured outputs; JSON mode", 2.5),
            L("function-tool-calling", "Function calling and tool calling", "Function calling; tool calling", 3.0),
            L("provider-apis", "The OpenAI, Anthropic and Gemini APIs side by side", "OpenAI API; Anthropic API; Gemini API", 3.0),
            L("hugging-face-ollama", "Hugging Face and running local models with Ollama", "Hugging Face; Ollama; local models", 3.0),
            L("serving-litellm-vllm", "vLLM, LiteLLM and when to use an API or a local model", "vLLM; LiteLLM; APIs vs local models", 2.5),
            L("multimodal-speech", "Multimodal AI, speech-to-text and text-to-speech", "Multimodal AI; speech-to-text; text-to-speech", 2.5),
            L("diffusion-images", "Diffusion models and Stable Diffusion fundamentals", "Image generation; diffusion models; Stable Diffusion; image generation workflows", 3.0, later=True),
            L("audio-video-generation", "Audio and video generation", "Audio generation; video generation; multimodal models", 2.0, later=True),
            L("project-llm-chatbot", "Project: an LLM chatbot with a local and a hosted backend", "LLM chatbot project", 4.0),
        ]),
    dict(
        id="m11", num=11, slug="11-embeddings-and-rag", color="green", needs=["m10", "m02", "m08"], track="core",
        title="Embeddings, Vector Databases and RAG", short="Embeddings & RAG",
        summary="Turn text into vectors, search by meaning, and give a language model the right documents to answer from: the architecture behind most production LLM applications, and how it fails.",
        outcomes=["Explain what an embedding is and why similar meanings land near each other",
                  "Choose a chunking, retrieval and reranking strategy for a document set and justify it",
                  "Build a PDF question-answering assistant that cites its sources",
                  "Measure retrieval quality and name the common ways RAG fails"],
        stage=("Stages 7 and 8: Semantic search and RAG", "Meridian's knowledge base becomes searchable by meaning, then answers questions from uploaded PDFs with citations, and you measure how often retrieval finds the right passage."),
        lessons=[
            L("embeddings", "What embeddings are, and why we turn text into vectors", "What are embeddings; why vectors; how embedding generation works", 3.0),
            L("similarity-search", "Cosine similarity, vector dimensions, dense and sparse embeddings", "Semantic similarity; cosine similarity; vector dimensions; dense vs sparse", 2.5),
            L("ann-indexes", "Vector search and approximate nearest neighbours", "Vector search; approximate nearest neighbours", 2.5),
            L("vector-databases", "Vector databases: Chroma, FAISS, Qdrant, pgvector, Pinecone and Weaviate", "Vector databases; ChromaDB; FAISS; Pinecone; Weaviate; Qdrant; pgvector", 3.0),
            L("rag-architecture", "What RAG is, why it exists, and the complete architecture (diagram F)", "What is RAG; why introduced; the problem it solves; complete architecture", 3.0),
            L("ingestion-chunking", "Document ingestion: extraction, chunking and overlap", "Document ingestion; text extraction; chunking; chunk overlap", 3.0),
            L("retrieval-reranking", "Retrieval, reranking and context construction", "Embedding generation; vector storage; retrieval; reranking; context construction", 3.0),
            L("hybrid-metadata", "Hybrid search and metadata filtering", "Hybrid search; metadata filtering", 2.5),
            L("generation-citations", "Grounded generation and citations", "LLM generation; grounded responses; citation generation", 2.5),
            L("query-transformation", "Query rewriting and multi-query retrieval", "Query rewriting; multi-query retrieval", 2.5),
            L("advanced-rag", "Advanced RAG: Graph RAG and agentic RAG", "Advanced RAG; Graph RAG; agentic RAG", 3.0),
            L("rag-evaluation-failures", "RAG evaluation and common failure scenarios", "RAG evaluation; common RAG failure scenarios", 3.0),
            L("project-pdf-assistant", "Project: a document-based AI assistant for PDFs", "Complete document-based AI assistant", 5.0),
        ]),
    dict(
        id="m16", num=16, slug="16-ai-backend-engineering", color="amber", needs=["m10", "m11"], track="core",
        title="AI Application Backend Engineering", short="AI Backend",
        summary="Where your Java and FastAPI experience meets AI: streaming responses, conversation state, retries and timeouts, caching, multi-tenancy, token accounting and the failure modes unique to calling a model.",
        outcomes=["Design a FastAPI service that streams model output and survives slow or failing providers",
                  "Manage conversation history inside a context window",
                  "Track token usage per tenant and put a cost ceiling on it",
                  "Explain which parts of a classic backend carry over to AI services and which do not"],
        stage=("Stages 9 and 10: A real service", "Meridian becomes a FastAPI service with streaming, authentication, rate limits, per-tenant token accounting, and conversation memory that does not overflow."),
        lessons=[
            L("architecture", "Designing AI-powered backend applications", "Designing AI-powered backends; AI application architecture", 2.5),
            L("fastapi-llm", "FastAPI for LLM applications: async calls, timeouts and retries", "LLM APIs and integration; FastAPI for AI; async model calls; retry strategies; timeouts", 3.0),
            L("streaming", "Streaming responses: Server-Sent Events and WebSockets", "Streaming responses; Server-Sent Events; WebSockets", 2.5),
            L("conversations-context", "Conversation management, chat history and the context window", "Conversation management; chat history; context window management", 3.0),
            L("background-ingestion", "Background jobs and document ingestion pipelines", "Background jobs; file processing; document ingestion pipelines", 3.0),
            L("caching-rate-limits", "Caching LLM responses, rate limits and retry strategies", "Caching LLM responses; API rate limits", 2.5),
            L("auth-multitenancy", "Authentication, authorisation and multi-tenancy", "Authentication and authorisation; multi-tenancy", 3.0),
            L("routing-cost", "Model routing, token tracking and cost management", "Model routing; token usage tracking; cost management", 3.0),
            L("production-errors", "Production error handling and reliability", "Production error handling", 2.5),
            L("project-ai-backend", "Project: a production-oriented AI backend", "A complete production-oriented AI backend in Python and FastAPI", 5.0),
        ]),
    dict(
        id="m13", num=13, slug="13-agentic-ai", color="pink", needs=["m10", "m16"], track="core",
        title="Agentic AI and AI Agents", short="Agents",
        summary="From first principles: what separates an agent from a chatbot, how the agent loop works, how agents plan, remember, use tools and coordinate, why they fail, and when not to build one.",
        outcomes=["Write an agent loop from scratch with no framework, and explain each decision it makes",
                  "Design tools, memory and approval gates for an agent that acts on real systems",
                  "Debug a failed agent run from its trace",
                  "Decide, with reasons, when a plain workflow beats an agent"],
        stage=("Stages 12 and 14: Agents", "Meridian gets an agent that plans, calls tools, observes the results and stops, with a human approval gate before any action that changes state. Then a supervisor with specialist workers."),
        lessons=[
            L("what-is-agent", "What an AI agent is, and how it differs from a chatbot or an LLM application", "What is an AI agent; agent vs chatbot; agent vs LLM application; agentic behaviour; why agentic AI became important", 2.5),
            L("agent-loop", "The agent loop: plan, reason, act, observe, reflect (diagram G)", "How an agent makes decisions; the agent loop; planning; reasoning; acting; observing; reflection", 3.5),
            L("tools-in-agents", "Tool use and function calling inside agents", "Tool usage; function calling; autonomous execution", 3.0),
            L("memory-context", "Memory and context management", "Memory; short-term and long-term memory; persistent memory; context management", 3.0),
            L("react-architecture", "ReAct and tool-using agents", "Simple agents; ReAct; tool-using agents", 2.5),
            L("planning-reflection", "Planning, task decomposition and reflection", "Planning-based agents; reflection-based agents; task decomposition", 2.5),
            L("multi-agent", "Multi-agent systems: supervisor-worker, hierarchical and collaborative (diagram H)", "Multi-agent systems; hierarchical agents; collaborative agents; supervisor-worker; orchestration; coordination", 3.5),
            L("frameworks-overview", "Agent frameworks: LangChain, LangGraph, CrewAI, AutoGen and the vendor SDKs", "LangChain; LangGraph; CrewAI; AutoGen; OpenAI Agents SDK; Anthropic agent-building approaches; MCP and A2A at a glance", 3.0),
            L("state-checkpointing-hitl", "State, checkpointing, long-running agents and human-in-the-loop", "Long-running agents; agent state; checkpointing; human approval workflows; human-in-the-loop", 3.0),
            L("reliability-cost", "Agent reliability, cost and latency", "Agent reliability; cost and latency optimisation", 2.5),
            L("agent-security", "Tool permissions, sandboxing, prompt injection and agent security", "Tool permissions; sandboxing; prompt injection; agent security", 3.0),
            L("agent-eval-observability", "Agent evaluation and observability", "Agent evaluation; agent observability", 2.5),
            L("project-research-assistant", "Project: a research assistant", "Practical agent 1", 4.0),
            L("project-coding-assistant", "Project: a coding assistant", "Practical agent 2", 4.0),
            L("project-document-email", "Projects: a document-analysis agent and an email assistant", "Practical agents 3 and 4", 4.0),
            L("project-multi-agent-approval", "Projects: a multi-agent research workflow and an autonomous agent with human approval", "Practical agents 5 and 6", 5.0),
            L("when-not-to-use", "Why agents fail, how to debug them and when not to use one", "Failure modes; debugging; when NOT to use an agent", 2.5),
        ]),
    dict(
        id="m14", num=14, slug="14-mcp-and-tool-integration", color="teal", needs=["m13"], track="core",
        title="MCP, Tool Integration and the AI Ecosystem", short="MCP",
        summary="The Model Context Protocol: why a standard for connecting models to tools was needed, how clients and servers talk, how to build and secure a server, and how it relates to function calling, REST and agent-to-agent protocols.",
        outcomes=["Explain what problem MCP solves and what it does not",
                  "Build an MCP server exposing tools and resources, and connect a client to it",
                  "Compare MCP with function calling, REST and A2A",
                  "Identify the security risks of connecting tools to a model"],
        stage=("Stage 13: MCP integrations", "Meridian's tools move behind an MCP server for tickets, documents and the database, so any compatible client can use them."),
        lessons=[
            L("why-mcp", "What MCP is and why it was introduced", "What is MCP; why MCP was introduced", 2.0),
            L("mcp-architecture", "MCP architecture: clients, servers, tools, resources and prompts (diagram I)", "MCP architecture; clients and servers; tools, resources and prompts; lifecycle", 3.0),
            L("mcp-vs-alternatives", "MCP vs function calling, REST and A2A", "MCP vs function calling; MCP vs REST; A2A vs MCP", 2.5),
            L("build-mcp-server", "Building an MCP server", "Building an MCP server", 3.5),
            L("connect-client", "Connecting an MCP server to an AI client", "Connecting an MCP server to an AI client", 2.5),
            L("integrations", "Integrations: databases, file systems, APIs and developer tools", "Practical integrations with databases, file systems, APIs and developer tools", 3.0),
            L("mcp-security", "MCP security", "MCP security", 2.5),
            L("a2a-protocol", "The Agent2Agent protocol", "A2A", 2.0),
        ]),
    dict(
        id="m20", num=20, slug="20-ai-tools-and-ecosystem", color="blue", needs=["m10", "m13", "m14"], track="core",
        title="ChatGPT, OpenAI, Codex, Claude and the AI Tool Ecosystem", short="AI Tools",
        summary="The products and developer platforms around the models: what each is for, how it is built, how they differ, and which are worth your time. Every product fact in this module is checked against current official documentation when the lesson is written.",
        outcomes=["Explain the architecture of a chat product and of a coding agent",
                  "Say what Claude Code and Codex do to a repository, step by step",
                  "Choose between an assistant, a coding agent and a raw API for a task",
                  "Verify a product claim against official documentation instead of trusting a summary"],
        stage=("Supporting stage: your own tooling", "You use a coding agent on Meridian itself and write down, from experience, what it did well and where it needed supervision."),
        lessons=[
            L("openai-ecosystem", "OpenAI: foundation models, ChatGPT and how a chat product works", "What is OpenAI; foundation models; what is ChatGPT; how ChatGPT works conceptually", 2.5),
            L("chatgpt-capabilities", "ChatGPT tools: projects, memory, deep research, voice, images and GPTs", "ChatGPT models and families; tools and capabilities; projects and memory; Deep Research; voice; image generation; custom GPTs", 2.5),
            L("openai-platform", "The OpenAI API platform", "OpenAI API; Responses API; tool calling; structured outputs; embeddings API; fine-tuning; realtime APIs; Agents SDK", 3.0),
            L("codex", "Codex and coding-agent workflows", "Codex; Codex CLI; how it works with repositories; how coding agents modify code, run tests and execute tasks", 3.0),
            L("anthropic-claude", "Anthropic and Claude: models, capabilities and the API", "What is Anthropic; what is Claude; model families; capabilities; Claude API", 2.5),
            L("claude-code", "Claude Code: architecture and workflow", "Claude Code; CLAUDE.md; skills; MCP integration; subagents; hooks; permissions; context management; how it understands a codebase", 3.5),
            L("google-ecosystem", "Google: Gemini, Google AI Studio and Gemini CLI", "Google Gemini; Gemini CLI; Google AI Studio", 2.0),
            L("developer-tools", "GitHub Copilot, Cursor and Windsurf", "GitHub Copilot; Cursor; Windsurf", 2.0),
            L("open-ecosystem", "Hugging Face, Ollama, Perplexity and open-source models", "Hugging Face; Ollama; Perplexity; open-source AI models", 2.0),
            L("comparisons", "Comparisons and a decision guide", "ChatGPT vs Claude vs Gemini; Codex vs Claude Code; chatbot vs coding agent; proprietary vs open-weight; cloud vs local", 2.5),
        ]),
    dict(
        id="m15", num=15, slug="15-ai-frameworks", color="violet", needs=["m11", "m13", "m14"], track="working",
        title="AI Engineering Frameworks and Ecosystem", short="Frameworks",
        summary="What each framework automates, what it hides, and how to decide whether it earns its place in your codebase, taught after you have built the underlying parts yourself.",
        outcomes=["Compare two frameworks by what they automate, hide and constrain",
                  "Re-implement a framework feature in plain Python to prove you understand it",
                  "Choose tracking and serving tools for an experiment or an LLM service"],
        stage=("Supporting stage: framework trial", "You port one Meridian component to a framework and keep a record of what became easier, what became harder, and what you could no longer see."),
        lessons=[
            L("choosing-frameworks", "How to judge a framework", "A decision method for frameworks", 2.0),
            L("hf-transformers", "Hugging Face Transformers", "Hugging Face Transformers", 2.5),
            L("langchain-langgraph", "LangChain and LangGraph", "LangChain; LangGraph", 3.0),
            L("llamaindex-haystack", "LlamaIndex and Haystack", "LlamaIndex; Haystack", 2.5),
            L("dspy-semantic-kernel", "DSPy and Semantic Kernel", "DSPy; Semantic Kernel", 2.5),
            L("pydantic-ai-instructor-litellm", "Pydantic AI, Instructor and LiteLLM", "Pydantic AI; Instructor; LiteLLM", 2.5),
            L("mlflow-wandb-ray", "MLflow, Weights & Biases and Ray", "MLflow; Weights & Biases; Ray", 2.5),
            L("vllm-ollama", "vLLM and Ollama as serving tools", "vLLM; Ollama", 2.0),
        ]),
    dict(
        id="m18", num=18, slug="18-ai-evaluation-and-security", color="red", needs=["m11", "m13", "m16"], track="core",
        title="AI Evaluation, Security and Responsible AI", short="Evaluation & Security",
        summary="Why you cannot unit-test a model the usual way, how to measure quality anyway, how attackers use prompts against your system, and what responsible deployment requires.",
        outcomes=["Build an evaluation set and a regression test that catches a worse prompt or model",
                  "Explain what LLM-as-a-judge can and cannot be trusted for",
                  "Demonstrate prompt injection against your own system, then defend it",
                  "Assess a system for privacy, bias and supply-chain risk"],
        stage=("Stage 15: Evaluation and observability", "Meridian gets a golden question set, an automated regression run, traces for every request, and a red-team suite of injection attempts that must keep failing."),
        lessons=[
            L("why-evaluation-hard", "Why AI evaluation is difficult", "Why AI evaluation is difficult", 2.0),
            L("model-llm-evaluation", "Model and LLM evaluation: metrics, benchmarks, human and automated", "Model evaluation; LLM evaluation; accuracy; benchmarking; human evaluation; automated evaluation", 3.0),
            L("rag-agent-evaluation", "RAG and agent evaluation", "Hallucination evaluation; faithfulness; relevance; RAG evaluation; agent evaluation; Ragas; DeepEval", 3.0),
            L("llm-as-judge", "LLM-as-a-judge and its limitations", "LLM-as-a-judge and its limitations", 2.5),
            L("eval-tooling", "Promptfoo, LangSmith and Arize Phoenix", "Promptfoo; LangSmith; Arize Phoenix", 2.5),
            L("prompt-injection-red-teaming", "Prompt injection, jailbreaking and red teaming", "Red teaming; prompt injection; jailbreaking", 3.0),
            L("privacy-supply-chain", "Data privacy, model security and supply-chain security", "Data privacy; sensitive information; model security; supply-chain security", 2.5),
            L("responsible-ai", "Bias, fairness, governance and responsible AI", "Responsible AI; bias and fairness; AI governance", 2.5),
        ]),
    dict(
        id="m12", num=12, slug="12-fine-tuning", color="amber", needs=["m06", "m09", "m18"], track="working",
        title="Fine-Tuning and Custom AI Models", short="Fine-Tuning",
        summary="When to change the model instead of the prompt or the retrieval, how to prepare data for it, how LoRA and QLoRA make it possible on one small GPU, and what it honestly costs.",
        outcomes=["Decide between prompting, RAG and fine-tuning for a given problem, with evidence",
                  "Prepare a fine-tuning dataset and avoid the mistakes that ruin it",
                  "Run a LoRA or QLoRA fine-tune within 6 GB of VRAM and evaluate it against a baseline",
                  "State the hardware and money needed for larger runs"],
        stage=("Supporting stage: a tuned model", "You fine-tune a small model on Meridian's ticket routing and compare it with prompting and with the Stage 3 classifier, on the same held-out set."),
        lessons=[
            L("customize-decision", "Prompting vs RAG vs fine-tuning: the decision", "Pretrained models; fine-tuning vs prompting vs RAG; when should we fine-tune", 2.5),
            L("datasets", "Dataset preparation for fine-tuning", "Dataset preparation; training datasets", 3.0),
            L("sft-peft-lora", "Supervised fine-tuning, PEFT, LoRA and QLoRA", "Supervised fine-tuning; LoRA; QLoRA; PEFT; instruction tuning", 3.5),
            L("train-small", "A practical fine-tuning project on a 6 GB GPU", "A small practical fine-tuning project", 5.0),
            L("evaluation-checkpoints-merging", "Evaluation, checkpoints and model merging", "Evaluation; model checkpoints; model merging", 2.5),
            L("quantize-deploy", "Quantisation and deployment", "Quantisation; model deployment", 2.5),
            L("hardware-cost", "Hardware requirements and realistic cost", "Hardware requirements; cost implications", 2.0),
        ]),
    dict(
        id="m17", num=17, slug="17-mlops-and-llmops", color="slate", needs=["m16", "m18"], track="core",
        title="MLOps and LLMOps", short="MLOps",
        summary="How a model or an LLM application moves from a notebook to production and stays healthy there: tracking, versioning, serving, monitoring, containers, orchestration, and the extra operations LLMs need.",
        outcomes=["Describe each stage from notebook to monitored production service",
                  "Containerise and deploy an AI service, and roll it back",
                  "Monitor drift, quality, latency and cost, and set alerts that matter",
                  "Version prompts and evaluation sets the way you version code"],
        stage=("Stages 16 to 18: Ship and run", "Meridian is containerised, deployed to a cloud environment with CI, and watched: dashboards, drift checks, a cost budget and a runbook."),
        lessons=[
            L("mlops-why", "What MLOps is, and why ML projects need different operations", "What is MLOps; why ML projects need different operational practices; model development lifecycle", 2.0),
            L("experiments-versioning", "Experiment tracking, data and model versioning, and the model registry", "Experiment tracking; data versioning; model versioning; model registry; MLflow", 3.0),
            L("pipelines-serving", "Training and inference pipelines, and model serving", "Training pipelines; inference pipelines; model serving", 3.0),
            L("monitoring-drift", "Monitoring: model drift, data drift and performance", "Model monitoring; model drift; data drift; performance monitoring", 3.0),
            L("docker-for-ai", "Docker for AI", "Docker for AI", 2.5),
            L("kubernetes-gpu", "Kubernetes for AI workloads, GPU scheduling and Kubeflow", "Kubernetes for AI workloads; GPU scheduling; Kubeflow fundamentals", 3.0),
            L("cicd-for-ml", "CI/CD for machine learning", "CI/CD for ML", 2.5),
            L("llmops", "LLMOps: prompt versioning, evaluation pipelines, observability and cost", "LLMOps; prompt versioning; evaluation pipelines; observability; cost monitoring", 3.0),
            L("notebook-to-production", "From notebook to production: the whole path (diagram J)", "How a model moves from a notebook to a real production system; the complete production architecture", 3.5),
            L("cloud-deployment", "Deploying Meridian to the cloud", "Cloud deployment; production monitoring and optimisation", 4.0),
        ]),
    dict(
        id="m19", num=19, slug="19-latest-ai-trends", color="pink", needs=["m09", "m13", "m20"], track="core",
        title="Latest AI Trends and Emerging Technologies", short="Latest Trends",
        summary="A living module. Each lesson is researched from primary sources on the day you reach it, dated and linked, and sorts every development into production-ready, emerging, research-stage or hype. Nothing here is written from memory.",
        outcomes=["Place any new announcement on the production / emerging / research / hype scale, with evidence",
                  "Read a primary source (a paper, a model card, official documentation) instead of a summary of it",
                  "Decide whether an AI engineer should learn a given technology now"],
        stage=("Supporting stage: a briefing", "You write a short, sourced briefing on what changed this quarter and what it means for Meridian's design."),
        lessons=[
            L("evaluating-ai-news", "How to judge AI news: production, emerging, research or hype", "Distinguishing production-ready technology from research-stage concepts and hype", 2.0),
            L("reasoning-test-time-compute", "Reasoning models and test-time compute", "Reasoning models; test-time compute", 2.5),
            L("multimodal-voice-video", "Multimodal LLMs, voice and real-time AI, and video generation", "Multimodal LLMs; voice and real-time AI; video generation models", 2.5),
            L("coding-agents-computer-use", "AI coding agents, autonomous coding and computer-use agents", "AI coding agents; autonomous coding workflows; computer-use agents", 2.5),
            L("protocols-context-engineering", "Agent protocols, multi-agent orchestration and context engineering", "Agentic AI; multi-agent orchestration; MCP ecosystem; A2A protocol; context engineering", 2.5),
            L("long-context-small-local", "Long-context models, small language models, open-weight and on-device AI", "Long-context models; SLMs; open-weight models; local LLMs; on-device AI", 2.5),
            L("efficient-inference", "Efficient inference: quantisation, speculative decoding and mixture of experts", "Efficient inference; quantisation; speculative decoding; MoE", 2.5),
            L("world-models-physical-ai", "World models, robotics, embodied and physical AI", "World models; robotics and embodied AI; physical AI", 2.0),
            L("ai-native-synthetic-data", "AI-native software development, synthetic data, evaluation and observability", "AI-native software development; synthetic data; AI evaluation and observability", 2.5),
            L("research-frontier", "Emerging research", "Emerging AI research", 2.0),
        ]),
    dict(
        id="m21", num=21, slug="21-advanced-ai-engineering", color="red", needs=["m09", "m12", "m17"], track="depth",
        title="Advanced AI Engineering and Research", short="Advanced",
        summary="The layer beneath the applications: GPU architecture, distributed training, inference serving, compression, and reading research. Marked clearly as essential, useful or specialist, so you know what to skip.",
        outcomes=["Explain data, tensor and pipeline parallelism and when each is used",
                  "Explain continuous batching and the KV cache, and why they dominate serving cost",
                  "Read a research paper critically and reproduce a small part of it",
                  "Say which of these topics your role will actually need"],
        stage=("Supporting stage: under the hood", "You profile Meridian's local-model path, find where time and memory go, and decide which optimisation, if any, is worth its complexity."),
        lessons=[
            L("essential-vs-research", "What an application engineer needs and what a researcher needs", "Which topics are essential for an application engineer and which are for research or infrastructure", 2.0),
            L("gpu-architecture-cuda", "GPU architecture and CUDA fundamentals", "GPU architecture; CUDA fundamentals", 3.0),
            L("distributed-training", "Distributed training: data, tensor and pipeline parallelism", "Large-scale model training; distributed training; data, tensor and pipeline parallelism", 3.5),
            L("training-optimization", "Training optimisation and GPU memory management", "Training optimisation; GPU memory management", 3.0),
            L("inference-serving", "Inference optimisation: continuous batching, the KV cache and serving many users", "Inference optimisation; serving multiple users; continuous batching; KV cache", 3.5),
            L("compression-moe", "Model compression, distillation, sparsity and mixture of experts", "Model compression; distillation; sparse models; mixture of experts", 3.0),
            L("advanced-multimodal", "Advanced multimodal systems and foundation-model architectures", "Foundation model architectures; advanced multimodal systems", 3.0),
            L("reading-papers", "Reading and reproducing research papers", "Research paper reading; reproducing research", 3.0),
            L("custom-models-tradeoffs", "Building custom models and architecture trade-offs", "Building custom models; AI architecture trade-offs", 3.0),
        ]),
]

# Folders from the original brief that are not modules.
EXTRA_SECTIONS = ["projects", "diagrams", "exercises", "interview-preparation", "research-papers", "datasets", "references"]

# Hours reserved per Meridian stage for building it (planning estimate, not a measurement).
PROJECT_STAGE_HOURS = 4.0
