
import time
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from evalkit import generate, label, load_golden, load_model

app = FastAPI(title="Exp 11 - Qwen 3.5 Sampling Demo")

print("Connecting to Ollama...")
tok, model = load_model()
GOLDEN = {g["question"]: g for g in load_golden()}
print("Qwen 3.5 4B ready.")


class Knobs(BaseModel):
    question: str
    temperature: float = 0.7
    top_k: int = 0
    top_p: float = 1.0
    greedy: bool = False
    runs: int = 3


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.get("/questions")
def questions():
    return list(GOLDEN.keys())


@app.post("/next_token")
def next_token(k: Knobs):
    return {
        "message": (
            "Sampling configuration: "
            f"Temperature={k.temperature}, "
            f"Top-K={k.top_k or 'off'}, "
            f"Top-P={k.top_p if k.top_p < 1 else 'off'}, "
            f"Greedy={k.greedy}. "
            "Ollama's standard API does not expose the full "
            "next-token probability distribution."
        )
    }


@app.post("/generate")
def gen(k: Knobs):
    setting = (
        {"greedy": True}
        if k.greedy else
        {
            "temperature": k.temperature,
            "top_k": k.top_k,
            "top_p": k.top_p
        }
    )

    item = GOLDEN.get(k.question)
    out = []

    for seed in range(max(1, min(k.runs, 5))):
        t0 = time.perf_counter()

        ans = generate(tok, model, k.question, setting, seed)

        out.append({
            "seed": seed,
            "answer": ans,
            "words": len(ans.split()),
            "seconds": round(time.perf_counter() - t0, 1),
            "label": label(item, ans) if item else "not in golden set"
        })

    return out


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
