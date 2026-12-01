import re

from llm import ask_llm
from rag import answer

MAX_HISTORY_MESSAGES = 6

REWRITE_PROMPT = """You rewrite follow-up questions for a university helpdesk search system.
Given the conversation so far and the student's latest message, rewrite the latest message as one complete, standalone question that makes sense without the conversation.
- Replace pronouns and vague references (it, that, they, this) with the specific thing they refer to.
- If the latest message is already clear on its own, return it unchanged.
- Do not answer the question. Do not add information that was not in the conversation.
- Output only the rewritten question, nothing else."""


def strip_citations(text: str) -> str:
    """Remove markers like [1] or [2][3]; their numbers only made sense for one turn."""
    return re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]", "", text)


def format_history(history: list[dict]) -> str:
    lines = []
    for m in history[-MAX_HISTORY_MESSAGES:]:
        who = "Student" if m["role"] == "user" else "Assistant"
        lines.append(f"{who}: {m['content']}")
    return "\n".join(lines)


def standalone_question(history: list[dict], question: str) -> str:
    """Turn a follow-up into a self-contained question using recent history."""
    if not history:
        return question
    messages = [
        {"role": "system", "content": REWRITE_PROMPT},
        {"role": "user", "content": (
            f"Conversation so far:\n{format_history(history)}\n\n"
            f"Latest message: {question}\n\nStandalone question:"
        )},
    ]
    rewritten = ask_llm(messages, temperature=0.0).strip().strip('"')
    if not rewritten or len(rewritten) > 300:    # safety net: keep the original
        return question
    return rewritten


def chat_turn(history: list[dict], question: str) -> tuple[dict, str]:
    """One conversation turn. Updates history in place."""
    standalone = standalone_question(history, question)
    result = answer(standalone)
    history.append({"role": "user", "content": question})
    history.append({"role": "assistant", "content": strip_citations(result["answer"])})
    return result, standalone


def show_turn(history: list[dict], question: str) -> None:
    result, standalone = chat_turn(history, question)
    print(f"\nYou: {question}")
    if standalone != question:
        print(f"   (searched as: {standalone})")
    print(f"   [{result['reason']} | best score {result['best_score']:.3f}]")
    print(f"Bot: {result['answer']}")
    for s in result["sources"]:
        print(f"   Source [{s['n']}]: {s['source']}, page {s['page']}")


if __name__ == "__main__":
    print("=== Conversation 1: semester freeze ===")
    h1 = []
    for q in [
        "how can i freeze my semester?",
        "how many times can I do it?",
        "what happens to my classes during that time?",
    ]:
        show_turn(h1, q)

    print("\n\n=== Conversation 2: library, then a topic switch ===")
    h2 = []
    for q in [
        "How long can a student borrow library books?",
        "Can I renew it?",
        "How early should I arrive for an examination?",
    ]:
        show_turn(h2, q)

    print("\n\n=== Your turn. Type /new to start a fresh conversation, Enter to quit ===")
    history = []
    while True:
        q = input("\nYou: ").strip()
        if not q:
            break
        if q == "/new":
            history = []
            print("(history cleared)")
            continue
        show_turn(history, q)