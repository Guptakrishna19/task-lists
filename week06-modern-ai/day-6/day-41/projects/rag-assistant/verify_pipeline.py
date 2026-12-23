"""End-to-end verification script for the RAG Documentation Assistant backend."""

import json
from pathlib import Path

from rag_engine import RAGAssistant, load_docs_from_dir, parse_uploaded_text


def main() -> None:
    docs_dir = Path(__file__).resolve().parent / "docs"
    docs = load_docs_from_dir(docs_dir)
    assistant = RAGAssistant()
    chunk_count = assistant.index_documents(docs)
    print(f"Indexed {len(assistant.sources)} docs -> {chunk_count} chunks\n")

    print("=== Normal Queries ===")
    normal_questions = [
        "How do I fix PyTorch's missing vcruntime140_1.dll error on Windows?",
        "What files should never be committed to Git?",
        "How should I handle HTTP 429 or 503 API errors?",
    ]
    normal_results = []
    for q in normal_questions:
        res = assistant.answer_question(q, top_k=3, min_score=0.25)
        normal_results.append(res)
        print(f"Q: {q}")
        print(f"A: {res['answer']}")
        cites = ", ".join(f"{s['chunk_id']} ({s['score']:.3f})" for s in res["sources"])
        print(f"Sources: {cites} | fallback={res['fallback_used']} | {res['latency_s']}s | {res['input_tokens']}+{res['output_tokens']} tok\n")

    print("=== Edge & Error Cases ===")
    edge_summary = {}

    fb = assistant.answer_question("What is the best recipe for chocolate cake?", top_k=3, min_score=0.25)
    print("1. Off-topic query -> fallback_used:", fb["fallback_used"], "| tokens:", f"{fb['input_tokens']}+{fb['output_tokens']}")
    print("   Answer:", fb["answer"])
    edge_summary["off_topic_fallback"] = fb

    for label, fn in [
        ("empty_query", lambda: assistant.answer_question("   ")),
        ("invalid_top_k", lambda: assistant.answer_question("git", top_k=0)),
        ("empty_upload", lambda: parse_uploaded_text("blank.md", b"   ")),
        ("bad_upload_ext", lambda: parse_uploaded_text("notes.exe", b"abc")),
    ]:
        try:
            fn()
        except ValueError as err:
            print(f"{label} caught (ValueError): {err}")
            edge_summary[label] = str(err)

    out_path = Path(__file__).resolve().parent / "verification_results.json"
    out_path.write_text(
        json.dumps({"normal": normal_results, "edge_cases": edge_summary}, indent=2),
        encoding="utf-8",
    )
    print(f"\nSaved verification results to {out_path.name}")


if __name__ == "__main__":
    main()
