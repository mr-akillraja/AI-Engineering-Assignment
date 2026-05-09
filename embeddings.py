"""
embeddings.py
Offline hash-based embedder (no model download needed).
Swap __call__ body for SentenceTransformer when online.
"""
import hashlib, numpy as np
from chromadb import EmbeddingFunction, Documents, Embeddings

def _embed(text: str, dim: int = 128) -> list[float]:
    text = text.lower()
    vec = np.zeros(dim)
    words = text.split()
    for w in words:
        vec[int(hashlib.sha256(w.encode()).hexdigest(), 16) % dim] += 1.0
    for i in range(len(words) - 1):
        bigram = words[i] + "_" + words[i+1]
        vec[int(hashlib.sha256(bigram.encode()).hexdigest(), 16) % dim] += 0.5
    n = np.linalg.norm(vec)
    return (vec / n if n > 0 else vec).tolist()

class HashEmbedder(EmbeddingFunction):
    def __init__(self, dim: int = 128): self.dim = dim
    def __call__(self, input: Documents) -> Embeddings:
        return [_embed(t, self.dim) for t in input]

embedder = HashEmbedder()
