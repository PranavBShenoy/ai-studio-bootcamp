import csv
import json
import os
import urllib.request
from pathlib import Path
from retrieval.hybrid import load_chunks_from_db

SYSTEM = (
    "You generate evaluation Q&A pairs from enterprise policy chunks. "
    "Return ONLY valid JSON: a list of objects with keys 'question' and 'ground_truth'. "
    "Each question must be specific and answerable solely from the given chunk."
)


def call_llm_json(prompt: str) -> list[dict]:
    api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("Set OPENROUTER_API_KEY or GROQ_API_KEY in .env")

    if os.getenv("OPENROUTER_API_KEY"):
        url = "https://openrouter.ai/api/v1/chat/completions"
        models = [m for m in [
            os.getenv("OPENROUTER_MODEL"),
            "openrouter/free",
        ] if m]
    else:
        url = "https://api.groq.com/openai/v1/chat/completions"
        models = [m for m in [os.getenv("GROQ_MODEL"), "llama-3.3-70b-versatile", "llama-3.1-8b-instant"] if m]

    for model in models:
        payload = json.dumps({
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"].strip()
            raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            return json.loads(raw)
        except Exception:
            continue
    raise RuntimeError("Failed to generate Q&A pairs from LLM")


def main() -> None:
    chunks = load_chunks_from_db(strategy="heading")
    if not chunks:
        raise SystemExit("No chunks found in doc_chunks.")

    rows: list[dict] = []
    per_chunk = max(1, (30 + len(chunks) - 1) // len(chunks))

    for c in chunks:
        if len(rows) >= 30:
            break
        needed = min(per_chunk, 30 - len(rows))
        prompt = (
            f"Source: {c['source']} (page {c['page']}, section: {c['section']})\n"
            f"Content:\n{c['content']}\n\n"
            f"Generate {needed} distinct factual question and concise ground_truth answer pairs from this text."
        )
        print(f"Generating Q&A ({len(rows)}/30) from {c['source']} p.{c['page']}...", flush=True)
        pairs = call_llm_json(prompt)
        for p in pairs[:needed]:
            rows.append({
                "id": f"GS-{len(rows)+1:02d}",
                "question": p["question"].strip(),
                "ground_truth": p["ground_truth"].strip(),
                "expected_source": c["source"],
                "expected_page": c["page"],
            })

    out = Path("golden_set.csv")
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "question", "ground_truth", "expected_source", "expected_page"])
        writer.writeheader()
        writer.writerows(rows[:30])
    print(f"Wrote {len(rows[:30])} rows to {out}")


if __name__ == "__main__":
    main()
