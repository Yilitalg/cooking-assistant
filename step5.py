import anthropic

client = anthropic.Anthropic()

# Load recipes (one chunk per recipe)
with open("recipes.txt") as f:
    recipes = [r.strip() for r in f.read().split("\n\n") if r.strip()]

# Load tests
with open("tests.txt") as f:
    blocks = [b.strip() for b in f.read().split("\n\n") if b.strip()]

tests = []
for b in blocks:
    lines = b.split("\n")
    question = lines[0].replace("Question:", "").strip()
    correct = lines[1].replace("Correct:", "").strip()
    tests.append((question, [c.strip().lower() for c in correct.split(" OR ")]))

SKIP = {"i", "have", "and", "a", "the", "what", "can", "make",
        "minutes", "with", "to", "of", "in", "on", "or", "for"}

def words(s):
    for ch in ",.?:":
        s = s.replace(ch, " ")
    return set(s.lower().split()) - SKIP

def retrieve(question):
    def score(recipe):
        return len(words(question) & words(recipe))
    return sorted(recipes, key=score, reverse=True)[:3]

def ask(question, top):
    context = "\n\n".join(top)
    prompt = f"""Here are the most relevant recipes from my collection:

{context}

Using ONLY the recipes above, answer this question: {question}

Reply in this exact format:
Line 1: RECIPE: <the exact recipe title, or NONE if no recipe fits>
Then a short explanation."""
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    for block in response.content:
        if block.type == "text":
            for line in block.text.split("\n"):
                line = line.replace("*", "").strip()
                if line.upper().startswith("RECIPE:"):
                    return line[7:].strip().lower()
    return "no answer"

passed = 0
for question, correct in tests:
    top = retrieve(question)
    top_titles = [r.split("\n")[0].strip().lower() for r in top]
    got = ask(question, top)
    ok = got in correct
    retrieval_ok = correct == ["none"] or any(c in top_titles for c in correct)
    passed += ok
    print("PASS" if ok else "FAIL", "-", question)
    if not ok:
        print("   expected:", " OR ".join(correct))
        print("   got:     ", got)
        print("   retrieval found the right recipe:", retrieval_ok)

print(f"\nScore: {passed}/{len(tests)}")
