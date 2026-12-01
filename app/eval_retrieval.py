import re

from store import search

K = 5

# (question, phrase the correct chunk must contain, or None if NOT in the documents)
TESTS = [
    # Attendance Policy
    ("What is the minimum attendance requirement?", "75%"),
    ("How long do I have to report attendance discrepancies?", "five working days"),
    ("How soon must I submit medical documents after an absence?", "seven working days"),

    # Semester Freeze Policy
    ("What reasons are acceptable for applying for a semester freeze?", "medical, family, financial"),
    ("How many semesters can I freeze consecutively?", "two consecutive semesters"),
    ("How many semesters can I freeze in total during my degree?", "four semesters"),

    # Examination Policy
    ("What do I need to bring to an examination?", "identification card"),
    ("How early should I arrive for an examination?", "15 minutes"),
    ("How long do I have to request exam rechecking?", "five working days"),

    # Fee Policy
    ("What happens if I pay my semester fee late?", "late fee"),
    ("Can I request fee installments due to financial hardship?", "installment plan"),

    # Scholarship Policy
    ("What CGPA is required for a 50% merit scholarship?", "3.60–3.79"),
    ("What percentage scholarship can I get with a 3.85 CGPA?", "75%"),
    ("What types of scholarships are offered?", "merit, financial need, sports"),

    # Transcript Policy
    ("How long does official transcript processing take?", "five to seven working days"),
    ("How can I request a correction in my academic record?", "in writing"),

    # Faculty Policy
    ("When must faculty publish their course outlines?", "first two weeks"),
    ("Who approves grade changes after submission?", "department chair and examination office"),

    # Library Policy
    ("How long can a student borrow library books?", "14 days"),
    ("Can I renew my borrowed library book?", "two renewals"),

    # Sports Policy
    ("How can I represent the university in sports?", "register with the Sports Office"),
    ("Can sports students receive scholarships?", "sports scholarship"),

    # Student Support & Services
    ("Where can I seek help for personal or academic problems?", "Student Affairs"),
    ("How can I submit a university complaint?", "relevant department or Student Affairs"),

    # Admissions & Graduation
    ("Does submitting an admission application guarantee admission?", "does not guarantee admission"),
    ("What documents are required for credit transfer?", "official transcripts and course outlines"),

    # Research & Other Policies
    ("What are the rules for using AI in assignments?", "course or department instructions"),
    ("How can I register a student club?", "constitution and faculty adviser"),

    # Unanswerable questions (should return None / not found)
    ("What is the hostel fee?", None),
    ("What is the recipe for biryani?", None),
    ("Who won the Cricket World Cup?", None),
    ("What is the exact semester fee for Computer Science?", None)
]


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower())


ranks, answerable_top1, offtopic_top1 = [], [], []

for question, phrase in TESTS:
    hits = search(question, k=K)
    top = hits[0]

    if phrase is None:
        offtopic_top1.append(top["score"])
        print(f"[NOT IN DOCS] top score {top['score']:.3f} | {question}")
        continue

    rank = next(
        (i for i, h in enumerate(hits, start=1) if norm(phrase) in norm(h["text"])),
        None,
    )
    ranks.append(rank)
    answerable_top1.append(top["score"])
    status = f"rank {rank}" if rank else "MISS  "
    print(f"[{status}] top score {top['score']:.3f} | {question}")

n = len(ranks)
print("\n=== RESULTS ===")
print(f"Answerable questions: {n}")
for k in (1, 3, 5):
    hits_at_k = sum(1 for r in ranks if r is not None and r <= k)
    print(f"Hit@{k}: {hits_at_k}/{n} = {hits_at_k / n:.0%}")
mrr = sum(1 / r for r in ranks if r) / n
print(f"MRR: {mrr:.3f}")

print("\n=== TOP-1 SCORES ===")
print(f"Answerable:   min {min(answerable_top1):.3f}, "
      f"avg {sum(answerable_top1) / n:.3f}, max {max(answerable_top1):.3f}")
if offtopic_top1:
    print(f"Not in docs:  min {min(offtopic_top1):.3f}, max {max(offtopic_top1):.3f}")