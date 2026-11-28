import os
import json
import time
import asyncio
import random
import urllib.parse
import requests
from PIL import Image
import numpy as np
from google import genai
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
            time.sleep(10)

    raise RuntimeError("All Gemini attempts failed due to high server demand.")


async def create_voiceover(text, output_file="voice.mp3"):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="-5%")
    await communicate.save(output_file)


def download_ai_images(prompts):
    image_files = []
    for i, p in enumerate(prompts[:4]):
        encoded_prompt = urllib.parse.quote(
            p + ", vertical portrait 9:16, highly detailed divine indian art, warm spiritual lighting, no text, no watermark"
        )
        seed = random.randint(1, 999999)
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=720&height=1280&seed={seed}&nologo=true"

        filename = f"scene_{i}.jpg"
        for attempt in range(4):
            try:
                res = requests.get(url, timeout=60)
                if res.status_code == 200 and len(res.content) > 5000:
                    with open(filename, "wb") as f:
                        f.write(res.content)
                    image_files.append(filename)
                    print(f"Image {i+1} downloaded.")
                    break
            except Exception as e:
                print(f"Retry {attempt+1} for image {i+1}: {e}")
                time.sleep(4)

    if not image_files:
        raise RuntimeError("No images could be downloaded from Pollinations.ai.")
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
        clip = clip.resize(lambda t: 1 + 0.04 * (t / clip_duration))
        clip = clip.set_position(("center", "center"))
        clips.append(clip)

    final_clip = concatenate_videoclips(clips, method="compose")
    final_clip = final_clip.set_audio(audio)
    final_clip.write_videofile(output_video, fps=24, codec="libx264", audio_codec="aac")
    return output_video


def post_to_facebook(video_path, caption):
    url = f"https://graph-video.facebook.com/v21.0/{FB_PAGE_ID}/videos"
    payload = {
        "access_token": FB_ACCESS_TOKEN,
        "description": caption
    }
    with open(video_path, "rb") as video_file:
        files = {"source": video_file}
        response = requests.post(url, data=payload, files=files)
    result = response.json()
    print("Facebook Response:", result)
    if "error" in result:
        raise RuntimeError(f"Facebook API Error: {result['error']}")


if __name__ == "__main__":
    print("1. Bhakti script aur prompts ban rahe hain...")
    data = generate_content()
    print("Script:", data["script"])

    print("2. Hindi voiceover ban raha hai...")
    asyncio.run(create_voiceover(data["script"]))

    print("3. AI devotional images download ho rahi hain...")
    images = download_ai_images(data["image_prompts"])

    print("4. Final video render ho rahi hai...")
    video_file = build_video(images)

    print("5. Divya Bhakti Sansar par video upload ho raha hai...")
    post_to_facebook(video_file, data["caption"])
    print("Done!")
