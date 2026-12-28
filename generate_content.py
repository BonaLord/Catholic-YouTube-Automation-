import json
import os
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "generated"
OUT.mkdir(exist_ok=True)

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
CATEGORIES = [
    "Catholic teachings", "The Holy Mass", "Saints", "The Sacraments",
    "Catholic traditions and devotions", "Bible explained through Catholic teaching",
    "Church history", "Catholic prayers"
]

def recent_topics(limit=40):
    topics = []
    for path in sorted(OUT.glob("content_*.json"), reverse=True)[:limit]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            topics.append(data.get("topic", ""))
        except Exception:
            pass
    return [t for t in topics if t]

def choose_category():
    paths = sorted(OUT.glob("content_*.json"), reverse=True)
    if not paths:
        return CATEGORIES[0]
    try:
        previous = json.loads(paths[0].read_text(encoding="utf-8")).get("category")
        idx = CATEGORIES.index(previous)
        return CATEGORIES[(idx + 1) % len(CATEGORIES)]
    except Exception:
        return random.choice(CATEGORIES)

def request_content(category, excluded):
    if not API_KEY:
        raise RuntimeError("Missing GEMINI_API_KEY environment secret.")
    prompt = f"""
Create ONE original, accurate, engaging Catholic YouTube Short for the category: {category}.

Catholic accuracy requirements:
- Present the faith faithfully according to the Catholic Church.
- Distinguish defined doctrine from theological opinion, private revelation, legend, and popular custom.
- Never invent quotations, miracles, dates, canonisations, Church documents, Bible references, or claims.
- Do not present disputed claims as settled facts.
- Prefer Scripture, the Catechism of the Catholic Church, the Roman Missal, Vatican documents, and well-established historical sources.
- If a detail is uncertain, omit it or clearly qualify it.
- Do not attack other religions or Christian communities.
- Explain Catholic practices respectfully and accessibly.

Video requirements:
- 45–60 seconds of spoken narration, approximately 105–135 words.
- First sentence must be a compelling, specific hook.
- Natural, clear language; no greeting or generic opening.
- End the narration with a brief invitation to like, subscribe, and share.
- Create exactly 5 visual scenes. Each scene needs a concise visual description suitable for a graphic-based vertical video and 2–5 words of on-screen text.
- Do not include copyrighted song lyrics or long quotations.

Do not reuse or closely repeat these recent topics:
{json.dumps(excluded, ensure_ascii=False)}

Return ONLY valid JSON with this exact structure:
{{
  "category": "{category}",
  "topic": "specific topic",
  "title": "short compelling YouTube title",
  "hook": "opening hook",
  "script": "complete spoken narration",
  "visual_scenes": [
    {{"visual": "visual description", "overlay_text": "SHORT TEXT"}}
  ],
  "description": "brief video description",
  "hashtags": ["#Catholic", "#CatholicFaith", "#Shorts"],
  "source_notes": ["credible source name and relevant section/document, without fabricated URLs"]
}}
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    for attempt in range(5):
        try:
            response = requests.post(
                url,
                params={"key": API_KEY},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.75, "responseMimeType": "application/json"}
                },
                timeout=90,
            )
            if response.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"Temporary Gemini error {response.status_code}: {response.text[:500]}")
            response.raise_for_status()
            raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            match = re.search(r"\{.*\}", raw, re.S)
            data = json.loads(match.group(0) if match else raw)
            validate(data)
            return data
        except Exception as exc:
            if attempt == 4:
                raise RuntimeError(f"Gemini content generation failed: {exc}") from exc
            wait = min(30, 3 * (2 ** attempt))
            print(f"Generation attempt {attempt + 1} failed: {exc}; retrying in {wait}s")
            time.sleep(wait)

def validate(data):
    required = ["category", "topic", "title", "hook", "script", "visual_scenes", "description", "hashtags", "source_notes"]
    for key in required:
        if key not in data:
            raise ValueError(f"Missing JSON field: {key}")
    if len(data["visual_scenes"]) != 5:
        raise ValueError("Expected exactly five visual scenes.")
    words = len(data["script"].split())
    if not 85 <= words <= 160:
        raise ValueError(f"Script length out of range: {words} words.")
    if any(not isinstance(s, dict) or "visual" not in s or "overlay_text" not in s for s in data["visual_scenes"]):
        raise ValueError("Each scene must include visual and overlay_text.")

def main():
    category = choose_category()
    excluded = recent_topics()
    data = request_content(category, excluded)
    data["created_at"] = datetime.now(timezone.utc).isoformat()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = OUT / f"content_{stamp}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "metadata" / "latest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Created {path.name}: {data['title']} [{data['category']}]")

if __name__ == "__main__":
    main()
