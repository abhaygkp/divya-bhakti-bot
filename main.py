import os
import io
import re
import json
import time
import math
import asyncio
import random
import subprocess
import urllib.parse
from PIL import Image, ImageDraw

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS

import requests
import numpy as np
from google import genai
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()


def generate_content():
    client = genai.Client(api_key=GEMINI_API_KEY)
    topics = [
        "भगवद गीता का एक प्रेरणादायक श्लोक और उसका सरल हिंदी अर्थ",
        "महादेव शिव जी से जुड़ा एक अद्भुत रहस्य और भक्ति संदेश",
        "हनुमान जी की भक्ति और संकट मोचन मंत्र का महत्व",
        "सुबह का शुभ भक्ति सुविचार और जीवन में शांति पाने का उपाय",
        "श्री कृष्ण की लीला और कर्म करने की सीख",
        "माँ दुर्गा की शक्ति और भक्ति का महत्व"
    ]
    chosen_topic = random.choice(topics)

    prompt = f"""
    एक 40 सेकंड की Facebook Reel ('Divya Bhakti Sansar' पेज के लिए) का कंटेंट बनाएं।
    विषय: {chosen_topic}
    
    सिर्फ valid JSON format में जवाब दें, जिसमें यह 5 keys हों:
    1. "title": एक आकर्षक और छोटा हिंदी Facebook वीडियो टाइटल (5-8 शब्द)।
    2. "script": शुद्ध देवनागरी हिंदी (Devanagari Hindi script, जैसे 'राधे राधे' या 'हर हर महादेव') में 65-80 शब्दों का voiceover text। अंत में बोलें: 'ऐसे ही दिव्य विचारों के लिए दिव्य भक्ति संसार पेज को फॉलो करें।' (कोई English अक्षर, bracket या emoji न लिखें)।
    3. "caption": एक आकर्षक हिंदी Facebook description और 6 trending bhakti hashtags।
    4. "tags": 8 searchable bhakti keywords ki list (jaise ["Bhakti", "Mahadev", "Krishna", "Suvichar", "DivyaBhaktiSansar"])।
    5. "image_prompts": 4 detailed English prompts (list of 4 strings) जो इस script के scenes के हिसाब से divine Hindu devotional art (जैसे Lord Krishna, Shiva, Hanuman, glowing temple, sacred diya, divine golden light, cinematic 8k, vertical 9:16, no text) दिखाएं।
    """

    for attempt in range(5):
        try:
            print(f"Generating script with gemini-3.8-flash (attempt {attempt + 1})...")
            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=prompt,
            )
            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            return json.loads(raw_text.strip())
        except Exception as e:
            print(f"Gemini busy/error: {e}")
            time.sleep(8)

    raise RuntimeError("All Gemini attempts failed.")


async def try_edge_tts(text, output_file, voice):
    communicate = edge_tts.Communicate(text, voice, rate="-5%")
    await communicate.save(output_file)


def split_text_chunks(text, max_len=170):
    sentences = re.split(r'(?<=[।.!?])\s+', text.strip())
    chunks = []
    current = ""
    for s in sentences:
        if not s:
            continue
        if len(current) + len(s) + 1 <= max_len:
            current = (current + " " + s).strip()
        else:
            if current:
                chunks.append(current)
            current = s[:max_len]
    if current:
        chunks.append(current)
    return chunks


def create_voiceover(text, output_file="voice.mp3"):
    for voice in ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural"]:
        for attempt in range(2):
            try:
                print(f"Trying Edge-TTS ({voice}, attempt {attempt + 1})...")
                asyncio.run(try_edge_tts(text, output_file, voice))
                if os.path.exists(output_file) and os.path.getsize(output_file) > 1000:
                    print(f"Voiceover created successfully via {voice}.")
                    return
            except Exception as e:
                print(f"Edge-TTS {voice} failed: {e}")
                time.sleep(3)

    try:
        print("Falling back to Google Hindi TTS...")
        chunks = split_text_chunks(text, max_len=170)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        with open(output_file, "wb") as out_f:
            for idx, chunk in enumerate(chunks):
                q = urllib.parse.quote(chunk)
                tts_url = f"https://translate.google.com/translate_tts?ie=UTF-8&q={q}&tl=hi&client=tw-ob"
                r = requests.get(tts_url, headers=headers, timeout=30)
                if r.status_code == 200 and len(r.content) > 500:
                    out_f.write(r.content)
                else:
                    raise RuntimeError(f"Google TTS chunk {idx} failed")
                time.sleep(0.5)
        if os.path.exists(output_file) and os.path.getsize(output_file) > 1000:
            print("Voiceover created successfully via Google Hindi TTS.")
            return
    except Exception as e:
        print(f"Google Hindi TTS failed: {e}")

    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi", "-i",
            "sine=frequency=432:duration=25", "-af", "volume=0.15",
            output_file
        ],
        check=True,
    )


def create_fallback_spiritual_image(filename, variant=0):
    width, height = 720, 1280
    palettes = [
        ((35, 10, 5), (210, 105, 20), (255, 215, 110)),
        ((15, 15, 45), (90, 60, 160), (255, 225, 150)),
        ((45, 15, 15), (185, 55, 25), (255, 200, 90)),
        ((20, 30, 15), (160, 110, 30), (255, 235, 160)),
    ]
    c1, c2, glow = palettes[variant % len(palettes)]

    y = np.linspace(0, 1, height)[:, None]
    x = np.linspace(0, 1, width)[None, :]
    dist = np.sqrt((x - 0.5) ** 2 + ((y - 0.45) * 1.4) ** 2)
    glow_mask = np.clip(1.0 - dist * 1.4, 0, 1) ** 2

    img_arr = np.zeros((height, width, 3), dtype=np.float32)
    for ch in range(3):
        base = c1[ch] * (1 - y) + c2[ch] * y
        img_arr[:, :, ch] = np.clip(base + glow[ch] * glow_mask * 0.75, 0, 255)

    img = Image.fromarray(img_arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    cx, cy = width // 2, int(height * 0.45)
    for r in range(60, 340, 45):
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 220, 130), width=2)
    for angle in range(0, 360, 15):
        rad = math.radians(angle)
        x2 = cx + int(320 * math.cos(rad))
        y2 = cy + int(320 * math.sin(rad))
        draw.line((cx, cy, x2, y2), fill=(255, 200, 100), width=1)

    img.save(filename, "JPEG", quality=92)


def generate_images(prompts):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    }
    image_files = []

    for i, p in enumerate(prompts[:4]):
        filename = f"scene_{i}.jpg"
        full_prompt = (
            f"{p}, vertical portrait 9:16, highly detailed divine Hindu devotional art, "
            "warm golden spiritual lighting, cinematic 8k, no text, no watermark"
        )
        saved = False

        encoded_prompt = urllib.parse.quote(full_prompt)
        for attempt in range(3):
            try:
                seed = random.randint(1, 999999)
                url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=720&height=1280&seed={seed}&nologo=true"
                r = requests.get(url, headers=headers, timeout=45)
                if r.status_code == 200 and len(r.content) > 5000:
                    img = Image.open(io.BytesIO(r.content)).convert("RGB").resize((720, 1280))
                    img.save(filename, "JPEG", quality=92)
                    saved = True
                    print(f"Image {i+1} downloaded via Pollinations.")
                    break
            except Exception as e:
                print(f"Pollinations retry {attempt+1} failed for Image {i+1}: {e}")
                time.sleep(3)

        if not saved:
            print(f"Using built-in spiritual canvas for Image {i+1}.")
            create_fallback_spiritual_image(filename, variant=i)

        image_files.append(filename)

    return image_files


def build_video(image_files, audio_file="voice.mp3", output_video="final_bhakti_reel.mp4"):
    audio = AudioFileClip(audio_file)
    total_duration = audio.duration + 1.0
    clip_duration = total_duration / len(image_files)

    clips = []
    for img_path in image_files:
        img = Image.open(img_path).convert("RGB").resize((720, 1280))
        img_array = np.array(img)

        clip = ImageClip(img_array).set_duration(clip_duration)
        clip = clip.resize(lambda t: 1.0 + 0.04 * (t / clip_duration))
        clip = clip.set_position(("center", "center"))
        clips.append(clip)

    final_clip = concatenate_videoclips(clips, method="compose")
    final_clip = final_clip.set_audio(audio)
    final_clip.write_videofile(
        output_video,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        logger=None,
    )
    audio.close()
    final_clip.close()
    return output_video


def resolve_page_credentials():
    # Check if token is already a Page Access Token
    me_res = requests.get(
        "https://graph.facebook.com/v21.0/me",
        params={"access_token": FB_ACCESS_TOKEN, "fields": "id,name,category"},
        timeout=30,
    ).json()
    print("Token /me info:", me_res)

    if "category" in me_res:
        # Token belongs directly to the Page
        return me_res["id"], FB_ACCESS_TOKEN

    # If User Access Token was given, fetch managed Pages
    accounts_res = requests.get(
        "https://graph.facebook.com/v21.0/me/accounts",
        params={"access_token": FB_ACCESS_TOKEN},
        timeout=30,
    ).json()
    print("Managed Pages response:", accounts_res)

    pages = accounts_res.get("data", [])
    for page in pages:
        if "divya bhakti" in page.get("name", "").lower() or page.get("id") == FB_PAGE_ID:
            return page["id"], page["access_token"]
    if pages:
        return pages[0]["id"], pages[0]["access_token"]

    raise RuntimeError(
        "Could not resolve Page Access Token. Please generate a Page Access Token for 'Divya Bhakti Sansar' in Graph API Explorer."
    )


def post_to_facebook(video_path, title, caption, tags):
    target_page_id, page_token = resolve_page_credentials()
    print(f"Uploading to Page ID: {target_page_id}")

    url = f"https://graph-video.facebook.com/v21.0/{target_page_id}/videos"
    payload = {
        "access_token": page_token,
        "title": title,
        "description": caption,
        "tags": json.dumps(tags, ensure_ascii=False),
    }
    with open(video_path, "rb") as video_file:
        files = {"source": ("bhakti_reel.mp4", video_file, "video/mp4")}
        response = requests.post(url, data=payload, files=files, timeout=180)
    result = response.json()
    print("Facebook Response:", result)
    if response.status_code != 200 or "error" in result:
        raise RuntimeError(f"Facebook API Error: {result}")


if __name__ == "__main__":
    print("1. Bhakti script aur prompts ban rahe hain...")
    data = generate_content()
    print("Title:", data.get("title", ""))
    print("Script:", data["script"])

    print("2. Hindi voiceover ban raha hai...")
    create_voiceover(data["script"])

    print("3. AI devotional images taiyar ho rahi hain...")
    images = generate_images(data["image_prompts"])

    print("4. Final video render ho rahi hai...")
    video_file = build_video(images)

    print("5. Divya Bhakti Sansar par video upload ho raha hai...")
    post_to_facebook(
        video_file,
        data.get("title", "दिव्य भक्ति संदेश"),
        data["caption"],
        data.get("tags", ["Bhakti", "DivyaBhaktiSansar"]),
    )
    print("Done! Video successfully posted.")
