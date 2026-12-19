"""
Personal RAG Assistant (starter)

Setup:
  pip install anthropic chromadb sentence-transformers pypdf
  export ANTHROPIC_API_KEY="your-key"

Use:
  1. Apni files (.txt, .md, .pdf) "docs/" folder mein daalo
  2. python rag.py ingest      -> files index hongi
  3. python rag.py chat        -> sawaal poochho
"""
import sys
from pathlib import Path

import anthropic
import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

DOCS_DIR = Path("docs")
DB_DIR = "chroma_db"
CHUNK_SIZE = 800      # characters (~200 tokens)
OVERLAP = 150
TOP_K = 5
MODEL = "claude-sonnet-5"

embedder = SentenceTransformer("BAAI/bge-small-en-v1.5")  # multilingual chahiye to "BAAI/bge-m3"
db = chromadb.PersistentClient(path=DB_DIR)
collection = db.get_or_create_collection("notes", metadata={"hnsw:space": "cosine"})


def read_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def chunk(text: str):
    step = CHUNK_SIZE - OVERLAP
    return [text[i:i + CHUNK_SIZE] for i in range(0, len(text), step) if text[i:i + CHUNK_SIZE].strip()]


def ingest():
    files = [p for p in DOCS_DIR.rglob("*") if p.suffix.lower() in {".txt", ".md", ".pdf"}]
    if not files:
        print("docs/ folder mein koi file nahi mili.")
        return
    for path in files:
        chunks = chunk(read_file(path))
        if not chunks:
            continue
        ids = [f"{path}:{i}" for i in range(len(chunks))]
        vectors = embedder.encode(chunks, normalize_embeddings=True).tolist()
        collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=vectors,
            metadatas=[{"source": str(path)} for _ in chunks],
        )
        print(f"Indexed {path} ({len(chunks)} chunks)")


def retrieve(question: str):
    vec = embedder.encode([question], normalize_embeddings=True).tolist()
    res = collection.query(query_embeddings=vec, n_results=TOP_K)
    return list(zip(res["documents"][0], [m["source"] for m in res["metadatas"][0]]))


def answer(client, question: str) -> str:
    hits = retrieve(question)
    context = "\n\n".join(f"[{i + 1}] (source: {src})\n{text}" for i, (text, src) in enumerate(hits))
    prompt = (
        "Neeche diye context se hi jawab do. Agar jawab context mein nahi hai, "
        "to saaf bolo 'mujhe notes mein nahi mila'. Jawab ke end mein sources [1], [2] "
        "ke roop mein cite karo.\n\n"
        f"Context:\n{context}\n\nSawaal: {question}"
    )
    msg = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text


def chat():
    client = anthropic.Anthropic()
    print("RAG assistant ready. 'exit' likhkar bahar niklo.")
    while True:
        q = input("\nTum: ").strip()
        if q.lower() in {"exit", "quit", ""}:
            break
        print("\nAssistant:", answer(client, q))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "chat"
    ingest() if cmd == "ingest" else chat()