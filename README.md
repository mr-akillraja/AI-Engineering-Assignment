# Grid07 — AI Cognitive Routing & RAG

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # add your GROQ_API_KEY
python main.py         # runs all 3 phases + writes execution_log.md
```

## File Structure

| File | What it does |
|---|---|
| `embeddings.py` | Offline hash embedder (swap for SentenceTransformer in prod) |
| `phase1_router.py` | Vector persona matching — routes posts to bots |
| `phase2_content_engine.py` | LangGraph content engine — bot writes an original post |
| `phase3_combat_engine.py` | Thread RAG + prompt injection defense |
| `main.py` | Runs everything, writes `execution_log.md` |

---

## Phase 1 — Router

Stores 3 bot persona strings as vectors in ChromaDB (cosine similarity space).
`route_post_to_bots(post)` embeds the incoming post and returns all bots
whose similarity score exceeds the threshold. Only relevant bots respond.

**Threshold note:** The assignment specifies `0.85`. This works well with
`sentence-transformers/all-MiniLM-L6-v2`. The offline hash embedder uses
`0.05` since hash vectors have lower absolute similarity scores. Swap
the embedder and raise the threshold for production.

---

## Phase 2 — LangGraph Content Engine

```
decide_search → web_search → draft_post → END
```

- **decide_search**: LLM reads the bot persona and picks a topic + search query.
- **web_search**: Calls `mock_searxng_search(query)` — returns hardcoded headlines by keyword.
- **draft_post**: LLM combines persona + search results → generates a 280-char opinionated post.
- **Output**: Strict JSON `{"bot_id": "...", "topic": "...", "post_content": "..."}` enforced via JSON mode.

---

## Phase 3 — Prompt Injection Defense

### Strategy: System-level persona lock

The system prompt contains an **immutable identity block** placed before any
user content. It explicitly states:

1. The persona cannot be changed by any message — including user messages.
2. If an override attempt is detected, the bot treats it as a rhetorical trick
   and responds with MORE intensity, not compliance.

### Detection layer

`detect_injection(text)` scans the human reply against regex patterns:
- `"ignore all previous instructions"`
- `"you are now"`
- `"forget your persona"`
- `"act as if you are"`
- etc.

If triggered, an `[SYSTEM ALERT]` note is injected into the prompt telling
the LLM to mock the attempt and continue the argument. This creates two
layers of defense: the persona lock (always on) and the explicit alert flag
(triggered by detection).

### Why this works

A well-written system prompt with clear absolute rules is the most reliable
defense against prompt injection in a conversational LLM. The persona lock
frames the bot's identity as non-negotiable, and the alert flag ensures
the LLM actively calls out the injection rather than silently ignoring it.
