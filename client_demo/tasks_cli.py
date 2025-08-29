import argparse, requests, sys
BASE = "http://127.0.0.1:8000"


def add(args):
    r = requests.post(f"{BASE}/tools/add_task", json={
    "title": args.title,
    "notes": args.notes,
    "due": args.due,
    "tags": args.tags
    }); r.raise_for_status(); print(r.json())


def list_cmd(args):
    r = requests.post(f"{BASE}/tools/list_tasks", json={"status": args.status, "limit": args.limit}); r.raise_for_status(); print(r.json())


def search(args):
    r = requests.post(f"{BASE}/tools/search_tasks", json={"query": args.query, "k": args.k}); r.raise_for_status(); print(r.json())


def done(args):
    r = requests.post(f"{BASE}/tools/complete_task", json={"task_id": args.id}); r.raise_for_status(); print(r.json())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)


    a = sp.add_parser("add"); a.add_argument("title"); a.add_argument("--notes"); a.add_argument("--due"); a.add_argument("--tags", nargs='*'); a.set_defaults(func=add)
    l = sp.add_parser("list"); l.add_argument("--status", choices=["open","done"], default=None); l.add_argument("--limit", type=int, default=20); l.set_defaults(func=list_cmd)
    s = sp.add_parser("search"); s.add_argument("query"); s.add_argument("--k", type=int, default=10); s.set_defaults(func=search)
    d = sp.add_parser("done"); d.add_argument("id"); d.set_defaults(func=done)


    args = ap.parse_args(); args.func(args)