import os
import time
from pathlib import Path
import httpx
from dotenv import load_dotenv

load_dotenv()

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
LLM_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

CLIPS_DIR = Path("voice_pipeline/clips")
OUT_DIR = Path("voice_pipeline/outputs")
LATENCY_MD = Path("voice_pipeline/latency.md")


def stt_deepgram(audio_path: Path, language: str = "en") -> tuple[str, float]:
    url = "https://api.deepgram.com/v1/listen"
    params = {"model": "enhanced" if language == "ta" else "nova-2", "smart_format": "true", "language": language}
    headers = {
        "Authorization": f"Token {DEEPGRAM_API_KEY}",
        "Content-Type": "audio/wav" if audio_path.suffix == ".wav" else "audio/mpeg",
    }
    audio_bytes = audio_path.read_bytes()

    t0 = time.perf_counter()
    resp = httpx.post(url, params=params, headers=headers, content=audio_bytes, timeout=60.0)
    resp.raise_for_status()
    stt_ms = (time.perf_counter() - t0) * 1000

    transcript = resp.json()["results"]["channels"][0]["alternatives"][0]["transcript"]
    return transcript.strip(), stt_ms


def llm_openrouter(prompt: str) -> tuple[str, float]:
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a concise voice assistant. Reply in 1-2 short spoken sentences.",
            },
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 120,
    }

    t0 = time.perf_counter()
    resp = httpx.post(url, headers=headers, json=payload, timeout=60.0)
    resp.raise_for_status()
    llm_ms = (time.perf_counter() - t0) * 1000

    reply = resp.json()["choices"][0]["message"]["content"].strip()
    return reply, llm_ms


def tts_deepgram(text: str, out_path: Path, voice: str = "aura-asteria-en") -> float:
    url = "https://api.deepgram.com/v1/speak"
    params = {"model": voice}
    headers = {
        "Authorization": f"Token {DEEPGRAM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {"text": text}

    t0 = time.perf_counter()
    resp = httpx.post(url, params=params, headers=headers, json=payload, timeout=60.0)
    resp.raise_for_status()
    tts_ms = (time.perf_counter() - t0) * 1000

    out_path.write_bytes(resp.content)
    return tts_ms


def detect_lang(filename: str) -> str:
    lower = filename.lower()
    if "ta" in lower or "tamil" in lower:
        return "ta"
    return "en"


def main():
    if not DEEPGRAM_API_KEY or not OPENROUTER_API_KEY:
        raise SystemExit("Missing DEEPGRAM_API_KEY or OPENROUTER_API_KEY in .env")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clips = sorted(
        p for p in CLIPS_DIR.iterdir() if p.suffix.lower() in {".wav", ".mp3", ".m4a"}
    )
    if not clips:
        raise SystemExit(f"No audio clips found in {CLIPS_DIR}. Add 5 clips (English + Tamil).")

    rows = []
    notes = []

    for clip in clips:
        lang = detect_lang(clip.name)
        print(f"\n--- {clip.name} (lang={lang}) ---")

        transcript, stt_ms = stt_deepgram(clip, language=lang)
        print(f"STT ({stt_ms:.0f} ms): {transcript}")

        reply, llm_ms = llm_openrouter(transcript or "Hello")
        print(f"LLM ({llm_ms:.0f} ms): {reply}")

        out_audio = OUT_DIR / f"{clip.stem}_reply.mp3"
        tts_ms = tts_deepgram(reply, out_audio)
        total_ms = stt_ms + llm_ms + tts_ms
        print(f"TTS ({tts_ms:.0f} ms) -> {out_audio} | TOTAL: {total_ms:.0f} ms")

        rows.append((clip.name, lang, stt_ms, llm_ms, tts_ms, total_ms))
        notes.append(f"- **{clip.name}** (`{lang}`): `{transcript}`")

    # Build latency.md
    lines = [
        "# Day 21 — Voice Pipeline Latency",
        "",
        "| Clip | Lang | STT (ms) | LLM (ms) | TTS (ms) | Total (ms) |",
        "| :--- | :--- | ---: | ---: | ---: | ---: |",
    ]
    for name, lang, stt, llm, tts, total in rows:
        lines.append(f"| {name} | {lang} | {stt:.0f} | {llm:.0f} | {tts:.0f} | {total:.0f} |")

    totals = sorted(r[5] for r in rows)
    median_ms = totals[len(totals) // 2]
    lines += [
        "",
        f"**Median total latency:** {median_ms:.0f} ms ({median_ms / 1000:.2f} s)",
        "",
        "## Transcripts & Tamil / Code-Mixed Notes",
        "",
        *notes,
        "",
        "### Error Observations",
        "- Note any Tamil transliteration issues, dropped English nouns in code-mixed speech, or wrong slot values here.",
        "",
        "### Where to Cut Latency First",
        "- Check which stage (usually LLM or TTS) dominates the table above, then shorten LLM `max_tokens`, switch to a faster model, or stream STT → LLM → TTS.",
    ]

    LATENCY_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nSaved report to {LATENCY_MD}")


if __name__ == "__main__":
    main()
