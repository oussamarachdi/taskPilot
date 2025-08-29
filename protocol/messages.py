from pydantic import BaseModel
from typing import Any, Dict, List, Literal


class Envelope(BaseModel):
    type: Literal["agent_message"] = "agent_message"
    frm: Literal["retriever", "analyst", "coordinator"]
    to: Literal["retriever", "analyst", "coordinator"]
    task_id: str
    payload: Dict[str, Any]
    trace: List[Dict[str, Any]] = []