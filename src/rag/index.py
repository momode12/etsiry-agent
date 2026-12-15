import hashlib
import json
from dataclasses import asdict

import numpy as np

from src.config import (CORPUS_DIR, DATA_DIR, EMBED_MODEL, INDEX_PATH,
                        SIMILARITY_THRESHOLD, TOP_K, get_client)
from src.rag.chunking import chunk_document

_cache = {}


def _corpus_hash(files) -> str:
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode("utf-8"))
        h.update(f.read_bytes())
    return h.hexdigest()


def _embed(texts, batch_size: int = 16) -> np.ndarray:
    client = get_client()
    vectors = []
    for i in range(0, len(texts), batch_size):
        resp = client.embeddings.create(model=EMBED_MODEL, input=texts[i:i + batch_size])
        vectors.extend(d.embedding for d in resp.data)
    m = np.array(vectors, dtype=np.float32)
    return m / np.linalg.norm(m, axis=1, keepdims=True)  # normalisé : produit scalaire = cosinus


def build_index(force: bool = False) -> dict:
    files = sorted(CORPUS_DIR.glob("*.md"))
    h = _corpus_hash(files)

    if INDEX_PATH.exists() and not force:
        data = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        if data.get("hash") == h and data.get("model") == EMBED_MODEL:
            return data  # cache valide : aucun appel API

    chunks = []
    for f in files:
        chunks.extend(chunk_document(f.name, f.read_text(encoding="utf-8")))

    embeddings = _embed([c.text for c in chunks])
    data = {
        "hash": h,
        "model": EMBED_MODEL,
        "chunks": [asdict(c) for c in chunks],
        "embeddings": embeddings.tolist(),
    }
    DATA_DIR.mkdir(exist_ok=True)
    INDEX_PATH.write_text(json.dumps(data), encoding="utf-8")
    return data


def _get_index():
    if "idx" not in _cache:
        data = build_index()
        _cache["idx"] = (data["chunks"], np.array(data["embeddings"], dtype=np.float32))
    return _cache["idx"]


def search(query: str, k: int = TOP_K):
    """Top-k brut avec scores (sert aussi à calibrer le seuil)."""
    chunks, matrix = _get_index()
    q = _embed([query])[0]
    scores = matrix @ q
    order = np.argsort(-scores)[:k]
    return [{**chunks[i], "score": round(float(scores[i]), 4)} for i in order]


def retrieve(query: str, k: int = TOP_K, threshold: float = SIMILARITY_THRESHOLD):
    """Top-k filtré par le seuil de similarité. Liste vide = hors corpus."""
    return [h for h in search(query, k) if h["score"] >= threshold]
