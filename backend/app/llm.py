"""
Evidence-grounded natural-language summary.

Uses a local open-source LLM via Ollama when available; otherwise falls back to a
deterministic template. The LLM is fed ONLY the structured recommendation (aspects,
sentiments, quoted evidence) and instructed not to invent facts — so it phrases,
it does not reason from scratch. The demo never depends on it.
"""
import os, json, requests

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.environ.get("HIE_LLM_MODEL", "qwen3-coder:30b")
LLM_ENABLED = os.environ.get("HIE_LLM", "1") == "1"


def _template_summary(rec: dict, profile_desc: str | None) -> str:
    name = rec["hotel_name"]
    bits = []
    for w in rec["why"][:3]:
        bits.append(f"{w['aspect_label'].lower()} (sentiment {w['hotel_sentiment']:+.2f} "
                    f"across {w['reviews_considered']} reviews)")
    body = f"{name} is a strong match" + (" for you" if profile_desc else "") + ": "
    body += "; ".join(bits) + "."
    if rec.get("caveats"):
        body += " Heads-up: " + rec["caveats"][0] + "."
    return body


def _prompt(rec: dict, profile_desc: str | None) -> str:
    ev_lines = []
    for w in rec["why"]:
        quotes = " | ".join(e["snippet"] for e in w["evidence"][:2])
        ev_lines.append(f"- {w['aspect_label']}: sentiment {w['hotel_sentiment']:+.2f} "
                        f"({w['reviews_considered']} reviews). Evidence: {quotes}")
    caveats = "; ".join(rec.get("caveats", [])) or "none"
    return (
        "You are a concise hotel concierge. Using ONLY the facts below, write 2-3 "
        "sentences explaining why this hotel fits the traveler. Do not invent details. "
        "Mention concrete aspects and, if present, the caveat.\n\n"
        f"Traveler: {profile_desc or 'no profile given'}\n"
        f"Hotel: {rec['hotel_name']} ({rec['category']}, {rec['city']})\n"
        f"Aspect evidence:\n" + "\n".join(ev_lines) + f"\nCaveat: {caveats}\n\nSummary:"
    )


def summarize(rec: dict, profile_desc: str | None = None, timeout: float = 30.0) -> dict:
    if not LLM_ENABLED:
        return {"summary": _template_summary(rec, profile_desc), "source": "template"}
    try:
        r = requests.post(OLLAMA_URL, timeout=timeout, json={
            "model": OLLAMA_MODEL, "prompt": _prompt(rec, profile_desc),
            "stream": False, "think": False,
            "options": {"temperature": 0.3, "num_predict": 160},
        })
        r.raise_for_status()
        text = (r.json().get("response") or "").strip()
        # strip any stray reasoning tags some models emit
        if "</think>" in text:
            text = text.split("</think>")[-1].strip()
        if text:
            return {"summary": text, "source": OLLAMA_MODEL}
    except Exception as e:
        print("LLM summary fell back:", e)
    return {"summary": _template_summary(rec, profile_desc), "source": "template"}
