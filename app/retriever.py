from __future__ import annotations

import chromadb

from app.config import settings
from app.embedder import embed_one
from app.ingestion import COLLECTION_NAME

_chroma_client: chromadb.PersistentClient | None = None


def _get_collection() -> chromadb.Collection:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=str(settings.chroma_db_dir))
    return _chroma_client.get_or_create_collection(COLLECTION_NAME)


def retrieve(query: str, client_id: str, top_k: int | None = None) -> list[dict]:
    """
    Search ChromaDB for chunks relevant to the query, filtered by client_id.

    ChromaDB's .query() accepts batches of queries, so results are list-of-lists:
      results["documents"] = [[chunk1, chunk2, ...]]  ← outer list = one entry per query
      results["documents"][0] = [chunk1, chunk2, ...]  ← all top_k chunks for our single query

    Returns a list of dicts: {text, source, score}
    """
    k = top_k or settings.top_k_results
    query_embedding = embed_one(query)

    collection = _get_collection()
    results = collection.query(
        query_embeddings=[query_embedding],  # list of 1 query → results will be list of 1
        n_results=k,
        where={"client_id": client_id},
        include=["documents", "metadatas", "distances"],
    )

    # [0] unwraps the first (and only) query's result set — all k chunks are here
    chunks = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        chunks.append(
            {
                "text": doc,
                "source": meta.get("source", "unknown"),
                "score": round(1 - dist, 4),  # cosine similarity (higher = better)
            }
        )
    return chunks
