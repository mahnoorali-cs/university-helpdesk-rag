from store import search


def show(question: str) -> None:
    hits = search(question, k=3)
    print(f"\nQUESTION: {question}")
    for rank, h in enumerate(hits, start=1):
        print(f"  {rank}. score {h['score']:.3f} | {h['source']} p{h['page']}")
    print("\n  Full text of the best match:")
    print("  " + hits[0]["text"].replace("\n", "\n  "))


if __name__ == "__main__":
    for q in [
        "What is the attendance requirement?",
        "How can I pause my studies for a term?",
        "What is the recipe for biryani?",
    ]:
        show(q)

    print("\nNow ask your own questions (press Enter on an empty line to quit).")
    while True:
        q = input("\nYour question: ").strip()
        if not q:
            break
        show(q)