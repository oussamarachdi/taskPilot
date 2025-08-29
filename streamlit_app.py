# streamlit_app.py
import os
import requests
import streamlit as st

API_BASE = os.environ.get("TASKPILOT_API", "http://127.0.0.1:8000")

st.set_page_config(page_title="TaskPilot", page_icon="✅", layout="wide")

st.title("TaskPilot — MCP + Agents + LLM")

# --- Helpers ---
def api_post(path, payload):
    r = requests.post(f"{API_BASE}{path}", json=payload, timeout=30)
    r.raise_for_status()
    return r.json()

def load_tasks(status=None, limit=50):
    return api_post("/tools/list_tasks", {"status": status, "limit": limit}).get("tasks", [])

def search_tasks(query, k=10):
    return api_post("/tools/search_tasks", {"query": query, "k": k}).get("hits", [])

def add_task(title, notes=None, due=None, tags=None):
    return api_post("/tools/add_task", {"title": title, "notes": notes, "due": due, "tags": tags})

def complete_task(task_id):
    return api_post("/tools/complete_task", {"task_id": task_id})

def run_plan(question):
    return api_post("/plan", {"question": question})

# --- Sidebar: Add Task / Generate Plan ---
st.sidebar.header("Quick Actions")

with st.sidebar.expander("➕ Add Task", expanded=True):
    t_title = st.text_input("Title", placeholder="Prepare deck")
    t_notes = st.text_area("Notes", height=80, placeholder="optional details…")
    t_due = st.date_input("Due date", value=None)
    t_tags = st.text_input("Tags (comma or space separated)", placeholder="work urgent")

    if st.button("Add Task"):
        if not t_title.strip():
            st.warning("Please provide a title.")
        else:
            tags = [x for x in (t_tags.replace(",", " ").split()) if x]
            due_str = t_due.isoformat() if t_due else None
            add_task(t_title.strip(), notes=t_notes or None, due=due_str, tags=tags or None)
            st.success("Task added.")
            st.rerun()

with st.sidebar.expander("🧠 Generate Plan (A2A)", expanded=True):
    q_default = "Plan my next 2 days focusing on deadlines"
    question = st.text_area("Question", q_default, height=80)
    if st.button("Run Plan"):
        try:
            out = run_plan(question.strip())
            st.session_state["plan"] = out.get("answer_markdown", "")
            st.session_state["citations"] = out.get("citations", [])
            st.success("Plan generated.")
        except Exception as e:
            st.error(f"Failed to generate plan: {e}")

# --- Main: Tasks & Plan ---
col1, col2 = st.columns([3, 2])

with col1:
    st.subheader("Tasks")

    status = st.selectbox("Filter", options=["All", "open", "done"], index=0)
    status_arg = None if status == "All" else status
    tasks = load_tasks(status=status_arg, limit=100)

    # Search
    with st.expander("Search Tasks"):
        q = st.text_input("Query", "")
        if st.button("Search"):
            if q.strip():
                hits = search_tasks(q.strip(), k=20)
                st.write(f"Found {len(hits)} hits")
                for h in hits:
                    st.markdown(f"- **{h['title']}** — {h['snippet']}  \nID: `{h['id']}`  · Score: {h['score']:.2f}")

    # Task table
    if tasks:
        for t in tasks:
            with st.container():
                cols = st.columns([6, 2, 2, 2])
                cols[0].markdown(f"**{t['title']}**  \n<small>{(t.get('notes') or '')}</small>", unsafe_allow_html=True)
                cols[1].markdown(f"Due: `{t.get('due') or '—'}`")
                cols[2].markdown(f"Status: `{t['status']}`")
                if t["status"] == "open":
                    if cols[3].button("Mark Done", key=f"done_{t['id']}"):
                        complete_task(t["id"])
                        st.rerun()
                else:
                    cols[3].markdown("✔️ Done")
                st.divider()
    else:
        st.info("No tasks yet. Add one from the sidebar.")

with col2:
    st.subheader("Plan")
    plan_md = st.session_state.get("plan", "")
    citations = st.session_state.get("citations", [])
    if plan_md:
        st.markdown(plan_md)
        if citations:
            st.caption("Citations: " + ", ".join(citations))
    else:
        st.info("Generate a plan from the sidebar.")

st.caption(f"API base: {API_BASE}")
