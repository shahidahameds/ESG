
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


# Model configuration
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
LOCAL_MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def load_embedding_model():
    """
    Load the local Sentence Transformer model if available.
    Otherwise download it from Hugging Face.

    The model is cached for reuse during the application session.
    """

    if LOCAL_MODEL_PATH.exists() and (LOCAL_MODEL_PATH / "config.json").exists():
        print(f"Loading local embedding model: {LOCAL_MODEL_PATH}")
        return SentenceTransformer(str(LOCAL_MODEL_PATH))

    print(f"Local model not found. Downloading: {MODEL_NAME}")

    return SentenceTransformer(MODEL_NAME)


def tokenize(text: str) -> list[str]:
    """Convert text into lowercase word tokens."""
    return re.findall(r"\b[a-z0-9]+\b", text.lower())


def hybrid_search(
    query: str,
    documents: list[dict[str, Any]],
    top_k: int = 10,
    min_semantic_similarity: float | None = None,
) -> list[dict[str, Any]]:
    """
    Hybrid retrieval using BM25, Sentence Transformers,
    FAISS and Reciprocal Rank Fusion.

    min_semantic_similarity is an optional cosine similarity
    filter. It is not an answer-confidence score.
    """

    if not query or not query.strip() or not documents or top_k <= 0:
        return []

    if min_semantic_similarity is not None:
        if not -1.0 <= min_semantic_similarity <= 1.0:
            raise ValueError(
                "min_semantic_similarity must be between -1 and 1."
            )

    valid_documents = []
    original_indices = []

    for index, document in enumerate(documents):
        text = str(document.get("text", ""))

        if text.strip():
            valid_documents.append(document)
            original_indices.append(index)

    if not valid_documents:
        return []

    texts = [
        str(document.get("text", ""))
        for document in valid_documents
    ]

    tokenized_documents = [tokenize(text) for text in texts]
    tokenized_query = tokenize(query)

    # A. BM25 retrieval
    bm25_ranking = []

    if tokenized_query and any(tokenized_documents):
        bm25 = BM25Okapi(tokenized_documents)
        bm25_scores = bm25.get_scores(tokenized_query)

        bm25_ranking = [
            int(index)
            for index in np.argsort(bm25_scores)[::-1]
            if bm25_scores[index] > 0
        ]

    # B. Semantic retrieval
    model = load_embedding_model()

    document_embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    query_embedding = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    document_embeddings = np.asarray(
        document_embeddings, dtype=np.float32
    )

    query_embedding = np.asarray(
        query_embedding, dtype=np.float32
    )

    index = faiss.IndexFlatIP(document_embeddings.shape[1])
    index.add(document_embeddings)

    semantic_scores, semantic_indices = index.search(
        query_embedding,
        len(valid_documents),
    )

    semantic_ranking = [
        int(index)
        for index in semantic_indices[0]
        if index >= 0
    ]

    semantic_similarity_by_index = {
        doc_index: float(semantic_scores[0, rank])
        for rank, doc_index in enumerate(semantic_ranking)
    }

    # C. Reciprocal Rank Fusion
    rrf_scores = {}
    rank_constant = 60

    for ranking in (bm25_ranking, semantic_ranking):
        for rank, document_index in enumerate(ranking, start=1):
            rrf_scores[document_index] = (
                rrf_scores.get(document_index, 0.0)
                + 1.0 / (rank_constant + rank)
            )

    bm25_ranks = {
        doc_index: rank
        for rank, doc_index in enumerate(bm25_ranking, start=1)
    }

    semantic_ranks = {
        doc_index: rank
        for rank, doc_index in enumerate(semantic_ranking, start=1)
    }

    # D. Optional semantic similarity filter
    eligible_indices = [
        doc_index
        for doc_index in rrf_scores
        if (
            min_semantic_similarity is None
            or semantic_similarity_by_index.get(doc_index, -1)
            >= min_semantic_similarity
        )
    ]

    ranked_indices = sorted(
        eligible_indices,
        key=lambda doc_index: rrf_scores[doc_index],
        reverse=True,
    )[:top_k]

    # E. Return evidence with original metadata
    results = []

    for document_index in ranked_indices:
        original_index = original_indices[document_index]
        result = dict(documents[original_index])

        result["hybrid_score"] = round(
            rrf_scores[document_index], 6
        )

        result["bm25_rank"] = bm25_ranks.get(document_index)
        result["semantic_rank"] = semantic_ranks.get(document_index)

        result["semantic_similarity"] = round(
            semantic_similarity_by_index[document_index], 6
        )

        results.append(result)

    return results
