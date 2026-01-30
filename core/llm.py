from __future__ import annotations

from typing import Optional
import urllib.request
import json

from langchain_ollama import ChatOllama

DEFAULT_MODEL = "llama3.1:8b"
DEFAULT_PORT = 11434


def _probe(url: str, timeout: float = 0.6) -> bool:
    """Return True if Ollama responds on /api/tags."""
    try:
        req = urllib.request.Request(url.rstrip("/") + "/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return False
            # Ensure it's JSON-ish
            data = json.loads(resp.read().decode("utf-8"))
            return isinstance(data, dict)
    except Exception:
        return False


def resolve_base_url(user_value: Optional[str] = None) -> str:
    """
    Pick a working Ollama base_url.
    Order:
      1) user_value if provided and reachable
      2) http://127.0.0.1:11434
      3) http://localhost:11434
      4) return user_value (even if unreachable) as last resort
    """
    candidates = []
    if user_value:
        candidates.append(user_value)
    candidates += [
        f"http://127.0.0.1:{DEFAULT_PORT}",
        f"http://localhost:{DEFAULT_PORT}",
    ]

    for c in candidates:
        if _probe(c):
            return c

    # last resort: if user provided something, keep it to show in error
    return user_value or f"http://127.0.0.1:{DEFAULT_PORT}"


def get_llm(*, temperature: float = 0.2, model: str = DEFAULT_MODEL, base_url: Optional[str] = None) -> ChatOllama:
    url = resolve_base_url(base_url)
    return ChatOllama(model=model, temperature=temperature, base_url=url)
