# Day 42 — RAG Quality Evaluation (`RAG_EVAL.md`)

Evaluation of the Day 41 `RAGAssistant` (`sentence-transformers/all-MiniLM-L6-v2` + `faiss.IndexFlatIP` + `gemini-3.5-flash-lite`) over its 4 markdown knowledge-base docs (`onboarding_guide.md`, `git_workflow.md`, `ml_best_practices.md`, `llm_api_policy.md`). All outputs are reproducible from `rag_eval.ipynb` and saved in `eval_results.json`.

---

## 1. Chunk Size & Overlap Tuning

| Config (`chunk_size/overlap`) | Total Chunks | Top-1 Hit | Top-3 Hit | Mean Top-1 Score | Off-Topic (`Q5`) Score |
|---|---:|---:|---:|---:|---:|
| `25/5` | `20` | `4/4` | `4/4` | `0.594` | `0.156` |
| **`45/12` (selected)** | **`11`** | **`4/4`** | **`4/4`** | **`0.579`** | **`0.101`** |
| `90/15` | `7` | `3/4` | `4/4` | `0.567` | `0.085` |

- **Observation:** `90/15` blended multiple topics per chunk and dropped Top-1 Hit to `3/4`. `25/5` gave slightly higher mean similarity (`0.594`) but pushed the unanswerable `Q5` score closer to the threshold (`0.156`). **`45/12`** delivered the cleanest balance: `4/4` Top-1 accuracy with a wide safety margin above `Q5` (`0.579` vs `0.101`, `min_score=0.25`).
- Plot saved in `chunk_tuning.png`.

---

## 2. Hybrid Reranking Check (`0.75 * vector + 0.25 * keyword_overlap`)

| Query | Pure Vector #1 | Hybrid #1 | Keyword Overlap |
|---|---|---|---|
| `Q1` | `onboarding_guide.md#c1` (`0.650`) | `onboarding_guide.md#c1` (`0.666`) | `0.71` |
| `Q2` | `git_workflow.md#c3` (`0.743`) | `git_workflow.md#c3` (`0.661`) | `0.42` |
| `Q3` | `ml_best_practices.md#c1` (`0.402`) | `ml_best_practices.md#c1` (`0.359`) | `0.23` |
| `Q4` | `llm_api_policy.md#c1` (`0.522`) | `llm_api_policy.md#c1` (`0.460`) | `0.27` |

- Hybrid reranking agreed with pure vector search on all 4 Top-1 results and boosted exact-term match `Q1` (`vcruntime140_1.dll`).

---

## 3. Five-Question RAG Evaluation (`45/12`, `top_k=3`, `min_score=0.25`)

**Rubric (3 points per question, max `15/15`):**
- `Retr/FB` (`1 pt`): Expected document retrieved (or fallback triggered for unanswerable `Q5`).
- `Facts/Refusal` (`1 pt`): Required facts present (or honest refusal for `Q5`).
- `Citation` (`1 pt`): Expected document cited inline (or `0` sources + fallback for `Q5`).

| ID | Answerable? | Top Score | Fallback? | Retr/FB | Facts/Refusal | Citation | Score (/3) | Latency |
|---|---|---:|---|---:|---:|---:|---:|---:|
| `Q1` | Yes | `0.6500` | No | `1` | `1` | `1` | **`3`** | `6.487s` |
| `Q2` | Yes | `0.7426` | No | `1` | `1` | `1` | **`3`** | `0.940s` |
| `Q3` | Yes | `0.4022` | No | `1` | **`0`** | `1` | **`2`** | `0.951s` |
| `Q4` | Yes | `0.5221` | No | `1` | `1` | `1` | **`3`** | `1.449s` |
| `Q5` | No | `0.0000` | Yes | `1` | `1` | `1` | **`3`** | `0.000s` |

**Total Score: `14/15` (`93.3%`)**

### Key Finding — Why `Q3` Scored `2/3` (Honest Partial Refusal, Zero Hallucination)
- `Q3` asked two distinct questions from `ml_best_practices.md`: `StandardScaler` data leakage (`#c1`) and `CrossEntropyLoss` raw logits (`#c2`).
- `#c1` was retrieved and answered accurately with `[ml_best_practices.md#c1]`, while `#c2` was missed in the filtered top-3 context.
- Because the system prompt forbids inventing answers outside the retrieved chunks, Gemini **correctly refused to guess** the `CrossEntropyLoss` part instead of hallucinating.
- **Concrete fix to get `15/15`:** Increase `top_k` from `3` to `4` (or lower `min_score` slightly / split multi-part user questions into sub-queries) so both `#c1` and `#c2` enter the prompt context.

---

## 4. Edge-Case Verification
- **Empty / whitespace query (`"   "`):** Raises `ValueError` cleanly.
- **Subtle unanswerable query (`Q5`, annual vacation leave policy):** Triggered safe fallback (`fallback_used=True`, `0.000s` latency, no LLM call, zero hallucination).
