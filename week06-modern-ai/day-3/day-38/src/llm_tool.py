"""Reusable Gemini LLM helper tool with .env key loading, JSON mode, and validation."""

import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

DEFAULT_MODEL = "gemini-3.5-flash-lite"

# Reference paid-tier rates ($ per 1M tokens) used only for cost-estimation exercises.
# Google AI Studio free-tier calls are billed at $0 within free quotas.
REF_INPUT_COST_PER_1M = 0.10
REF_OUTPUT_COST_PER_1M = 0.40


def load_api_key(env_path: Optional[Path] = None) -> str:
    """Load GEMINI_API_KEY from .env without ever printing or hardcoding it."""
    if env_path is None:
        # Walk up to find repo root .env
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
            "GEMINI_API_KEY is missing. Add it to your repo root .env file (never commit .env)."
        )
    return key


def estimate_cost_usd(input_tokens: int, output_tokens: int) -> float:
    """Estimate reference paid-equivalent cost in USD from token counts."""
    return (
        (input_tokens / 1_000_000) * REF_INPUT_COST_PER_1M
        + (output_tokens / 1_000_000) * REF_OUTPUT_COST_PER_1M
    )


def call_llm(
    prompt: str,
    system_instruction: Optional[str] = None,
    temperature: float = 0.2,
    json_mode: bool = False,
    model: str = DEFAULT_MODEL,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Call Gemini with input validation, latency tracking, and token usage reporting."""
    if not isinstance(prompt, str):
        raise TypeError(f"Expected str prompt, got {type(prompt).__name__}.")
    cleaned = prompt.strip()
    if not cleaned:
        raise ValueError("Prompt must not be empty or whitespace-only.")
    if not (0.0 <= float(temperature) <= 2.0):
        raise ValueError(f"Temperature must be between 0.0 and 2.0, got {temperature}.")

    resolved_key = api_key if api_key is not None else load_api_key()
    if not resolved_key.strip():
        raise EnvironmentError("GEMINI_API_KEY must not be empty.")

    client = genai.Client(api_key=resolved_key)
    cfg_kwargs: Dict[str, Any] = {"temperature": float(temperature)}
    if system_instruction:
        cfg_kwargs["system_instruction"] = system_instruction
    if json_mode:
        cfg_kwargs["response_mime_type"] = "application/json"

    t0 = time.perf_counter()
    max_retries = 3
    response = None
    for attempt in range(1, max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=cleaned,
                config=types.GenerateContentConfig(**cfg_kwargs),
            )
            break
        except (errors.ServerError, errors.ClientError) as exc:
            status = getattr(exc, "code", None)
            if status in (429, 500, 503, 504) and attempt < max_retries:
                time.sleep(2 * attempt)
                continue
            raise
    latency_s = time.perf_counter() - t0

    usage = response.usage_metadata
    in_tok = int(usage.prompt_token_count or 0) if usage else 0
    out_tok = int(usage.candidates_token_count or 0) if usage else 0

    return {
        "text": (response.text or "").strip(),
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "latency_s": round(latency_s, 3),
        "est_cost_usd": round(estimate_cost_usd(in_tok, out_tok), 6),
        "model": model,
    }


def classify_ticket(text: str, model: str = DEFAULT_MODEL) -> Dict[str, Any]:
    """Classify a customer support message into validated JSON."""
    system_prompt = (
        "You are a strict customer-support triage assistant. "
        "Return ONLY a JSON object with keys: "
        '"category" (one of: "billing", "bug", "feature_request", "praise"), '
        '"priority" (one of: "low", "medium", "high"), '
        '"summary" (max 15 words), '
        '"suggested_action" (max 15 words).'
    )
    result = call_llm(
        prompt=text,
        system_instruction=system_prompt,
        temperature=0.0,
        json_mode=True,
        model=model,
    )
    try:
        parsed = json.loads(result["text"])
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model returned invalid JSON: {result['text']}") from exc

    required = {"category", "priority", "summary", "suggested_action"}
    missing = required - set(parsed.keys())
    if missing:
        raise ValueError(f"JSON response missing required keys: {sorted(missing)}")

    result["parsed"] = parsed
    return result


def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python src/llm_tool.py "Your support message here"')
        sys.exit(1)
    message = " ".join(sys.argv[1:])
    res = classify_ticket(message)
    print(json.dumps(res["parsed"], indent=2))
    print(
        f"\n[model={res['model']} | tokens={res['input_tokens']}+{res['output_tokens']} "
        f"| latency={res['latency_s']}s | est_cost=${res['est_cost_usd']:.6f}]"
    )


if __name__ == "__main__":
    main()
