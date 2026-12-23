# LLM & RAG API Policy

All LLM API keys (such as `GEMINI_API_KEY`) must be stored inside the local `.env` file and loaded via `python-dotenv`. Never hardcode secrets in source code, print them in notebook outputs, or commit `.env` to Git.

Use `gemini-3.5-flash-lite` for fast, free-tier development tasks and enable `response_mime_type="application/json"` whenever downstream Python code expects structured output.

Wrap API calls with retry backoff (up to 3 attempts) to handle transient HTTP `429` rate limits and `503` high-demand server errors gracefully.

For RAG pipelines, always enforce a minimum similarity threshold (`min_score`) and return an honest fallback message without calling the LLM when no relevant context is retrieved.
