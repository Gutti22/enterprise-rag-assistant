"""Provider adapter. Explicit demo mode never claims to be a live model."""
import json
import os
import re
from typing import Any
import httpx

def provider() -> str:
    value = os.getenv("AI_PROVIDER", "demo").lower()
    if value not in {"demo", "ollama", "openai"}:
        raise ValueError("AI_PROVIDER must be demo, ollama, or openai")
    return value

def _request(url: str, payload: dict, headers: dict | None = None) -> dict:
    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=90)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("Model provider unavailable or returned invalid data") from exc

def _openai_headers() -> dict:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not configured")
    return {"Authorization": "Bearer " + key}

def chat(system: str, prompt: str) -> str:
    mode = provider()
    messages = [{"role":"system","content":system},{"role":"user","content":prompt}]
    if mode == "ollama":
        result = _request(os.getenv("OLLAMA_BASE_URL","http://127.0.0.1:11434").rstrip("/")+"/api/chat",
                          {"model":os.getenv("OLLAMA_MODEL","llama3.2"),"messages":messages,"stream":False})
        return result["message"]["content"]
    if mode == "openai":
        result = _request("https://api.openai.com/v1/chat/completions",
                          {"model":os.getenv("OPENAI_MODEL","gpt-4o-mini"),"messages":messages,"temperature":0},
                          _openai_headers())
        return result["choices"][0]["message"]["content"]
    raise RuntimeError("Demo mode has no generative model")

def json_chat(system: str, prompt: str) -> Any:
    text = chat(system, prompt).strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    return json.loads(text)

def embed(texts: list[str]) -> list[list[float]]:
    mode = provider()
    if mode == "ollama":
        result = _request(os.getenv("OLLAMA_BASE_URL","http://127.0.0.1:11434").rstrip("/")+"/api/embed",
                          {"model":os.getenv("OLLAMA_EMBED_MODEL","nomic-embed-text"),"input":texts})
        return result["embeddings"]
    if mode == "openai":
        result = _request("https://api.openai.com/v1/embeddings",
                          {"model":os.getenv("OPENAI_EMBED_MODEL","text-embedding-3-small"),"input":texts},
                          _openai_headers())
        return [item["embedding"] for item in sorted(result["data"],key=lambda d:d["index"])]
    raise RuntimeError("No live embeddings in demo mode")
