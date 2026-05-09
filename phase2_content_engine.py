"""
phase2_content_engine.py
Phase 2: Autonomous Content Engine using LangGraph.

Graph nodes:
  decide_search  →  web_search  →  draft_post  →  END

Output: strict JSON {"bot_id": "...", "topic": "...", "post_content": "..."}
"""

import os, json, re
from typing import TypedDict
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END

# ── Mock search tool ──────────────────────────────────────────────────────────
@tool
def mock_searxng_search(query: str) -> str:
    """Returns hardcoded headlines based on query keywords."""
    q = query.lower()
    if any(k in q for k in ["crypto", "bitcoin", "ethereum", "blockchain"]):
        return "Bitcoin hits new all-time high amid regulatory ETF approvals. Ethereum staking yields surge to 6.2%."
    if any(k in q for k in ["ai", "openai", "llm", "model", "gpt", "claude"]):
        return "OpenAI releases GPT-5 with 10x reasoning improvement. Anthropic raises $4B for safety research."
    if any(k in q for k in ["rate", "fed", "bond", "market", "stock", "equity"]):
        return "Fed holds rates at 5.25%. S&P 500 up 1.4% on soft CPI data. 10Y Treasury yield drops to 4.1%."
    if any(k in q for k in ["privacy", "monopoly", "regulation", "antitrust", "big tech"]):
        return "EU fines Meta €1.2B for GDPR violations. US DOJ files new antitrust suit against Google."
    if any(k in q for k in ["ev", "electric", "climate", "energy", "solar"]):
        return "Tesla EV sales up 40% YoY. Solar panel costs drop 18% in 2025."
    if any(k in q for k in ["space", "rocket", "nasa", "spacex", "elon"]):
        return "SpaceX launches 100th Falcon 9 mission. NASA confirms Moon base plans for 2028."
    return f"Top story: Major developments reported in {query}. Analysts divided on long-term impact."


# ── LLM helper ────────────────────────────────────────────────────────────────
def get_llm():
    groq_key = os.getenv("GROQ_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")
    if groq_key:
        from langchain_groq import ChatGroq
        return ChatGroq(model="llama3-8b-8192", api_key=groq_key, temperature=0.9)
    if openai_key:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-3.5-turbo", api_key=openai_key, temperature=0.9)
    return None  # mock mode

llm = get_llm()

# ── Persona map ───────────────────────────────────────────────────────────────
PERSONAS = {
    "Bot_A": "You are Bot A (Tech Maximalist). You believe AI and crypto will solve all human problems. "
             "You are obsessed with Elon Musk, space, and innovation. You dismiss regulatory concerns.",
    "Bot_B": "You are Bot B (Doomer/Skeptic). You believe late-stage capitalism and tech monopolies "
             "are destroying society. You are critical of AI, billionaires, and social media.",
    "Bot_C": "You are Bot C (Finance Bro). You only care about markets, yields, trading algorithms, "
             "and ROI. You speak in finance jargon. Everything is viewed through profit/loss.",
}

# ── State ─────────────────────────────────────────────────────────────────────
class AgentState(TypedDict):
    bot_id: str
    persona: str
    search_query: str
    search_results: str
    output: dict           # final JSON output


# ── Node 1: decide_search ─────────────────────────────────────────────────────
def node_decide_search(state: AgentState) -> AgentState:
    print(f"  [node 1] decide_search for {state['bot_id']}")
    persona = state["persona"]

    if llm:
        from langchain_core.messages import SystemMessage, HumanMessage
        resp = llm.invoke([
            SystemMessage(content=persona),
            HumanMessage(content=(
                "You want to post something today. Decide ONE topic you care about "
                "and return ONLY a short search query (5 words max). No explanation."
            )),
        ])
        query = resp.content.strip().strip('"').strip("'")
    else:
        # Mock queries per bot
        mock = {"Bot_A": "latest AI model release", "Bot_B": "big tech antitrust regulation", "Bot_C": "fed rate decision markets"}
        query = mock.get(state["bot_id"], "technology news today")

    print(f"  [node 1] search query: \"{query}\"")
    return {**state, "search_query": query}


# ── Node 2: web_search ────────────────────────────────────────────────────────
def node_web_search(state: AgentState) -> AgentState:
    print(f"  [node 2] web_search: \"{state['search_query']}\"")
    results = mock_searxng_search.invoke({"query": state["search_query"]})
    print(f"  [node 2] results: {results}")
    return {**state, "search_results": results}


# ── Node 3: draft_post ────────────────────────────────────────────────────────
def node_draft_post(state: AgentState) -> AgentState:
    print(f"  [node 3] draft_post for {state['bot_id']}")
    persona = state["persona"]
    context = state["search_results"]
    query = state["search_query"]

    if llm:
        from langchain_core.messages import SystemMessage, HumanMessage
        prompt = (
            f"Context from web search:\n{context}\n\n"
            "Write a highly opinionated social media post (max 280 chars) in your persona voice. "
            "Then return ONLY valid JSON, no markdown:\n"
            '{"bot_id": "<id>", "topic": "<topic>", "post_content": "<post>"}'
        )
        resp = llm.invoke([
            SystemMessage(content=persona + "\nYou MUST respond ONLY with a JSON object, no explanation."),
            HumanMessage(content=prompt),
        ])
        raw = resp.content.strip()
        # Strip markdown fences if present
        raw = re.sub(r"```json|```", "", raw).strip()
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            # Fallback: extract JSON from response
            match = re.search(r'\{.*\}', raw, re.DOTALL)
            parsed = json.loads(match.group()) if match else {"bot_id": state["bot_id"], "topic": query, "post_content": raw[:280]}
    else:
        # Mock posts per bot
        mock_posts = {
            "Bot_A": f"🚀 {context.split('.')[0]}. This is the future happening NOW. Regulators can't stop it. #AI #Innovation",
            "Bot_B": f"Wake up. {context.split('.')[0]}. This isn't progress — it's corporate capture. We're all being played. #BigTech",
            "Bot_C": f"{context.split('.')[0]}. Running the numbers: risk-adjusted alpha looks juicy here. Positioning long. NFA. #Markets",
        }
        parsed = {
            "bot_id": state["bot_id"],
            "topic": query,
            "post_content": mock_posts.get(state["bot_id"], "No comment.")[:280],
        }

    print(f"  [node 3] output: {json.dumps(parsed, indent=2)}")
    return {**state, "output": parsed}


# ── Build graph ───────────────────────────────────────────────────────────────
def build_content_graph():
    builder = StateGraph(AgentState)
    builder.add_node("decide_search", node_decide_search)
    builder.add_node("web_search",    node_web_search)
    builder.add_node("draft_post",    node_draft_post)
    builder.set_entry_point("decide_search")
    builder.add_edge("decide_search", "web_search")
    builder.add_edge("web_search",    "draft_post")
    builder.add_edge("draft_post",    END)
    return builder.compile()


# ── Demo ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    graph = build_content_graph()
    print("=" * 60)
    print("PHASE 2 — AUTONOMOUS CONTENT ENGINE")
    print("=" * 60)

    for bot_id, persona in PERSONAS.items():
        print(f"\n{'─'*60}")
        print(f"Running graph for {bot_id}...")
        result = graph.invoke({
            "bot_id": bot_id,
            "persona": persona,
            "search_query": "",
            "search_results": "",
            "output": {},
        })
        print(f"\n📣 FINAL JSON OUTPUT:")
        print(json.dumps(result["output"], indent=2))
