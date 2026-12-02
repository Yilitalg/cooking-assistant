import anthropic
import streamlit as st

client = anthropic.Anthropic()

# Load recipes (one chunk per recipe)
with open("recipes.txt") as f:
    recipes = [r.strip() for r in f.read().split("\n\n") if r.strip()]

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

Assume the person has common pantry staples: salt, black pepper, olive oil, garlic, and basic spices like paprika. Do not count these as missing ingredients. A recipe fits if the person has its key ingredients (the ones named in the recipe title or that make up most of the dish) and it fits their time limit. It is fine if they are missing a minor ingredient such as an herb, a garnish, a squeeze of lemon, or a small vegetable. If the recipe needs a different main protein, grain, or pasta than the person has, it does not fit.

Answer in a friendly, short way. If no recipe fits, say so plainly."""
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in response.content if b.type == "text")

st.title("What can I cook?")

ingredients = st.text_input("What ingredients do you have?")
minutes = st.number_input("How many minutes do you have?", min_value=5, max_value=180, value=30, step=5)

if st.button("Find a recipe"):
    if not ingredients.strip():
        st.warning("Type at least one ingredient first.")
    else:
        question = f"I have {ingredients}, and {minutes} minutes."
        with st.spinner("Looking through your recipes..."):
            top = retrieve(question)
            st.write(ask(question, top))
