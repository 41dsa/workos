from unittest.mock import MagicMock, patch

from services.knowledge_service.embeddings import (
    cosine_similarity,
    embed_text,
    embedding_provider,
    keyword_score,
    mock_embed,
    siliconflow_embed,
)


def test_mock_embed_is_deterministic() -> None:
    left = mock_embed("X100 售后政策")
    right = mock_embed("X100 售后政策")
    assert left == right
    assert abs(sum(value * value for value in left) - 1.0) < 1e-6


def test_keyword_and_semantic_scores() -> None:
    assert keyword_score("X100 售后", "X100 售后政策质保 12 个月") >= 0.5
    query_vec = mock_embed("X100 售后政策")
    doc_vec = mock_embed("X100 整机质保与售后服务说明")
    assert cosine_similarity(query_vec, doc_vec) > 0.0


def test_embed_text_falls_back_to_mock_without_key(monkeypatch) -> None:
    monkeypatch.setenv("SILICONFLOW_API_KEY", "")
    from infrastructure.config.settings import get_settings

    get_settings.cache_clear()
    assert embedding_provider() == "mock"
    vector = embed_text("hello")
    assert len(vector) == 64
    get_settings.cache_clear()


def test_siliconflow_embed_parses_openai_shape(monkeypatch) -> None:
    monkeypatch.setenv("SILICONFLOW_API_KEY", "sk-test")
    monkeypatch.setenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1")
    monkeypatch.setenv("SILICONFLOW_EMBEDDING_MODEL", "Qwen/Qwen3-VL-Embedding-8B")
    from infrastructure.config.settings import get_settings

    get_settings.cache_clear()

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "data": [
            {"index": 0, "embedding": [0.1, 0.2, 0.3]},
            {"index": 1, "embedding": [0.4, 0.5, 0.6]},
        ]
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = None
    mock_client.post.return_value = mock_response

    with patch("services.knowledge_service.embeddings.httpx.Client", return_value=mock_client):
        vectors = siliconflow_embed(["a", "b"])

    assert vectors == [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
    call_kwargs = mock_client.post.call_args
    assert call_kwargs.args[0] == "https://api.siliconflow.cn/v1/embeddings"
    assert call_kwargs.kwargs["json"]["model"] == "Qwen/Qwen3-VL-Embedding-8B"
    assert call_kwargs.kwargs["json"]["input"] == ["a", "b"]
    assert call_kwargs.kwargs["headers"]["Authorization"] == "Bearer sk-test"
    get_settings.cache_clear()
