# Catholic Shorts Automation

A separate GitHub Actions project that creates and uploads two Catholic-faith YouTube Shorts per day.

## What it does

1. Generates an original 45–60 second Catholic Short using Gemini.
2. Rotates through Catholic teachings, the Mass, saints, sacraments, traditions, Scripture, Church history, and prayers.
3. Avoids recently used topics by checking the `generated/` history.
4. Creates a natural English voiceover.
5. Renders a 1080 × 1920 vertical video with animated graphic cards and burned-in captions.
6. Uploads the video to YouTube.
7. Saves generated files in the repository.

The visual cards are original graphic designs generated locally. The first version does not download third-party religious artwork or use copyrighted music.

## Schedule

The workflow is scheduled for:
- 9:00 AM Nigeria time (WAT)
- 5:00 PM Nigeria time (WAT)

GitHub Actions uses UTC cron times. GitHub may occasionally delay scheduled jobs. You can also start a run manually from **Actions → Catholic Shorts Automation → Run workflow**.

## GitHub secrets required

In your repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:

| Secret name | What it is |
|---|---|
| `GEMINI_API_KEY` | Google AI Studio Gemini API key |
| `YOUTUBE_CLIENT_ID` | OAuth 2.0 client ID from Google Cloud |
| `YOUTUBE_CLIENT_SECRET` | OAuth 2.0 client secret |
| `YOUTUBE_REFRESH_TOKEN` | YouTube OAuth refresh token |

Do not put secrets in source files, commit them, or share them in chat.

## YouTube OAuth setup

1. Create or select a project in Google Cloud Console.
2. Enable **YouTube Data API v3**.
3. Configure the OAuth consent screen.
4. Create an OAuth client ID (normally a Desktop app client for the refresh-token flow).
5. Authorize the Google account that owns the target YouTube channel with this scope:
   `https://www.googleapis.com/auth/youtube.upload`
6. Obtain a refresh token and save the three OAuth values as GitHub secrets.

If the OAuth consent screen is in **Testing**, Google commonly expires refresh tokens after seven days for non-basic scopes. For a long-running unattended system, configure the consent screen appropriately and complete any verification Google requires. Do not assume a testing-mode token will last indefinitely.

## Upload privacy

Uploads are deliberately set to **private** in the workflow. This lets you review each Short before publishing it. Once you are satisfied, you can change `YOUTUBE_PRIVACY: private` to `unlisted` or `public` in `.github/workflows/catholic-shorts.yml`.

## Setup

1. Create a new, empty GitHub repository.
2. Upload all files and folders from this project, preserving their paths.
3. Add the four repository secrets listed above.
4. Open the **Actions** tab and enable workflows if GitHub prompts you.
5. Run **Catholic Shorts Automation** manually once to test.
6. Check the uploaded video in YouTube Studio. It will be private by default.

## Important content review

AI-generated religious content can make mistakes. The generator prompt is designed to favour Catholic sources and avoid unsupported claims, but it cannot guarantee doctrinal or historical accuracy. Review each Short before making it public, especially claims about doctrine, saints, apparitions, miracles, liturgy, and Church history.

## Notes

- The workflow runs on GitHub-hosted runners, so the repository does not need to stay open on your phone or computer.
- Internet access is required during generation, voice synthesis, and upload.
- The default voice is `en-US-GuyNeural`; you can change `TTS_VOICE` in the workflow.
- This is a starter automation project. The first renderer uses graphic-based scenes rather than AI-generated cinematic footage.
