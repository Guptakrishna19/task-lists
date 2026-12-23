"""Self-contained RAG backend: load docs -> chunk -> embed -> FAISS -> Gemini."""

import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from dotenv import load_dotenv
import faiss
from google import genai
from google.genai import errors, types
from sentence_transformers import SentenceTransformer

DEFAULT_EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_LLM_MODEL = "gemini-3.5-flash-lite"


def load_api_key(env_path: Optional[Path] = None) -> str:
    """Load GEMINI_API_KEY from the closest repo-root .env without printing it."""
    if env_path is None:
        for parent in Path(__file__).resolve().parents:
            candidate = parent / ".env"
            if candidate.is_file():
                env_path = candidate
                break
    if env_path is not None and env_path.is_file():
        load_dotenv(env_path, override=False)

    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise EnvironmentError(
            "GEMINI_API_KEY is missing. Add it to your repository root .env file."
        )
    return key


def chunk_words(text: str, chunk_size: int = 45, overlap: int = 12) -> List[str]:
    """Split text into overlapping word chunks to preserve context across boundaries."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if chunk_size <= 0:
        raise ValueError(f"chunk_size must be positive, got {chunk_size}.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(f"overlap must satisfy 0 <= overlap < chunk_size, got {overlap}.")

    words = cleaned.split()
    step = chunk_size - overlap
    chunks: List[str] = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start : start + chunk_size]))
        if start + chunk_size >= len(words):
            break
    return chunks


def load_docs_from_dir(docs_dir: Path) -> List[Tuple[str, str]]:
    """Read all non-empty .md and .txt files from docs_dir."""
    if not docs_dir.is_dir():
        raise FileNotFoundError(f"Docs directory not found: {docs_dir}")
    docs: List[Tuple[str, str]] = []
    for path in sorted(docs_dir.iterdir()):
        if path.is_file() and path.suffix.lower() in {".md", ".txt"}:
            content = path.read_text(encoding="utf-8").strip()
            if content:
                docs.append((path.name, content))
    if not docs:
        raise ValueError(f"No non-empty .md or .txt documents found in: {docs_dir}")
    return docs


def parse_uploaded_text(filename: str, raw_bytes: bytes) -> Tuple[str, str]:
    """Validate and decode an uploaded .md or .txt document."""
    ext = Path(filename).suffix.lower()
    if ext not in {".md", ".txt"}:
        raise ValueError(f"Unsupported file type '{ext}'. Upload .md or .txt files only.")
    try:
        content = raw_bytes.decode("utf-8").strip()
    except UnicodeDecodeError as exc:
        raise ValueError(f"File '{filename}' is not valid UTF-8 text.") from exc
    if not content:
        raise ValueError(f"Uploaded file '{filename}' is empty.")
    return filename, content


class RAGAssistant:
    """End-to-end Retrieval-Augmented Generation assistant backed by FAISS and Gemini."""

    def __init__(
        self,
        embed_model_name: str = DEFAULT_EMBED_MODEL,
        llm_model_name: str = DEFAULT_LLM_MODEL,
        chunk_size: int = 45,
        overlap: int = 12,
        embedder: Optional[SentenceTransformer] = None,
    ) -> None:
        self.embed_model_name = embed_model_name
        self.llm_model_name = llm_model_name
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.embedder = embedder or SentenceTransformer(embed_model_name)
        self.chunks: List[Dict[str, str]] = []
        self.index: Optional[faiss.IndexFlatIP] = None
        self.sources: List[str] = []

    def index_documents(self, docs: Sequence[Tuple[str, str]]) -> int:
        """Chunk, embed, and store (source_name, text) pairs in a FAISS cosine index."""
        if not docs:
            raise ValueError("Cannot index an empty document list.")

        new_chunks: List[Dict[str, str]] = []
        seen_sources: List[str] = []
        for source_name, content in docs:
            pieces = chunk_words(content, chunk_size=self.chunk_size, overlap=self.overlap)
            if not pieces:
                continue
            seen_sources.append(source_name)
            for idx, piece in enumerate(pieces, start=1):
                new_chunks.append(
                    {
                        "chunk_id": f"{source_name}#c{idx}",
                        "source": source_name,
                        "text": piece,
                    }
                )

        if not new_chunks:
            raise ValueError("All provided documents were empty after whitespace cleanup.")

        vecs = self.embedder.encode(
            [c["text"] for c in new_chunks],
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).astype("float32")
        index = faiss.IndexFlatIP(vecs.shape[1])
        index.add(vecs)

        self.chunks = new_chunks
        self.sources = seen_sources
        self.index = index
        return len(new_chunks)

    def retrieve(
        self, query: str, top_k: int = 3, min_score: float = 0.25
    ) -> List[Dict[str, Any]]:
        """Return top_k chunks meeting min_score cosine similarity."""
        if self.index is None or not self.chunks:
            raise RuntimeError("No documents indexed yet. Call index_documents() first.")
        if not isinstance(query, str):
            raise TypeError(f"Expected str query, got {type(query).__name__}.")
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Question must not be empty or whitespace-only.")
        if not isinstance(top_k, int) or top_k <= 0:
            raise ValueError(f"top_k must be a positive integer, got {top_k}.")
        if not (0.0 <= float(min_score) <= 1.0):
            raise ValueError(f"min_score must be between 0.0 and 1.0, got {min_score}.")

        k = min(top_k, self.index.ntotal)
        q_vec = self.embedder.encode(
            [cleaned], normalize_embeddings=True, convert_to_numpy=True
        ).astype("float32")
        scores, idxs = self.index.search(q_vec, k)
        return [
            {**self.chunks[int(idx)], "score": round(float(score), 4)}
            for idx, score in zip(idxs[0], scores[0])
            if float(score) >= float(min_score)
        ]

    def _generate_grounded(self, question: str, hits: List[Dict[str, Any]]) -> Dict[str, Any]:
        api_key = load_api_key()
        client = genai.Client(api_key=api_key)
        context = "\n".join(f"[{h['chunk_id']}] {h['text']}" for h in hits)
        system_prompt = (
            "You are a concise, strict documentation assistant. "
            "Answer the question using ONLY the provided context chunks. "
            "Cite every claim inline with its exact bracketed chunk ID (e.g., [git_workflow.md#c1]). "
            "If the context does not contain the answer, say clearly that you don't know based on the provided documents."
        )
        user_prompt = f"Context:\n{context}\n\nQuestion: {question.strip()}"

        cfg = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.0,
        )
        t0 = time.perf_counter()
        response = None
        for attempt in range(1, 4):
            try:
                response = client.models.generate_content(
                    model=self.llm_model_name,
                    contents=user_prompt,
                    config=cfg,
                )
                break
            except (errors.ServerError, errors.ClientError) as exc:
                if getattr(exc, "code", None) in (429, 500, 503, 504) and attempt < 3:
                    time.sleep(2 * attempt)
                    continue
                raise
        latency_s = round(time.perf_counter() - t0, 3)
        usage = response.usage_metadata
        in_tok = int(usage.prompt_token_count or 0) if usage else 0
        out_tok = int(usage.candidates_token_count or 0) if usage else 0
        return {
            "text": (response.text or "").strip(),
            "latency_s": latency_s,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
        }

    def answer_question(
        self, question: str, top_k: int = 3, min_score: float = 0.25
    ) -> Dict[str, Any]:
        """Run full RAG flow with graceful 'I don't know' fallback."""
        hits = self.retrieve(question, top_k=top_k, min_score=min_score)
        if not hits:
            return {
                "question": question.strip(),
                "answer": (
                    "I don't know based on the provided documents. "
                    "No passages met the minimum relevance threshold — try rephrasing or uploading a relevant document."
                ),
                "sources": [],
                "top_score": 0.0,
                "fallback_used": True,
                "latency_s": 0.0,
                "input_tokens": 0,
                "output_tokens": 0,
            }

        gen = self._generate_grounded(question, hits)
        return {
            "question": question.strip(),
            "answer": gen["text"],
            "sources": hits,
            "top_score": hits[0]["score"],
            "fallback_used": False,
            "latency_s": gen["latency_s"],
            "input_tokens": gen["input_tokens"],
            "output_tokens": gen["output_tokens"],
        }
