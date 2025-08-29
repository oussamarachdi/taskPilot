import uuid
from typing import Dict
from agents.retriever_agent import build_context_pack
from agents.analyst_agent import make_plan
from integrations.notion_logger import save_qa_record

def run_question(question: str) -> Dict:
    task_id = str(uuid.uuid4())

    # 1) Retrieval
    ctx = build_context_pack(question)

    # 2) Analysis (LLM or fallback)
    plan = make_plan(ctx)

    # 3) Persist to Notion (best-effort; if Notion is not configured, it just no-ops)
    trace = "retrieval→analysis OK"  # you can replace with real timings later
    try:
        save_qa_record(
            task_id=task_id,
            question=question,
            answer_markdown=plan["answer_markdown"],
            citations=plan.get("citations", []),
            tags=["TaskPilot", "A2A"],
            trace=trace,
        )
    except Exception as e:
        # Keep the pipeline resilient
        # (Optionally log this to stdout or a file)
        print(f"[notion] save failed: {e}")

    return {"task_id": task_id, **plan}
