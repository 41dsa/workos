from services.knowledge_service.embeddings import (
    cosine_similarity,
    keyword_score,
    mock_embed,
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
