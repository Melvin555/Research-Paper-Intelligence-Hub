from __future__ import annotations

from collections import Counter

from app.services.text_utils import split_sentences, tokenize, top_terms


METHOD_KEYWORDS = {
    "benchmark",
    "dataset",
    "evaluation",
    "experiment",
    "framework",
    "model",
    "optimization",
    "retrieval",
    "simulation",
    "training",
}

LIMITATION_MARKERS = (
    "however",
    "limitation",
    "limited",
    "challenge",
    "future work",
    "remain",
    "still",
    "although",
)

CLAIM_MARKERS = (
    "we propose",
    "we introduce",
    "we present",
    "we show",
    "we demonstrate",
    "we find",
    "results show",
    "our approach",
)


def build_paper_insights(title: str, abstract: str) -> dict:
    text = f"{title}. {abstract}"
    sentences = split_sentences(abstract)
    lowered_sentences = [(sentence, sentence.lower()) for sentence in sentences]

    claims = [
        sentence
        for sentence, lowered in lowered_sentences
        if any(marker in lowered for marker in CLAIM_MARKERS)
    ][:3]
    if not claims:
        claims = rank_sentences(abstract, limit=2)

    method_signals = sorted(set(token for token in tokenize(text) if token in METHOD_KEYWORDS))
    limitations = [
        sentence
        for sentence, lowered in lowered_sentences
        if any(marker in lowered for marker in LIMITATION_MARKERS)
    ][:3]

    terms = top_terms([text], limit=8)
    return {
        "claims": claims,
        "method_signals": method_signals,
        "limitations": limitations,
        "key_terms": terms,
        "summary": summarize(title, abstract),
    }


def rank_sentences(text: str, limit: int = 3) -> list[str]:
    sentences = split_sentences(text)
    if not sentences:
        return []

    token_counts = Counter(tokenize(text))
    scored = []
    for sentence in sentences:
        score = sum(token_counts[token] for token in tokenize(sentence))
        scored.append((score, sentence))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [sentence for _, sentence in scored[:limit]]


def summarize(title: str, abstract: str) -> str:
    ranked = rank_sentences(abstract, limit=2)
    if ranked:
        return " ".join(ranked)
    return title
