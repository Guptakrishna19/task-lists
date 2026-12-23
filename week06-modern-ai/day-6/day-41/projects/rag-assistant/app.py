"""Streamlit UI for the RAG Documentation Assistant."""

from pathlib import Path
import streamlit as st

from rag_engine import (
    DEFAULT_EMBED_MODEL,
    DEFAULT_LLM_MODEL,
    RAGAssistant,
    load_docs_from_dir,
    parse_uploaded_text,
)

DOCS_DIR = Path(__file__).resolve().parent / "docs"

st.set_page_config(page_title="RAG Documentation Assistant", layout="wide")


@st.cache_resource(show_spinner="Loading embedding model...")
def get_embedder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(DEFAULT_EMBED_MODEL)


@st.cache_resource(show_spinner="Indexing documents...")
def build_assistant(docs_tuple: tuple) -> RAGAssistant:
    assistant = RAGAssistant(embedder=get_embedder())
    assistant.index_documents(list(docs_tuple))
    return assistant


st.title("RAG Documentation Assistant")
st.caption(
    f"Grounded Q&A powered by `{DEFAULT_EMBED_MODEL}` + FAISS + `{DEFAULT_LLM_MODEL}` "
    "with inline citations and graceful 'I don't know' fallback."
)

with st.sidebar:
    st.header("Knowledge Base & Settings")
    top_k = st.slider("Top-K chunks to retrieve", min_value=1, max_value=6, value=3)
    min_score = st.slider(
        "Minimum similarity score", min_value=0.0, max_value=0.9, value=0.25, step=0.05
    )

    uploaded_files = st.file_uploader(
        "Add extra .md / .txt docs (optional)",
        type=["md", "txt"],
        accept_multiple_files=True,
    )

    base_docs = load_docs_from_dir(DOCS_DIR)
    all_docs = list(base_docs)
    upload_errors = []
    if uploaded_files:
        for uf in uploaded_files:
            try:
                all_docs.append(parse_uploaded_text(uf.name, uf.getvalue()))
            except ValueError as err:
                upload_errors.append(str(err))

    for msg in upload_errors:
        st.error(msg)

    assistant = build_assistant(tuple(all_docs))
    st.success(f"Indexed **{len(assistant.sources)}** docs (**{len(assistant.chunks)}** chunks)")
    with st.expander("Indexed files"):
        for name in assistant.sources:
            st.write(f"- `{name}`")

    st.divider()
    st.subheader("Try an example")
    examples = [
        "How do I fix PyTorch's missing vcruntime140_1.dll error on Windows?",
        "What files should never be committed to Git?",
        "How should I handle HTTP 429 or 503 API errors?",
        "What is the best recipe for chocolate cake?",
    ]
    for idx, ex in enumerate(examples):
        if st.button(ex, key=f"ex_{idx}", use_container_width=True):
            st.session_state["question_input"] = ex

question = st.text_input(
    "Ask a question about the indexed documents:",
    key="question_input",
    placeholder="e.g., How should I store API keys safely?",
)

ask_clicked = st.button("Ask", type="primary")

if ask_clicked:
    try:
        with st.spinner("Searching documents and generating grounded answer..."):
            result = assistant.answer_question(question, top_k=top_k, min_score=min_score)
    except (ValueError, TypeError, EnvironmentError) as err:
        st.error(str(err))
    except Exception as err:
        st.error(f"Unexpected API/runtime error: {err}")
    else:
        st.subheader("Answer")
        if result["fallback_used"]:
            st.warning(result["answer"])
        else:
            st.info(result["answer"])

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Top Score", f"{result['top_score']:.3f}")
        m2.metric("Fallback Used", "Yes" if result["fallback_used"] else "No")
        m3.metric("Latency", f"{result['latency_s']:.2f}s")
        m4.metric("Tokens (In+Out)", f"{result['input_tokens']}+{result['output_tokens']}")

        if result["sources"]:
            st.subheader("Cited Sources")
            for src in result["sources"]:
                with st.expander(f"{src['chunk_id']}  (score: {src['score']:.3f})"):
                    st.write(src["text"])
        else:
            st.caption("No chunks met the minimum similarity threshold; LLM call was skipped.")
