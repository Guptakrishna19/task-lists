# Checkpoint 3 — Week 6: Modern AI, LLMs & RAG

Summary of progress across **Week 6 (Days 36–42)** before transitioning into **Week 7 (MLOps & Deployment)**.

---

## Completed Deliverables (Week 6)

| Day | Topic | Branch / PR | Key Artifact |
|---|---|---|---|
| **Day 36** | NLP Basics (TF-IDF + LogReg vs. DistilBERT on IMDb) | PR #35 (`feat/day36`) | Classical vs. transformer baseline notebooks |
| **Day 37** | Transformers & Hugging Face (`transformers 5.27.1`) | PR #36 (`feat/day37`) | `exercise.ipynb`, `task.ipynb` (Sentiment, NER, T5 Summarization, attention heatmap) |
| **Day 38** | LLM APIs & Prompt Engineering (`gemini-3.5-flash-lite`) | PR #37 (`feat/day38`) | `src/llm_tool.py` (`.env` key loading + retry backoff), 5-technique comparison notebook |
| **Day 39** | Embeddings & Vector Databases (`all-MiniLM-L6-v2` + FAISS) | PR #38 (`feat/day39`) | `exercise.ipynb`, `semantic_search.ipynb` (`4/4` vs `2/4` keyword baseline) |
| **Day 40** | RAG Basics (chunking, context injection, citations, fallback) | PR #39 (`feat/day40`) | `day-40/exercise.ipynb`, `day-40/rag_prototype.ipynb` |
| **Day 41** | Weekly Project: RAG Application | PR #40 (`feat/day41`) | `projects/rag-assistant/` (Streamlit UI, `rag_engine.py`, docs, demo screenshots, `README.md`) |
| **Day 42** | Revision, Tuning & Checkpoint 3 | `feat/day42` | `rag_eval.ipynb`, `chunk_tuning.png`, `eval_results.json`, `RAG_EVAL.md`, `CHECKPOINT_3.md` |

---

## Core Skills Demonstrated
- **Pretrained NLP:** Running off-the-shelf Hugging Face pipelines, inspecting subword tokenization and attention weights, and identifying domain shift (SST-2 movie-review bias on tech reviews) and entity boundary splits.
- **LLM Engineering:** Managing API keys securely in `.env`, controlling responses with system prompts, few-shot examples, chain-of-thought, and structured JSON mode, measuring latency/token costs, and handling transient `429`/`503` errors with retry backoff.
- **Semantic Search & RAG:** Building overlapping chunkers, generating L2-normalized `384`-dim embeddings with `all-MiniLM-L6-v2`, indexing with `faiss.IndexFlatIP`, enforcing `min_score` fallback to prevent hallucinations, and grounding answers with inline source citations.
- **App Shipping & Evaluation:** Packaging a reusable backend (`rag_engine.py`) behind a Streamlit UI (`app.py`), tuning chunk sizes (`25/5`, `45/12`, `90/15`), and running a rubric-scored 5-question RAG evaluation (`14/15`, `93.3%`).

---

## Key Bugs Solved & Real Lessons
1. **`transformers 5.x` API change:** The legacy `"summarization"` pipeline alias was removed in `5.27.1`; switched cleanly to `AutoModelForSeq2SeqLM` with `google-t5/t5-small`.
2. **Gemini model availability:** `gemini-2.5-flash` returned `404 NOT_FOUND` for new keys; switched to `gemini-3.5-flash-lite` and added 3-attempt backoff for `429`/`5xx` spikes.
3. **Multi-part RAG retrieval gap (`Q3`):** Even when the right document is found, multi-part questions can miss a neighboring chunk under strict `top_k`/`min_score` filtering. Strict grounding prevented hallucination and exposed the exact retrieval bottleneck.

---

## Gaps & Readiness for Week 7 (MLOps & Deployment)
- **Current gaps:** In-memory FAISS index (not persisted to disk), small 5-question eval set, and no API service/containerization yet.
- **Week 7 focus:** Wrapping ML/RAG pipelines in FastAPI, tracking experiments/evaluations systematically (MLflow), adding automated tests (`pytest`), and preparing for deployment.
