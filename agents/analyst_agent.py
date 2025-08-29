import os
from typing import Dict
import google.generativeai as genai

GEMINI_KEY = os.environ.get("GEMINI_API_KEY")

SYSTEM_PROMPT = (
    "You are a planning assistant. Use ONLY the sources provided. "
    "Output Markdown with sections: Today, Next, Later. "
    "Every bullet MUST cite a task id like [T123]. If unsure, ask to clarify."
)

TEMPLATE = """QUESTION: {q}
SOURCES:
{src}

INSTRUCTIONS:
- Create a concise plan grouped into Today, Next, Later.
- Each bullet must include the bracketed task id from SOURCES.
- If no relevant tasks found, say so and suggest adding tasks.
"""

# fallback deterministic version
def _fallback_plan(context: Dict) -> str:
    src = context.get("sources", [])
    if not src:
        return "No relevant tasks found. Consider adding tasks."
    today = "\n".join(f"- {line}" for line in src[:2])
    nxt = "\n".join(f"- {line}" for line in src[2:4])
    later = "\n".join(f"- {line}" for line in src[4:6])
    return f"## Today\n{today}\n\n## Next\n{nxt}\n\n## Later\n{later}"

def make_plan(context: Dict) -> Dict:
    q = context["question"]
    src_text = "\n".join(context.get("sources", []))

    if not GEMINI_KEY:
        return {"answer_markdown": _fallback_plan(context), "citations": context.get("ids", [])}

    try:
        genai.configure(api_key=GEMINI_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        prompt = TEMPLATE.format(q=q, src=src_text)
        resp = model.generate_content([SYSTEM_PROMPT, prompt])
        return {
            "answer_markdown": resp.text,
            "citations": context.get("ids", [])
        }
    except Exception as e:
        return {
            "answer_markdown": _fallback_plan(context) + f"\n\n_(LLM error: {e})_",
            "citations": context.get("ids", [])
        }