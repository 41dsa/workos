from __future__ import annotations

import hashlib
import logging
import math
import re
from typing import Any

import httpx

logger = logging.getLogger(__name__)

EMBEDDING_DIM = 64
_TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in _TOKEN_RE.findall(text or "")]


def mock_embed(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Deterministic local embedding so hybrid search works without external LLM."""
    vector = [0.0] * dim
    tokens = tokenize(text)
    if not tokens:
        return vector
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        for index in range(dim):
            vector[index] += ((digest[index % len(digest)] / 255.0) * 2.0) - 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def cosine_similarity(left: list[float] | None, right: list[float] | None) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return sum(a * b for a, b in zip(left, right, strict=True))


def keyword_score(query: str, content: str) -> float:
    query_tokens = set(tokenize(query))
    content_tokens = set(tokenize(content))
    if not query_tokens or not content_tokens:
        return 0.0
    overlap = query_tokens & content_tokens
    return len(overlap) / len(query_tokens)


def _siliconflow_configured() -> tuple[str, str, str] | None:
    from infrastructure.config.settings import get_settings

    settings = get_settings()
    api_key = (settings.siliconflow_api_key or "").strip()
    if not api_key:
        return None
    base = (settings.siliconflow_base_url or "https://api.siliconflow.cn/v1").rstrip("/")
    model = (settings.siliconflow_embedding_model or "Qwen/Qwen3-VL-Embedding-8B").strip()
    return api_key, base, model


def _parse_embedding_payload(data: Any, expected: int) -> list[list[float]]:
    if not isinstance(data, dict):
        raise ValueError("embedding response is not an object")
    items = data.get("data")
    if not isinstance(items, list) or not items:
        raise ValueError("embedding response missing data[]")
    vectors: list[list[float]] = []
    # OpenAI-compatible: data items may be unordered; sort by index when present
    ordered = sorted(
        items,
        key=lambda item: int(item.get("index", 0)) if isinstance(item, dict) else 0,
    )
    for item in ordered:
        if not isinstance(item, dict):
            continue
        embedding = item.get("embedding")
        if not isinstance(embedding, list) or not embedding:
            continue
        vectors.append([float(value) for value in embedding])
    if len(vectors) != expected:
        raise ValueError(f"expected {expected} embeddings, got {len(vectors)}")
    return vectors


def siliconflow_embed(texts: list[str]) -> list[list[float]]:
    """Call SiliconFlow OpenAI-compatible /embeddings. Raises on failure."""
    configured = _siliconflow_configured()
    if configured is None:
        raise RuntimeError("SILICONFLOW_API_KEY not configured")
    api_key, base, model = configured
    payload_input: str | list[str]
    if len(texts) == 1:
        payload_input = texts[0]
    else:
        payload_input = texts
    url = f"{base}/embeddings"
    # trust_env=False：避免本机 HTTP(S)_PROXY 对 api.siliconflow.cn 返回 403
    with httpx.Client(timeout=60.0, trust_env=False) as client:
        response = client.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={"input": payload_input, "model": model},
        )
    if response.status_code >= 400:
        raise RuntimeError(
            f"SiliconFlow embeddings HTTP {response.status_code}: {response.text[:500]}"
        )
    return _parse_embedding_payload(response.json(), expected=len(texts))


def embed_text(text: str) -> list[float]:
    """Prefer SiliconFlow when key is set; otherwise local mock_embed."""
    return embed_texts([text])[0]


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    if _siliconflow_configured() is None:
        return [mock_embed(item) for item in texts]
    try:
        return siliconflow_embed(texts)
    except Exception as exc:  # noqa: BLE001
        logger.warning("SiliconFlow embedding failed, fallback to mock_embed: %s", exc)
        return [mock_embed(item) for item in texts]


def embedding_provider() -> str:
    return "siliconflow" if _siliconflow_configured() is not None else "mock"
