"""Basic RAG: PDF -> page text -> chunks -> Sentence Transformer embeddings -> ChromaDB -> retrieval."""
import os
import uuid

import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

EMBED_MODEL = "all-MiniLM-L6-v2"
_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def extract_pages(pdf_path):
    """Return [{'page': n, 'text': ...}] keeping 1-based page numbers."""
    reader = PdfReader(pdf_path)
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append({"page": i, "text": " ".join(text.split())})
    return pages


def chunk_pages(pages, source, size=700, overlap=100):
    """Split each page into overlapping character chunks; each chunk keeps its source and page."""
    chunks = []
    for p in pages:
        text, start = p["text"], 0
        while start < len(text):
            chunks.append({"text": text[start:start + size], "source": source, "page": p["page"]})
            start += size - overlap
    return chunks


class RAGStore:
    def __init__(self, persist_dir=None):
        client = chromadb.PersistentClient(path=persist_dir) if persist_dir else chromadb.EphemeralClient()
        self.collection = client.get_or_create_collection(f"educrew_{uuid.uuid4().hex[:8]}")

    def add_pdf(self, pdf_path, source=None):
        source = source or os.path.basename(pdf_path)
        pages = extract_pages(pdf_path)
        chunks = chunk_pages(pages, source)
        if not chunks:
            raise ValueError("No extractable text found in the PDF.")
        embeddings = get_model().encode([c["text"] for c in chunks]).tolist()
        self.collection.add(
            ids=[f"{source}-{i}" for i in range(len(chunks))],
            documents=[c["text"] for c in chunks],
            embeddings=embeddings,
            metadatas=[{"source": c["source"], "page": c["page"]} for c in chunks],
        )
        return pages, chunks

    def retrieve(self, query, k=5):
        emb = get_model().encode([query]).tolist()
        res = self.collection.query(query_embeddings=emb, n_results=min(k, self.collection.count()))
        return [
            {"text": d, "source": m["source"], "page": m["page"], "distance": round(dist, 3)}
            for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
        ]


def format_passages(passages):
    """Numbered passages with citations, given to the agents as their only evidence."""
    return "\n\n".join(
        f"[P{i}] ({p['source']}, page {p['page']}): {p['text']}" for i, p in enumerate(passages, start=1)
    )
