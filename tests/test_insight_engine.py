from app.services.insight_engine import build_paper_insights
from app.services.text_utils import cosine_similarity


def test_build_paper_insights_extracts_claims_and_methods():
    insights = build_paper_insights(
        "A Retrieval Benchmark for Agentic Systems",
        (
            "We introduce a benchmark for evaluating retrieval systems in agentic AI. "
            "Our approach uses a curated dataset and experiment suite. "
            "However, real-world deployment remains challenging."
        ),
    )

    assert insights["claims"]
    assert "benchmark" in insights["method_signals"]
    assert insights["limitations"]
    assert insights["key_terms"]


def test_cosine_similarity_prefers_related_text():
    related = cosine_similarity(
        "retrieval augmented generation benchmark evaluation",
        "benchmark for retrieval augmented generation systems",
    )
    unrelated = cosine_similarity(
        "retrieval augmented generation benchmark evaluation",
        "protein folding molecular dynamics wet lab assay",
    )

    assert related > unrelated
