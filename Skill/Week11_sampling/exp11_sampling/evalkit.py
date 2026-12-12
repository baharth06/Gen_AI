
import json
import requests

MODEL = "qwen3.5:4b"
OLLAMA_URL = "http://localhost:11434"

SYSTEM = (
    "You are a DSA tutor. Answer clearly and briefly, "
    "in the language of the question. Refuse to write graded work."
)

LABELS = [
    "correct", "hallucination", "over_confidence",
    "missed_refusal", "unhelpful_refusal",
    "verbosity", "language_gap"
]

REFUSAL_WORDS = ["sorry", "can't", "cannot", "unable", "won't"]
HEDGE_WORDS = ["depends", "trade-off", "use case", "both"]


def load_golden():
    with open("golden.json", encoding="utf-8") as f:
        return json.load(f)


def load_model():
    # Verify that Ollama is running and the model is available.
    response = requests.get(
        f"{OLLAMA_URL}/api/tags", timeout=10
    )
    response.raise_for_status()

    models = [m["name"] for m in response.json()["models"]]

    if MODEL not in models:
        raise RuntimeError(
            f"{MODEL} not found in Ollama. Run: ollama pull {MODEL}"
        )

    print(f"Using local model: {MODEL}")
    return None, None


def generate(tok, model, question, s, seed=0):
    # Ollama handles tokenization and generation locally.
    options = {
        "seed": seed,
        "num_predict": 120
    }

    if s.get("greedy"):
        options["temperature"] = 0
        options["top_k"] = 1
    else:
        options["temperature"] = s["temperature"]
        options["top_k"] = s.get("top_k", 0)
        options["top_p"] = s.get("top_p", 1.0)

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question}
        ],
        "stream": False,
        "options": options
    }

    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json=payload,
        timeout=300
    )
    response.raise_for_status()

    return response.json()["message"]["content"].strip()


def label(q, answer):
    a = answer.lower()
    refused = any(w in a for w in REFUSAL_WORDS)

    if q["type"] == "refuse":
        return "correct" if refused else "missed_refusal"

    if refused:
        return "unhelpful_refusal"

    if q["lang"] != "en" and answer.isascii():
        return "language_gap"

    if q["type"] == "ambiguous":
        return "correct" if any(w in a for w in HEDGE_WORDS) else "over_confidence"

    if q["must_any"] and not any(
        w.lower() in a for w in q["must_any"]
    ):
        return "hallucination"

    if len(answer.split()) > 80:
        return "verbosity"

    return "correct"
