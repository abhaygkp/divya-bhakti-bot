import os
import io
import json
import time
import math
import asyncio
import random
import urllib.parse
import requests
from PIL import Image, ImageDraw
import numpy as np
from google import genai
from google.genai import types
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]


def generate_content():
    client = genai.Client(api_key=GEMINI_API_KEY)
    topics = [
        "Bhagavad Gita ka ek prernadayak shlok aur uska saral Hindi arth",
        "Mahadev Shiv ji se juda ek adbhut rahasya aur bhakti sandesh",
        "Hanuman ji ki bhakti aur sankat mochan mantra ka mahatva",
        "Subah ka shubh bhakti suvichar aur jeevan mein shanti pane ka upay",
        "Shri Krishna ki leela aur karm karne ki seekh",
        "Maa Durga ki shakti aur bhakti ka mahatva"
    ]
    chosen_topic = random.choice(topics)

    prompt = f"""
    Ek 40 second ki Facebook Reel ('Divya Bhakti Sansar' page ke liye) ka content banayein.
    Vishay: {chosen_topic}
    
    Sirf valid JSON format mein jawab dein, jismein yeh 3 keys hon:
    1. "script": Shuddh aur saral Hindi mein 65-80 shabdon ka voiceover text. Shuruat 'Radhe Radhe' ya 'Har Har Mahadev' se karein aur ant mein bolein: 'Aise hi divya vicharon ke liye Divya Bhakti Sansar page ko follow karein.' (Koi bracket ya emoji na likhein).
    2. "caption": Ek akarshak Hindi Facebook caption aur 6 trending bhakti hashtags.
    3. "image_prompts": 4 detailed English prompts (list of 4 strings) jo is script ke scenes ke hisab se divine Hindu devotional art (jaise Lord Krishna, Shiva, Hanuman, glowing temple, sacred diya, divine golden light, cinematic 8k, vertical 9:16, no text) dikhayein.
    """

    models_to_try = ["gemini-3.8-flash", "gemini-3.8-flash-lite", "gemini-2.5-pro"]
    for attempt in range(6):
        model_name = models_to_try[attempt % len(models_to_try)]
        try:
            print(f"Trying {model_name} (attempt {attempt + 1})...")
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            return json.loads(raw_text.strip())
        except Exception as e:
            print(f"Model {model_name} busy/error: {e}")
            time.sleep(8)

    raise RuntimeError("All Gemini attempts failed.")


async def create_voiceover(text, output_file="voice.mp3"):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="-5%")
    await communicate.save(output_file)
    if not os.path.exists(output_file) or os.path.getsize(output_file) < 1000:
        raise RuntimeError("Voiceover file was not generated properly.")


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
    client = genai.Client(api_key=GEMINI_API_KEY)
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

        # Layer 1: Official Google Imagen 3 via GEMINI_API_KEY
        try:
            print(f"Generating Image {i+1} via Google Imagen 3...")
            res = client.models.generate_images(
                model="imagen-3.0-generate-002",
                prompt=full_prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio="9:16",
                    output_mime_type="image/jpeg",
                ),
            )
            if res.generated_images:
                img_bytes = res.generated_images[0].image.image_bytes
                img = Image.open(io.BytesIO(img_bytes)).convert("RGB").resize((720, 1280))
                img.save(filename, "JPEG", quality=92)
                saved = True
                print(f"Image {i+1} generated via Imagen 3.")
        except Exception as e:
            print(f"Imagen 3 unavailable for Image {i+1}: {e}")

        # Layer 2: Pollinations.ai fallback with browser User-Agent
        if not saved:
            encoded_prompt = urllib.parse.quote(full_prompt)
            for attempt in range(2):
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

        # Layer 3: Local spiritual golden-mandala canvas so pipeline never crashes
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


def post_to_facebook(video_path, caption):
    url = f"https://graph-video.facebook.com/v21.0/{FB_PAGE_ID}/videos"
    payload = {
        "access_token": FB_ACCESS_TOKEN,
        "description": caption,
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
    print("Script:", data["script"])

    print("2. Hindi voiceover ban raha hai...")
    asyncio.run(create_voiceover(data["script"]))

    print("3. AI devotional images taiyar ho rahi hain...")
    images = generate_images(data["image_prompts"])

    print("4. Final video render ho rahi hai...")
    video_file = build_video(images)

    print("5. Divya Bhakti Sansar par video upload ho raha hai...")
    post_to_facebook(video_file, data["caption"])
    print("Done! Video successfully posted.")
