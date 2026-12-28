import json
import os
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def main():
    required = ["YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"]
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError("Missing GitHub Actions secrets: " + ", ".join(missing))

    paths = sorted((ROOT / "generated").glob("content_*.json"), reverse=True)
    video = ROOT / "videos" / "latest.mp4"
    if not paths or not video.exists():
        raise RuntimeError("Content JSON or rendered video is missing.")
    data = json.loads(paths[0].read_text(encoding="utf-8"))

    credentials = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
    description = data.get("description", "").strip()
    hashtags = " ".join(data.get("hashtags", []))
    source_notes = data.get("source_notes", [])
    if source_notes:
        description += "\n\nStudy references:\n" + "\n".join(f"• {x}" for x in source_notes[:5])
    description += "\n\n" + hashtags + " #Shorts"

    body = {
        "snippet": {
            "title": data["title"][:100],
            "description": description[:5000],
            "tags": ["Catholic", "Catholic faith", "Catholic Church", "Christianity", "Shorts"],
            "categoryId": "27",
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus": os.getenv("YOUTUBE_PRIVACY", "private"),
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video), mimetype="video/mp4", resumable=True)
    result = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    print("YouTube upload successful. Video ID:", result.get("id"))
    print("Privacy:", body["status"]["privacyStatus"])

if __name__ == "__main__":
    main()
