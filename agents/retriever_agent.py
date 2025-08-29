import requests
from typing import Dict, Any


BASE = "http://127.0.0.1:8000"


def build_context_pack(question: str, k: int = 10) -> Dict[str, Any]:
    # Try search first
    r = requests.post(f"{BASE}/tools/search_tasks", json={"query": question, "k": k})
    r.raise_for_status()
    hits = r.json().get("hits", [])


    # Also list a few open tasks to provide broader context
    r2 = requests.post(f"{BASE}/tools/list_tasks", json={"status": "open", "limit": 10})
    r2.raise_for_status()
    open_tasks = r2.json().get("tasks", [])


    # Normalize a small source block for the analyst
    def fmt_task(t):
        tags = ("["+", ".join(t.get("tags", []))+ "]") if t.get("tags") else ""
        return f"[{t['id']}] {t['title']} — due: {t.get('due') or 'none'} {tags} — notes: {(t.get('notes') or '')[:140]}"


    source_lines = []
    for h in hits[:5]:
        source_lines.append(f"[{h['id']}] {h['title']} — snippet: {(h.get('snippet') or '')[:140]}")
    # supplement with a few open tasks if needed
    if len(source_lines) < 5:
        for t in open_tasks:
            source_lines.append(fmt_task(t))
            if len(source_lines) >= 5:
                break


    return {
    "question": question,
    "sources": source_lines,
    "ids": [h["id"] for h in hits]
    }