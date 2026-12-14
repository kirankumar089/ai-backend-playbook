# AI Engineering Academy

From mathematics and Python to LLMs, agents and production AI systems. A self-paced course that starts from "what is a model?" and ends with deploying and operating AI systems, taught through one evolving project, **Meridian**: An enterprise knowledge and automation assistant: it answers questions from company documents, and, with human approval, takes actions in company systems.

## Start here

```bash
open index.html            # macOS;  on Windows:  start index.html
```

No server and no internet connection are needed; diagrams and code highlighting are vendored under `assets/`.

- `index.html`: dashboard with progress, every module, project and interview trackers, and search (press `/`).
- `roadmap.html` / `ROADMAP.md`: the build-first plan, the order and why, cross-module dependencies, what is essential versus research, the seven AI roles, and what your hardware can do.
- `projects/meridian.html`: the running project.
- `references/index.html`: the sources behind the claims, with the date each was checked.

## How a lesson is taught

Every lesson has the same 17 steps: What is it? → Why does it exist? → Why an AI engineer should learn it → How does it work internally? → The complete execution lifecycle → Visual explanation → Everyday analogy → Numerical example → Python implementation → Real-world application → Enterprise use case → Misconceptions and common mistakes → Advantages and disadvantages → Alternatives and trade-offs → Interview questions and answers → Hands-on exercise → Senior engineer perspective.

Lessons are *written* on request, one at a time, so that each is verified (code run, sources checked) before the next. "Written" does not mean "learned": a lesson is complete only when you tick it after doing its exercise.

## Status

247 of 247 lessons written. See `PROGRESS.md`.

## Running the code examples

Module 1 needs only Python 3.9 or newer and no packages. From Module 0 on, the course uses **Python 3.13** in a virtual environment (Module 0 walks you through it, and says why 3.13 and not the newest Python).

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

Every output a lesson quotes is stored beside the script in `examples/<module>/out/`, together with the Python and package versions it came from, and `python tools/capture.py --check` re-runs them all and fails if one changed. The author's machine is a Mac, so **no quoted output comes from your Windows laptop or your GPU**; where a lesson depends on them it says "not tested". Timings differ on every machine: the *shape* of the result and the *reasons* are what matter.

## Maintaining the academy

```bash
python3 tools/build.py        # regenerate pages and trackers from tools/curriculum.py and src/, run validation
python3 tools/verify.py       # open every page in headless Chrome or Edge: diagrams render, no script errors
python tools/capture.py --check   # re-run every example script and compare with the output the lessons quote
```

Lesson authoring format: `tools/AUTHORING.md`. Your ticks in the Markdown trackers survive rebuilds.

## Layout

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
