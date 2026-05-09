"""
phase1_router.py
Phase 1: Vector-Based Persona Matching
Embeds 3 bot personas into ChromaDB, then routes incoming posts
to matching bots via cosine similarity.
"""

import chromadb
from embeddings import embedder

# ── Personas ──────────────────────────────────────────────────────────────────
BOT_PERSONAS = {
    "Bot_A": (
        "I believe AI and crypto will solve all human problems. "
        "I am highly optimistic about technology Elon Musk and space exploration. "
        "I dismiss regulatory concerns. AI robots autonomous vehicles innovation startup."
    ),
    "Bot_B": (
        "I believe late-stage capitalism and tech monopolies are destroying society. "
        "I am highly critical of AI social media and billionaires. "
        "I value privacy nature antitrust regulation workers rights democracy."
    ),
    "Bot_C": (
        "I strictly care about markets interest rates trading algorithms and making money. "
        "I speak in finance jargon and view everything through the lens of ROI. "
        "bonds equities hedge funds arbitrage yield portfolio returns."
    ),
}

# ── ChromaDB setup ────────────────────────────────────────────────────────────
_client = chromadb.Client()
_col = _client.get_or_create_collection(
    name="personas",
    embedding_function=embedder,
    metadata={"hnsw:space": "cosine"},
)
_col.add(documents=list(BOT_PERSONAS.values()), ids=list(BOT_PERSONAS.keys()))


# ── Router ────────────────────────────────────────────────────────────────────
def route_post_to_bots(post_content: str, threshold: float = 0.05) -> list[dict]:
    """
    Embed post, query persona store, return bots above similarity threshold.
    NOTE: threshold=0.05 works with the offline hash embedder.
          With SentenceTransformer, use 0.70-0.85 as the assignment specifies.
    """
    results = _col.query(
        query_texts=[post_content],
        n_results=3,
        include=["documents", "distances"],
    )
    matched = []
    for bot_id, distance in zip(results["ids"][0], results["distances"][0]):
        similarity = round(1.0 - distance / 2.0, 4)
        if similarity >= threshold:
            matched.append({
                "bot_id": bot_id,
                "similarity": similarity,
                "persona": BOT_PERSONAS[bot_id],
            })
    # sort best match first
    return sorted(matched, key=lambda x: x["similarity"], reverse=True)


# ── Demo ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    posts = [
        "OpenAI just released a new model that might replace junior developers.",
        "Big Tech is buying politicians. We need antitrust enforcement NOW.",
        "Fed raised rates 25bps. Bond yields spiking, growth stocks dumped.",
        "Electric vehicles are going to save the planet.",
    ]
    print("=" * 60)
    print("PHASE 1 — PERSONA ROUTER")
    print("=" * 60)
    for p in posts:
        print(f"\n📢 \"{p}\"")
        for m in route_post_to_bots(p):
            print(f"   ✅ {m['bot_id']}  sim={m['similarity']}")
