# client_demo/notion_history.py
import argparse
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from notion_client import Client

load_dotenv()

NOTION_TOKEN = os.environ.get("NOTION_TOKEN")
NOTION_QA_DB_ID = os.environ.get("NOTION_QA_DB_ID")


def _plain_title(prop: Dict[str, Any]) -> str:
    # Notion title property
    parts = prop.get("title", [])
    return "".join(p.get("plain_text", "") for p in parts).strip()


def _plain_rich_text(prop: Dict[str, Any]) -> str:
    # Notion rich_text property
    parts = prop.get("rich_text", [])
    return "".join(p.get("plain_text", "") for p in parts).strip()


def _plain_date(prop: Dict[str, Any]) -> Optional[str]:
    dt = prop.get("date")
    if not dt:
        return None
    return dt.get("start")


def _multi_select_names(prop: Dict[str, Any]) -> List[str]:
    return [o.get("name", "") for o in prop.get("multi_select", []) if o.get("name")]


def _shorten(s: str, n: int = 160) -> str:
    s = (s or "").strip().replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def build_filter(args: argparse.Namespace) -> Dict[str, Any]:
    """Build a Notion filter for Question / Tags / Created At."""
    filters: List[Dict[str, Any]] = []

    if args.query:
        filters.append({
            "property": "Question",
            "title": {"contains": args.query}
        })

    if args.tag:
        filters.append({
            "property": "Tags",
            "multi_select": {"contains": args.tag}
        })

    if args.since:
        # Expect YYYY-MM-DD
        filters.append({
            "property": "Created At",
            "date": {"on_or_after": args.since}
        })

    if not filters:
        return {}  # no filter

    # AND them together
    return {"and": filters}


def fetch_recent(limit: int, flt: Dict[str, Any]) -> List[Dict[str, Any]]:
    if not NOTION_TOKEN or not NOTION_QA_DB_ID:
        raise SystemExit(
            "Missing NOTION_TOKEN or NOTION_QA_DB_ID. Set them in your environment or .env."
        )

    client = Client(auth=NOTION_TOKEN)

    # We’ll sort descending by Created At; fall back to last_edited_time
    sorts = [{"property": "Created At", "direction": "descending"}]

    collected: List[Dict[str, Any]] = []
    next_cursor = None

    while len(collected) < limit:
        page_size = min(25, limit - len(collected))
        payload = {
            "database_id": NOTION_QA_DB_ID,
            "page_size": page_size,
            "sorts": sorts,
        }
        if flt:
            payload["filter"] = flt
        if next_cursor:
            payload["start_cursor"] = next_cursor

        res = client.databases.query(**payload)
        results = res.get("results", [])
        collected.extend(results)

        if not res.get("has_more"):
            break
        next_cursor = res.get("next_cursor")

    return collected[:limit]


def format_entry(page: Dict[str, Any]) -> str:
    props = page.get("properties", {})

    question = _plain_title(props.get("Question", {})) or "(Untitled)"
    answer = _plain_rich_text(props.get("Answer", {}))
    citations = _plain_rich_text(props.get("Citations", {}))
    created = _plain_date(props.get("Created At", {})) or page.get("last_edited_time", "")
    tags = _multi_select_names(props.get("Tags", {}))

    # Normalize date display
    try:
        created_disp = datetime.fromisoformat(created.replace("Z", "+00:00")).strftime("%Y-%m-%d")
    except Exception:
        created_disp = created or "?"

    lines = [
        f"• [{created_disp}] Q: {question}",
        f"  Citations: {citations or '(none)'}",
        f"  Tags: {', '.join(tags) if tags else '(none)'}",
        f"  Answer: {_shorten(answer)}",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="List recent TaskPilot plans saved to Notion.")
    ap.add_argument("--limit", type=int, default=5, help="Number of entries to list (default 5)")
    ap.add_argument("--query", type=str, help="Filter by substring in Question")
    ap.add_argument("--tag", type=str, help="Filter by a Tag name")
    ap.add_argument("--since", type=str, help="Filter by Created At on/after YYYY-MM-DD")
    ap.add_argument("--json", action="store_true", help="Print raw JSON instead of pretty text")
    args = ap.parse_args()

    flt = build_filter(args)
    pages = fetch_recent(args.limit, flt)

    if args.json:
        import json
        print(json.dumps(pages, ensure_ascii=False, indent=2))
        return

    if not pages:
        print("No entries found.")
        return

    for p in pages:
        print(format_entry(p))
        print()  # blank line between entries


if __name__ == "__main__":
    main()
