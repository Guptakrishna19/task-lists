# RAG Documentation Assistant

End-to-end Retrieval-Augmented Generation (RAG) web app built with **Streamlit**, **Sentence-Transformers (`all-MiniLM-L6-v2`)**, **FAISS**, and **Gemini (`gemini-3.5-flash-lite`)** (Day 41 Weekly Project).

## Features
- Loads `.md` and `.txt` knowledge-base files from `docs/` plus optional user uploads in the sidebar.
- Splits documents into overlapping word chunks (`chunk_size=45`, `overlap=12`) to preserve context across boundaries.
- Indexes L2-normalized embeddings in `faiss.IndexFlatIP` for exact cosine similarity search.
- Returns grounded answers with inline bracketed citations (`[file.md#c1]`) and expandable source passages with similarity scores.
- Handles off-topic queries gracefully with an **"I don't know"** fallback (`fallback_used=True`, skipping the LLM call completely).
- Loads `GEMINI_API_KEY` from the repository root `.env` (gitignored, never printed) with retry backoff for transient `429`/`5xx` errors.

## Project Structure
```text
projects/rag-assistant/
├── app.py                     # Streamlit UI
├── rag_engine.py              # Self-contained RAG backend (chunk, embed, FAISS, Gemini)
├── verify_pipeline.py         # Automated normal + edge-case verification script
├── verification_results.json  # Saved output from verify_pipeline.py
├── docs/
│   ├── onboarding_guide.md
│   ├── git_workflow.md
│   ├── ml_best_practices.md
│   └── llm_api_policy.md
└── README.md
```

## How to Run
From the repository root (with `.env` containing `GEMINI_API_KEY`):
```powershell
.\.venv\Scripts\python.exe -m streamlit run week06-modern-ai\day-6\day-41\projects\rag-assistant\app.py
```

To run the backend verification script directly:
```powershell
.\.venv\Scripts\python.exe week06-modern-ai\day-6\day-41\projects\rag-assistant\verify_pipeline.py
```

## Verified Results (`4 docs -> 11 chunks`)

| Query | Top Score | Fallback? | Latency | Tokens (In+Out) |
|---|---:|---|---:|---:|
| Windows `vcruntime140_1.dll` PyTorch fix | `0.650` | No | `15.73s` | `302+83` |
| Files never to commit to Git | `0.526` | No | `1.835s` | `302+88` |
| Handling HTTP 429 or 503 API errors | `0.495` | No | `1.702s` | `270+64` |
| Off-topic chocolate cake recipe | `0.000` | **Yes** | `0.00s` | `0+0` |

### Edge & Error Cases Checked
- Empty / whitespace-only query -> `ValueError`
- Invalid `top_k=0` -> `ValueError`
- Empty uploaded `.md` file -> `ValueError`
- Unsupported upload extension (`.exe`) -> `ValueError`
- Off-topic question -> graceful `"I don't know based on the provided documents."` fallback (`0+0` tokens)

## Demo Screenshots
### Home & Knowledge Base Sidebar
![RAG Documentation Assistant Home](demo_home.png)

### Grounded Answer with Inline Citations & Metrics
![RAG Documentation Assistant Cited Answer](demo_answer.png)

*(Tip: you can also capture the off-topic chocolate cake query to show the `"I don't know"` fallback warning banner.)*

## Reflection
- **What worked well:** Separating `rag_engine.py` from `app.py` made the backend easy to test headlessly via `verify_pipeline.py`, and `@st.cache_resource` keeps the Streamlit UI responsive across queries.
- **What was challenging:** Handling Windows DLL quirks, API key lookup across nested folders, and transient `503` spikes cleanly—solved via self-contained repo-root `.env` discovery and 3-attempt retry backoff.
- **Next steps:** Persist the FAISS index to disk for larger document collections, add PDF ingestion, and add automated citation faithfulness checks.
