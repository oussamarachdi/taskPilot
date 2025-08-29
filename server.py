from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from uuid import uuid4
import sqlite3
from storage.db import get_conn, now_iso
from settings import PORT
from agents.coordinator import run_question



app = FastAPI(title="TaskPilot MCP Server")
# ===== Pydantic Schemas =====
class AddTaskIn(BaseModel):
    title: str = Field(min_length=1)
    notes: Optional[str] = None
    due: Optional[str] = None
    tags: Optional[List[str]] = None

class AddTaskOut(BaseModel):
    task_id: str

class ListTasksIn(BaseModel):
    status: Optional[Literal["open", "done"]] = None
    limit: int = 50

class Task(BaseModel):
    id: str
    title: str
    notes: Optional[str]
    due: Optional[str]
    status: str
    tags: List[str]
    created_at: str

class ListTasksOut(BaseModel):
    tasks: List[Task]

class SearchTasksIn(BaseModel):
    query: str = Field(min_length=1)
    k: int = 10

class SearchHit(BaseModel):
    id: str
    title: str
    snippet: str
    score: float

class SearchTasksOut(BaseModel):
    hits: List[SearchHit]

class CompleteTaskIn(BaseModel):
    task_id: str

class UpdateTaskIn(BaseModel):
    task_id: str
    title: Optional[str] = None
    notes: Optional[str] = None
    due: Optional[str] = None
    tags: Optional[List[str]] = None
    status: Optional[Literal["open", "done"]] = None


# ===== Utilities =====

def row_to_task(row: sqlite3.Row) -> Task:
    tags = [t.strip() for t in (row["tags"] or "").split(",") if t.strip()]
    return Task(
        id=row["id"], title=row["title"], notes=row["notes"], due=row["due"],
        status=row["status"], tags=tags, created_at=row["created_at"]
    )

# ===== Endpoints (MCP-like tools) =====
@app.post("/tools/add_task", response_model=AddTaskOut)
def add_task(inp: AddTaskIn):
    tid = str(uuid4())
    tags_str = ",".join(inp.tags) if inp.tags else None
    with get_conn() as c:
        c.execute(
        """
        INSERT INTO tasks(id, title, notes, due, status, tags, created_at)
        VALUES(?,?,?,?, 'open', ?, ?)
        """,
        (tid, inp.title, inp.notes, inp.due, tags_str, now_iso())
        )
    return AddTaskOut(task_id=tid)


@app.post("/tools/list_tasks", response_model=ListTasksOut)
def list_tasks(inp: ListTasksIn):
    sql = "SELECT * FROM tasks"
    params = []
    if inp.status:
        sql += " WHERE status = ?"
        params.append(inp.status)
    sql += " ORDER BY CASE WHEN due IS NULL THEN 1 ELSE 0 END, due ASC, created_at DESC LIMIT ?"
    params.append(inp.limit)
    with get_conn() as c:
        rows = c.execute(sql, params).fetchall()
    return ListTasksOut(tasks=[row_to_task(r) for r in rows])
@app.post("/tools/search_tasks", response_model=SearchTasksOut)
def search_tasks(inp: SearchTasksIn):
    # Simple keyword search over title/notes/tags with naive scoring
    terms = [t.strip().lower() for t in inp.query.split() if t.strip()]
    if not terms:
        return SearchTasksOut(hits=[])
    qlike = [f"%{t}%" for t in terms]
    with get_conn() as c:
        rows = c.execute(
            f"""
            SELECT *, lower(coalesce(title,'')||' '||coalesce(notes,'')||' '||coalesce(tags,'')) AS blob
            FROM tasks
            WHERE { ' AND '.join(['blob LIKE ?' for _ in terms]) }
            LIMIT ?
            """,
            (*qlike, inp.k)
        ).fetchall()
    hits = []
    for r in rows:
        blob = (r["title"] or "") + " " + (r["notes"] or "")
        snip = blob[:200]
        score = sum(blob.lower().count(t) for t in terms) + (0.5 if r["due"] else 0)
        hits.append(SearchHit(id=r["id"], title=r["title"], snippet=snip, score=float(score)))
    hits.sort(key=lambda x: x.score, reverse=True)
    return SearchTasksOut(hits=hits[:inp.k])

@app.post("/tools/complete_task")
def complete_task(inp: CompleteTaskIn):
    with get_conn() as c:
        cur = c.execute("UPDATE tasks SET status='done' WHERE id=?", (inp.task_id,))
    if cur.rowcount == 0:
        raise HTTPException(404, "task not found")
    return {"ok": True}

@app.post("/tools/update_task")
def update_task(inp: UpdateTaskIn):
    sets = []
    params = []
    if inp.title is not None:
        sets.append("title=?"); params.append(inp.title)
    if inp.notes is not None:
        sets.append("notes=?"); params.append(inp.notes)
    if inp.due is not None:
        sets.append("due=?"); params.append(inp.due)
    if inp.status is not None:
        sets.append("status=?"); params.append(inp.status)
    if inp.tags is not None:
        sets.append("tags=?"); params.append(",".join(inp.tags))
    if not sets:
        return {"ok": True}
    params.append(inp.task_id)
    with get_conn() as c:
        cur = c.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id=?", params)
        if cur.rowcount == 0:
            raise HTTPException(404, "task not found")
    return {"ok": True}

class PlanIn(BaseModel):
    question: str

@app.post("/plan")
def plan_endpoint(inp: PlanIn):
    """Run the Retriever -> Analyst pipeline and return a plan."""
    out = run_question(inp.question)
    return out

@app.get("/")
def root():
    return {"ok": True, "tools": ["/tools/add_task","/tools/list_tasks","/tools/search_tasks","/tools/complete_task","/tools/update_task"]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=PORT, reload=False)