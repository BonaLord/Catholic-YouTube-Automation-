import asyncio
import json
import os
from pathlib import Path
import edge_tts

ROOT = Path(__file__).resolve().parent
VOICE = os.getenv("TTS_VOICE", "en-US-GuyNeural")

async def main():
    paths = sorted((ROOT / "generated").glob("content_*.json"), reverse=True)
    if not paths:
        raise RuntimeError("No generated content JSON found.")
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    out = ROOT / "audio" / "latest.mp3"
    communicate = edge_tts.Communicate(data["script"], VOICE, rate="+0%", volume="+0%")
    await communicate.save(str(out))
    print(f"Voiceover saved to {out}")

if __name__ == "__main__":
    asyncio.run(main())
