import argparse
from agents.coordinator import run_question


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", required=True, help="Your planning question (e.g., 'plan my week')")
    args = ap.parse_args()
    out = run_question(args.q)
    print("\n=== TaskPilot Plan ===\n")
    print(out["answer_markdown"])
    print("\nCitations:", ", ".join(out.get("citations", [])))


if __name__ == "__main__":
    main()