import uuid
from typing import Dict
from agents.retriever_agent import build_context_pack
from agents.analyst_agent import make_plan


# Optional: a place to add Notion logging later
# from integrations.notion_logger import save_qa_record


def run_question(question: str) -> Dict:
    task_id = str(uuid.uuid4())


    # 1) Retrieval
    ctx = build_context_pack(question)


    # 2) Analysis (LLM or fallback)
    plan = make_plan(ctx)


    # 3) (Optional) persist to Notion
    # save_qa_record(task_id=task_id, question=question, answer_markdown=plan["answer_markdown"], citations=plan.get("citations", []))


    return {"task_id": task_id, **plan}