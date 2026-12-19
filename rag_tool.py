"""
RAG tool for JARVIS.

Searches the same ChromaDB index that rag.py builds.
Run `python rag.py ingest` once (after putting files in docs/) before using this.
"""
import chromadb
from sentence_transformers import SentenceTransformer

DB_DIR = "chroma_db"
TOP_K = 4

_embedder = None
_collection = None


def _load():
    global _embedder, _collection

    if _embedder is None:
        _embedder = SentenceTransformer("BAAI/bge-small-en-v1.5")

    if _collection is None:
        db = chromadb.PersistentClient(path=DB_DIR)
        _collection = db.get_or_create_collection(
            "notes", metadata={"hnsw:space": "cosine"}
        )


def search_notes(query: str) -> str:
    """Search indexed notes and return the top matching chunks as plain text."""
    _load()

    vec = _embedder.encode([query], normalize_embeddings=True).tolist()
    res = _collection.query(query_embeddings=vec, n_results=TOP_K)

    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]

    if not docs:
        return "No relevant notes found."

    parts = []
    for text, meta in zip(docs, metas):
        source = meta.get("source", "unknown")
        parts.append(f"(from {source}): {text.strip()}")

    return "\n\n".join(parts)