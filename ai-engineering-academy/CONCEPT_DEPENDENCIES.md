# Concept dependencies

Generated from `tools/curriculum.py`. Nothing is taught before what it depends on.

## Module prerequisites

| Module | Needs first | Unlocks |
|---|---|---|
| M1 AI Fundamentals | - | M0, M3, M2, M9 |
| M0 Setup | M1 | M3, M9 |
| M3 Python | M0, M1 | M2, M4, M8, M9 |
| M9 Transformers & LLMs | M0, M1, M3 | M10, M12, M19, M21 |
| M10 GenAI Engineering | M9 | M11, M16, M13, M20 |
| M2 Mathematics | M1, M3 | M4, M5, M11 |
| M8 NLP | M3 | M11 |
| M11 Embeddings & RAG | M10, M2, M8 | M16, M15, M18 |
| M16 AI Backend | M10, M11 | M13, M18, M17 |
| M13 Agents | M10, M16 | M14, M20, M15, M18, M19 |
| M14 MCP | M13 | M20, M15 |
| M4 Data | M2, M3 | M5 |
| M5 Machine Learning | M2, M4 | M6 |
| M18 Evaluation & Security | M11, M13, M16 | M12, M17 |
| M17 MLOps | M16, M18 | M21 |
| M20 AI Tools | M10, M13, M14 | M19 |
| M15 Frameworks | M11, M13, M14 | - |
| M6 Deep Learning | M5 | M7, M12 |
| M12 Fine-Tuning | M6, M9, M18 | M21 |
| M19 Latest Trends | M9, M13, M20 | - |
| M7 Vision | M6 | - |
| M21 Advanced | M9, M12, M17 | - |

## Cross-module lesson requirements (the build fails if the path order breaks one)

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

## Chains of ideas

- **Prompt to answer:** Tokens → embeddings → attention → transformer blocks → next-token probabilities → sampling → text
- **Learning:** Data → loss function → gradient → gradient descent → backpropagation → training loop → evaluation
- **Knowledge systems:** Embeddings → similarity → vector index → retrieval → context construction → grounded generation → evaluation
- **Agents:** Function calling → tool loop → memory and state → planning → multi-agent coordination → safety and evaluation
- **Production:** API → streaming → state → caching → evaluation → deployment → monitoring → cost control
- **Hardware:** Bytes and number formats → VRAM budget → quantisation → KV cache → serving → cost

## Concepts the brief did not list

| Concept | Why | Taught in |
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

## Direct edges after removing shortcuts

```
M1 -> M0
M0 -> M3
M3 -> M2
M2 -> M4
M4 -> M5
M5 -> M6
M6 -> M7
M3 -> M8
M3 -> M9
M9 -> M10
M10 -> M11
M2 -> M11
M8 -> M11
M11 -> M16
M16 -> M13
M13 -> M14
M14 -> M20
M14 -> M15
M13 -> M18
M6 -> M12
M18 -> M12
M18 -> M17
M20 -> M19
M12 -> M21
M17 -> M21
```
