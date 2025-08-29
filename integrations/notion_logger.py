import os
from datetime import datetime
from typing import List, Optional
from notion_client import Client
from dotenv import load_dotenv

load_dotenv()

NOTION_TOKEN = os.environ.get("NOTION_TOKEN")
NOTION_QA_DB_ID = os.environ.get("NOTION_QA_DB_ID")

if not NOTION_TOKEN or not NOTION_QA_DB_ID:
    # We won't crash the app; the caller can check for None returns.
    client = None
else:
    client = Client(auth=NOTION_TOKEN)

def _rt(text: str):
    # Convert plain text to Notion rich_text array (truncate to be safe)
    text = text or ""
    return [{"type": "text", "text": {"content": text[:1999]}}]

def save_qa_record(
    *,
    task_id: str,
    question: str,
    answer_markdown: str,
    citations: List[str],
    created_at: Optional[datetime] = None,
    tags: Optional[List[str]] = None,
    trace: Optional[str] = None,
) -> Optional[str]:
    """
    Create (or return existing) page in the Notion DB keyed by Task ID.
    Returns the page_id or None if Notion config is missing.
    """
    if client is None:
        return None

    created_at = created_at or datetime.utcnow()

    # 1) Idempotency: check if this Task ID already exists
    existing = client.databases.query(
        database_id=NOTION_QA_DB_ID,
        filter={
            "property": "Task ID",
            "rich_text": {"equals": task_id}
        },
        page_size=1
    )
    if existing.get("results"):
        return existing["results"][0]["id"]

    # 2) Create page with properties
    props = {
        "Question": {"title": [{"type": "text", "text": {"content": question[:250]}}]},
        "Answer": {"rich_text": _rt(answer_markdown)},
        "Citations": {"rich_text": _rt(", ".join(citations))},
        "Task ID": {"rich_text": _rt(task_id)},
        "Created At": {"date": {"start": created_at.isoformat()}},
    }
    if tags:
        props["Tags"] = {"multi_select": [{"name": t} for t in tags[:20]]}

    page = client.pages.create(
        parent={"database_id": NOTION_QA_DB_ID},
        properties=props,
    )

    # 3) Optional: append a detail block with trace
    if trace:
        client.blocks.children.append(
            block_id=page["id"],
            children=[{
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": _rt(f"Trace:\n{trace}")}
            }]
        )

    return page["id"]
