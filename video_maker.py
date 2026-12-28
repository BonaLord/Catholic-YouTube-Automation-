import json
import math
import os
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
BG1 = (10, 29, 43)
BG2 = (23, 67, 67)
GOLD = (220, 183, 105)
WHITE = (250, 248, 239)

def run(cmd):
    print("RUN:", " ".join(map(str, cmd[:8])), "...")
    subprocess.run(cmd, check=True)

def duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True
    )
    return float(result.stdout.strip())

def font(size, bold=True):
    options = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for p in options:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def wrap(draw, text, fnt, max_width):
    words, lines, line = text.split(), [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0, 0), test, font=fnt)[2] <= max_width:
            line = test
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    return lines

def make_card(path, scene, index, total):
    im = Image.new("RGB", (W, H), BG1)
    px = im.load()
    # Subtle vertical gradient and decorative geometry.
    for y in range(H):
        t = y / H
        c = tuple(int(BG1[k] * (1-t) + BG2[k] * t) for k in range(3))
        for x in range(W):
            px[x, y] = c
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse((650, -220, 1320, 450), outline=(*GOLD, 90), width=5)
    d.ellipse((-300, 1320, 400, 2020), outline=(*GOLD, 70), width=5)
    d.rounded_rectangle((72, 105, 1008, 1815), radius=48, outline=(*GOLD, 120), width=3)
    d.text((115, 155), "CATHOLIC FAITH", font=font( thirty := 30), fill=(*GOLD, 255))
    d.text((900, 155), f"{index+1:02d}/{total:02d}", font=font(28), fill=(*WHITE, 220), anchor="ra")

    visual = scene.get("visual", "A symbolic Catholic illustration")
    overlay = scene.get("overlay_text", "")
    # Graphic symbol changes by scene; no external copyrighted images required.
    symbols = ["✦", "✝", "◉", "✧", "✝"]
    d.text((540, 650), symbols[index % len(symbols)], font=font(230), fill=(*GOLD, 255), anchor="mm")
    d.line((220, 820, 860, 820), fill=(*GOLD, 170), width=4)

    f = font(66)
    lines = wrap(d, overlay.upper(), f, 790)
    y = 900
    for line in lines[:3]:
        d.text((540, y), line, font=f, fill=(*WHITE, 255), anchor="mm",
               stroke_width=2, stroke_fill=(0, 0, 0, 120))
        y += 95

    small = font(27, False)
    desc_lines = wrap(d, visual, small, 760)
    y = 1330
    for line in desc_lines[:4]:
        d.text((540, y), line, font=small, fill=(225, 232, 226, 230), anchor="mm")
        y += 44
    d.text((540, 1695), "LEARN • REFLECT • LIVE THE FAITH", font=font(24), fill=(*GOLD, 255), anchor="mm")
    im.save(path, quality=94)

def make_srt(script, seconds, out):
    words = script.split()
    chunks = [" ".join(words[i:i+6]) for i in range(0, len(words), 6)]
    total_words = max(1, len(words))
    lines = []
    cursor = 0.0
    for i, chunk in enumerate(chunks, 1):
        span = seconds * (len(chunk.split()) / total_words)
        start, end = cursor, min(seconds, cursor + span)
        def ts(s):
            ms = int(round(s * 1000))
            h, ms = divmod(ms, 3600000)
            m, ms = divmod(ms, 60000)
            sec, ms = divmod(ms, 1000)
            return f"{h:02}:{m:02}:{sec:02},{ms:03}"
        lines += [str(i), f"{ts(start)} --> {ts(end)}", chunk, ""]
        cursor = end
    out.write_text("\n".join(lines), encoding="utf-8")

def main():
    paths = sorted((ROOT / "generated").glob("content_*.json"), reverse=True)
    if not paths:
        raise RuntimeError("No content JSON found.")
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    audio = ROOT / "audio" / "latest.mp3"
    if not audio.exists():
        raise RuntimeError("Voiceover missing. Run voiceover.py first.")
    total = duration(audio)
    scenes = data["visual_scenes"]
    temp = ROOT / "videos" / "scenes"
    temp.mkdir(parents=True, exist_ok=True)
    segments = []
    scene_duration = total / len(scenes)
    for i, scene in enumerate(scenes):
        image_path = temp / f"scene_{i}.png"
        video_path = temp / f"scene_{i}.mp4"
        make_card(image_path, scene, i, len(scenes))
        frames = max(1, math.ceil(scene_duration * FPS))
        # Gentle zoom gives the static graphic a moving-video feel.
        vf = f"scale=1200:2134,zoompan=z='min(zoom+0.0005,1.08)':d={frames}:s={W}x{H}:fps={FPS},setsar=1"
        run(["ffmpeg", "-y", "-loop", "1", "-i", str(image_path), "-t", f"{scene_duration:.3f}",
             "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
             "-pix_fmt", "yuv420p", str(video_path)])
        segments.append(video_path)

    concat_file = temp / "concat.txt"
    concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in segments), encoding="utf-8")
    silent = temp / "silent.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-c", "copy", str(silent)])

    srt = temp / "captions.srt"
    make_srt(data["script"], total, srt)
    final = ROOT / "videos" / "latest.mp4"
    # Subtitles are burned in; use a readable lower-safe-area style.
    subtitle_filter = f"subtitles={srt.as_posix()}:force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00101010,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=150,MarginL=75,MarginR=75'"
    run(["ffmpeg", "-y", "-i", str(silent), "-i", str(audio), "-vf", subtitle_filter,
         "-map", "0:v:0", "-map", "1:a:0", "-t", f"{total:.3f}", "-c:v", "libx264",
         "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(final)])
    print(f"Video rendered: {final}")

if __name__ == "__main__":
    main()
