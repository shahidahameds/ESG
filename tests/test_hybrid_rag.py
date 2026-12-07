
from rag.retrieval import hybrid_search


def test_hybrid_search_returns_relevant_evidence():
    documents = [
        {
            "text": "The company reduced its greenhouse gas emissions.",
            "source_file": "report.pdf",
            "source_reference": "Page 10",
        },
        {
            "text": "Renewable electricity accounted for 79% of energy usage.",
            "source_file": "report.pdf",
            "source_reference": "Page 20",
        },
        {
            "text": "The organisation increased employee training hours.",
            "source_file": "report.pdf",
            "source_reference": "Page 30",
        },
    ]

    results = hybrid_search(
        query="renewable energy consumption",
        documents=documents,
        top_k=2,
    )

    assert len(results) == 2
    assert results[0]["source_reference"] == "Page 20"
    assert "hybrid_score" in results[0]
    assert "semantic_rank" in results[0]
    assert "bm25_rank" in results[0]


def test_hybrid_search_handles_empty_documents():
    results = hybrid_search(
        query="carbon emissions",
        documents=[],
    )

    assert results == []
