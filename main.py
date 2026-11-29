import os
import io
import re
import glob
import json
import time
import math
import asyncio
import random
import textwrap
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS

import requests
import numpy as np
from google import genai
import edge_tts
from moviepy.editor import (
    VideoFileClip,
    AudioFileClip,
    concatenate_videoclips,
)

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()

BOT_HEADERS = {
    "User-Agent": "DivyaBhaktiBot/1.0 (https://github.com/abhaygkp/divya-bhakti-bot; mailto:abhay@example.com)",
    "Accept": "*/*",
}

# Verified fast CDN devotional & spiritual visuals (never blocked on GitHub Actions)
VERIFIED_VISUAL_URLS = [
    "https://upload.wikimedia.org/wikipedia/commons/thumb/3/30/Kedarnath_Temple_in_Rainy_season.jpg/960px-Kedarnath_Temple_in_Rainy_season.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0e/Evening_Ganga_Aarti_at_Dashashwamedh_Ghat%2C_Varanasi.jpg/960px-Evening_Ganga_Aarti_at_Dashashwamedh_Ghat%2C_Varanasi.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c0/Prem_Mandir%2C_Vrindavan%2C_India.jpg/960px-Prem_Mandir%2C_Vrindavan%2C_India.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4e/Krishna_and_Radha_in_a_Pavilion.jpg/960px-Krishna_and_Radha_in_a_Pavilion.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9a/Raja_Ravi_Varma_-_Krishna_as_Envoy.jpg/960px-Raja_Ravi_Varma_-_Krishna_as_Envoy.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a3/Mount_Kailash_north.jpg/960px-Mount_Kailash_north.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d0/Ganga_Aarti_at_Har_Ki_Pauri%2C_Haridwar.jpg/960px-Ganga_Aarti_at_Har_Ki_Pauri%2C_Haridwar.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1d/Diya_deepavali.jpg/960px-Diya_deepavali.jpg",
]

FALLBACK_SCRIPTS = [
    {
        "title": "भगवद गीता का जीवन बदलने वाला उपदेश 🙏 | Shri Krishna Motivational Suvichar",
        "deity_keyword": "Krishna",
        "script": "राधे राधे। श्रीमद्भगवद्गीता में भगवान श्रीकृष्ण कहते हैं, कि मनुष्य का अधिकार केवल कर्म करने में है, उसके फल की चिंता करने में नहीं। जब आप बिना किसी भय और स्वार्थ के अपना कर्तव्य निभाते हैं, तो स्वयं ईश्वर आपके मार्ग की हर बाधा को दूर कर देते हैं। मन को शांत रखें, और प्रभु पर अटूट विश्वास बनाए रखें। ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।",
        "description": "कर्म करो और फल की चिंता प्रभु श्रीकृष्ण पर छोड़ दो। जीवन की हर उलझन को दूर करने वाला श्रीमद्भगवद्गीता का दिव्य संदेश। कमेंट में 'राधे राधे' जरूर लिखें! 🙏✨",
        "seo_tags": "Shri Krishna Suvichar, Bhagavad Gita Quotes in Hindi, Radhe Radhe Status, Morning Bhakti Video, Krishna Vani, Sanatan Dharma, Hindi Motivational Video, Divya Bhakti Sansar",
        "hashtags": "#ShriKrishna #BhagavadGita #RadheRadhe #KrishnaVani #BhaktiReels #Suvichar #SanatanDharma #SpiritualIndia #MorningMotivation #DivyaBhaktiSansar",
    },
    {
        "title": "महादेव की कृपा से हर संकट दूर होगा 🔱 | Har Har Mahadev Bhakti Status",
        "deity_keyword": "Shiva",
        "script": "हर हर महादेव। जीवन में जब भी कोई बड़ा संकट आए, तो घबराएं नहीं, बस सच्चे मन से महादेव का स्मरण करें। भोलेनाथ अपने भक्तों की हर पुकार सुनते हैं, और विष को भी अमृत में बदल देते हैं। श्रद्धा और धैर्य ही शिव भक्ति की सबसे बड़ी शक्ति है। आज का दिन महादेव के आशीर्वाद से मंगलमय हो। ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।",
        "description": "जिनके सिर पर महादेव का हाथ है, उन्हें किसी संकट से डरने की क्या बात है। भोलेनाथ की कृपा पाने के लिए यह दिव्य संदेश जरूर सुनें। कमेंट में 'हर हर महादेव' लिखें! 🔱🕉️",
        "seo_tags": "Har Har Mahadev Status, Lord Shiva Bhakti Video, Bholenath Suvichar, Kedarnath Darshan, Shiv Shakti Quotes, Morning Bhakti Sandesh, Sanatan Dharma, Divya Bhakti Sansar",
        "hashtags": "#HarHarMahadev #Mahadev #Bholenath #ShivShakti #OmNamahShivaya #BhaktiReels #Suvichar #SanatanDharma #ViralBhakti #DivyaBhaktiSansar",
    },
    {
        "title": "संकट मोचन हनुमान जी की अद्भुत शक्ति 🚩 | Jai Bajrangbali Bhakti Video",
        "deity_keyword": "Hanuman",
        "script": "जय श्री राम। जय बजरंगबली। जहां प्रभु श्रीराम का नाम लिया जाता है, वहां हनुमान जी स्वयं अपने भक्तों की रक्षा के लिए उपस्थित रहते हैं। हनुमान चालीसा का नियमित पाठ, मन से हर भय, नकारात्मकता और संकट को दूर कर असीम साहस प्रदान करता है। सच्ची भक्ति से असंभव कार्य भी संभव हो जाते हैं। ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।",
        "description": "संकट कटे मिटे सब पीरा, जो सुमिरै हनुमत बलबीरा। बजरंगबली की कृपा और सकारात्मक ऊर्जा के लिए इस वीडियो को शेयर करें। कमेंट में 'जय श्री राम' लिखें! 🚩🙏",
        "seo_tags": "Jai Hanuman Status, Bajrangbali Bhakti Video, Hanuman Chalisa Benefits, Jai Shri Ram Quotes, Sankat Mochan Hanuman, Morning Devotional Video, Divya Bhakti Sansar",
        "hashtags": "#JaiHanuman #Bajrangbali #JaiShriRam #SankatMochan #HanumanChalisa #BhaktiReels #Suvichar #SanatanDharma #SpiritualVibes #DivyaBhaktiSansar",
    },
]


def format_full_seo_caption(data):
    if "caption" in data and "description" not in data:
        return data["caption"]
    desc = data.get("description", "").strip()
    tags = data.get("seo_tags", "").strip()
    hashtags = data.get("hashtags", "").strip()
    parts = [desc]
    if hashtags:
        parts.append(hashtags)
    if tags:
        parts.append(f"Search Keywords: {tags}")
    return "\n\n".join(parts)


def get_hindi_font(size=44):
    font_path = "NotoSansDevanagari-Bold.ttf"
    if not os.path.exists(font_path):
        try:
            url = "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Bold.ttf"
            r = requests.get(url, headers=BOT_HEADERS, timeout=15)
            if r.status_code == 200 and len(r.content) > 10000:
                with open(font_path, "wb") as f:
                    f.write(r.content)
        except Exception as e:
            print("Font download warning:", e, flush=True)

    if os.path.exists(font_path):
        return ImageFont.truetype(font_path, size)
    return ImageFont.load_default()


def generate_content():
    client = genai.Client(api_key=GEMINI_API_KEY)
    topics = [
        ("भगवद गीता का एक प्रेरणादायक श्लोक और उसका सरल हिंदी अर्थ", "Krishna"),
        ("महादेव शिव जी से जुड़ा एक अद्भुत रहस्य और भक्ति संदेश", "Shiva"),
        ("हनुमान जी की भक्ति और संकट मोचन मंत्र का महत्व", "Hanuman"),
        ("सुबह का शुभ भक्ति सुविचार और मंदिर दर्शन का महत्व", "Hindu temple"),
        ("श्री कृष्ण की लीला और कर्म करने की सीख", "Krishna"),
        ("माँ दुर्गा की शक्ति और भक्ति का महत्व", "Durga"),
    ]
    chosen_topic, deity_kw = random.choice(topics)

    prompt = f"""
    एक 40 सेकंड की Facebook Reel ('Divya Bhakti Sansar' पेज के लिए) का high-SEO कंटेंट बनाएं।
    विषय: {chosen_topic}
    
    सिर्फ valid JSON format में जवाब दें, जिसमें यह 6 keys हों:
    1. "title": High-CTR SEO Facebook Video Title (हिंदी + English keywords mix, 6-10 शब्द)।
    2. "deity_keyword": "{deity_kw}"
    3. "script": शुद्ध देवनागरी हिंदी में 65-80 शब्दों का emotional और natural voiceover text। 5-6 छोटे वाक्य लिखें। अंत में बोलें: 'ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।' (कोई English अक्षर या emoji न लिखें)।
    4. "description": 2-3 लाइनों का SEO-optimized हिंदी Facebook description।
    5. "seo_tags": 8-10 high-search bhakti keywords comma-separated string में।
    6. "hashtags": 10 trending bhakti hashtags space-separated string में।
    """

    for model_name in ["gemini-2.5-flash", "gemini-2.0-flash"]:
        try:
            print(f"Generating SEO content with {model_name}...", flush=True)
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            data = json.loads(raw_text.strip())
            if "deity_keyword" not in data:
                data["deity_keyword"] = deity_kw
            data["caption"] = format_full_seo_caption(data)
            return data
        except Exception as e:
            print(f"{model_name} skipped: {e}", flush=True)
            time.sleep(2)

    print("Using built-in SEO Hindi bhakti script...", flush=True)
    fallback = random.choice(FALLBACK_SCRIPTS).copy()
    fallback["caption"] = format_full_seo_caption(fallback)
    return fallback


def build_natural_hindi_text(text):
    cleaned = re.sub(r"\s+", " ", text).strip()
    cleaned = re.sub(r"\.{2,}", "", cleaned)
    return cleaned


async def _edge_tts_worker(text, output_file, voice):
    natural_text = build_natural_hindi_text(text)
    communicate = edge_tts.Communicate(
        natural_text,
        voice,
        rate="-12%",
        pitch="-3Hz",
    )
    await communicate.save(output_file)


async def try_edge_tts_with_timeout(text, output_file, voice, timeout_sec=25):
    await asyncio.wait_for(_edge_tts_worker(text, output_file, voice), timeout=timeout_sec)


def create_ambient_pad(duration_sec, output_file="ambient_bg.mp3"):
    dur = max(15, int(duration_sec) + 2)
    filter_complex = (
        f"sine=frequency=130.81:duration={dur}[s1];"
        f"sine=frequency=196.00:duration={dur}[s2];"
        "[s1][s2]amix=inputs=2:weights=0.6 0.4,"
        "lowpass=f=380,aecho=0.8:0.85:80:0.35,volume=0.045"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", f"anullsrc=r=44100:cl=stereo:d={dur}",
            "-filter_complex", filter_complex,
            output_file,
        ],
        check=True,
        timeout=30,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return output_file


def create_voiceover(text, output_file="voice.mp3"):
    raw_voice = "raw_voice.mp3"
    voice_ready = False

    for voice in ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural"]:
        try:
            print(f"Trying Edge-TTS ({voice}, max 25s timeout)...", flush=True)
            asyncio.run(try_edge_tts_with_timeout(text, raw_voice, voice, timeout_sec=25))
            if os.path.exists(raw_voice) and os.path.getsize(raw_voice) > 1000:
                print(f"Natural human-like voiceover created via {voice}.", flush=True)
                voice_ready = True
                break
        except Exception as e:
            print(f"Edge-TTS {voice} skipped: {e}", flush=True)

    if not voice_ready:
        raise RuntimeError("TTS failed to generate audio.")

    probe = AudioFileClip(raw_voice)
    dur = probe.duration
    probe.close()

    bg_pad = create_ambient_pad(dur)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", raw_voice,
            "-i", bg_pad,
            "-filter_complex",
            "[0:a]aresample=44100,highpass=f=85,lowpass=f=7200,"
            "equalizer=f=180:t=q:w=1.2:g=3.5,equalizer=f=3200:t=q:w=1.5:g=-2.5,"
            "acompressor=threshold=-20dB:ratio=2.2[v];"
            "[1:a]aresample=44100[bg];"
            "[v][bg]amix=inputs=2:duration=first:dropout_transition=2[out]",
            "-map", "[out]",
            "-b:a", "192k",
            output_file,
        ],
        check=True,
        timeout=30,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print("Studio warm voice + background audio mixed successfully.", flush=True)


def split_into_short_captions(script_text):
    raw_sentences = [s.strip() for s in re.split(r"(?<=[।.!?])\s+", script_text.strip()) if s.strip()]
    chunks = []
    for sent in raw_sentences:
        words = sent.split()
        if len(words) <= 13:
            chunks.append(sent)
        else:
            mid = len(words) // 2
            chunks.append(" ".join(words[:mid]))
            chunks.append(" ".join(words[mid:]))
    return chunks


def fit_to_vertical_9_16(img):
    target_w, target_h = 720, 1280
    img = img.convert("RGB")
    w, h = img.size

    bg = img.resize((target_w, target_h), Image.Resampling.LANCZOS).filter(
        ImageFilter.GaussianBlur(radius=22)
    )
    bg_arr = (np.array(bg, dtype=np.float32) * 0.55).astype(np.uint8)
    canvas = Image.fromarray(bg_arr)

    scale = max(target_w / w, target_h / h)
    if w / h > 1.1:
        scale = min((target_w * 1.15) / w, target_h / h)

    new_w, new_h = int(w * scale), int(h * scale)
    fg = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    x = (target_w - new_w) // 2
    y = (target_h - new_h) // 2
    canvas.paste(fg, (x, y))
    return canvas


def create_caption_overlay_png(sentence_text, out_png="caption_overlay.png", page_title="दिव्य भक्ति संसार"):
    w, h = 720, 1280
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    top_font = get_hindi_font(28)
    draw.rounded_rectangle(
        [(w // 2 - 190, 55), (w // 2 + 190, 110)],
        radius=25,
        fill=(20, 12, 5, 200),
        outline=(255, 205, 85, 240),
        width=2,
    )
    bbox_top = draw.textbbox((0, 0), page_title, font=top_font)
    tw = bbox_top[2] - bbox_top[0]
    draw.text(
        ((w - tw) // 2, 66),
        page_title,
        font=top_font,
        fill=(255, 222, 120, 255),
    )

    if sentence_text:
        body_font = get_hindi_font(34)
        wrapped = textwrap.fill(sentence_text.strip(), width=28)
        lines = wrapped.split("\n")
        line_h = 48
        box_h = len(lines) * line_h + 44
        y_top = h - box_h - 135

        draw.rounded_rectangle(
            [(36, y_top), (w - 36, y_top + box_h)],
            radius=26,
            fill=(15, 10, 5, 215),
            outline=(255, 200, 80, 235),
            width=2,
        )

        curr_y = y_top + 22
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=body_font)
            lw = bbox[2] - bbox[0]
            draw.text(
                ((w - lw) // 2, curr_y),
                line,
                font=body_font,
                fill=(255, 250, 235, 255),
            )
            curr_y += line_h

    overlay.save(out_png, "PNG")
    return out_png


def animate_image_to_moving_clip(bg_jpg_path, overlay_png_path, duration_sec, scene_idx, out_mp4):
    fps = 24
    total_frames = max(24, int(math.ceil(duration_sec * fps)))
    if scene_idx % 2 == 0:
        zoom_expr = "min(zoom+0.0009,1.15)"
    else:
        zoom_expr = "if(eq(on,1),1.14,max(zoom-0.0009,1.0))"

    filter_complex = (
        f"[0:v]scale=1440:2560,"
        f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s=720x1280:fps={fps}[bg];"
        f"[bg][1:v]overlay=0:0,format=yuv420p[out]"
    )

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", bg_jpg_path,
            "-i", overlay_png_path,
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-t", f"{duration_sec:.2f}",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-pix_fmt", "yuv420p",
            out_mp4,
        ],
        check=True,
        timeout=45,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_mp4


def process_local_video_scene(raw_vid_path, overlay_png, duration_sec, out_mp4):
    filter_complex = (
        "[0:v]scale=720:1280:force_original_aspect_ratio=increase,"
        "crop=720:1280,setsar=1[bg];"
        "[bg][1:v]overlay=0:0,format=yuv420p[out]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-stream_loop", "-1",
            "-i", raw_vid_path,
            "-i", overlay_png,
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-t", f"{duration_sec:.2f}",
            "-an",
            "-r", "24",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-pix_fmt", "yuv420p",
            out_mp4,
        ],
        check=True,
        timeout=60,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_mp4


def prepare_visual_pool(needed_count):
    # Priority 1: Any .mp4 or .jpg/.png inside repo's assets/ folder
    local_mp4s = sorted(glob.glob("assets/*.mp4") + glob.glob("assets/*.MP4"))
    if local_mp4s:
        random.shuffle(local_mp4s)
        print(f"Using {len(local_mp4s)} local .mp4 videos from assets/ folder.", flush=True)
        return [("video", p) for p in local_mp4s]

    local_imgs = sorted(
        glob.glob("assets/*.jpg") + glob.glob("assets/*.jpeg") + glob.glob("assets/*.png")
    )
    if local_imgs:
        random.shuffle(local_imgs)
        pool = []
        for idx, img_p in enumerate(local_imgs):
            out_bg = f"local_bg_{idx}.jpg"
            fit_to_vertical_9_16(Image.open(img_p)).save(out_bg, "JPEG", quality=93)
            pool.append(("image", out_bg))
        print(f"Using {len(pool)} local images from assets/ folder.", flush=True)
        return pool

    # Priority 2: Verified fast devotional HD gallery (with polite 1.5s spacing)
    urls = VERIFIED_VISUAL_URLS.copy()
    random.shuffle(urls)
    downloaded_imgs = []
    for idx, u in enumerate(urls):
        if len(downloaded_imgs) >= needed_count:
            break
        try:
            r = requests.get(u, headers=BOT_HEADERS, timeout=15)
            if r.status_code == 200 and len(r.content) > 10000:
                out_bg = f"cdn_bg_{idx}.jpg"
                raw_img = Image.open(io.BytesIO(r.content))
                fit_to_vertical_9_16(raw_img).save(out_bg, "JPEG", quality=93)
                downloaded_imgs.append(("image", out_bg))
                print(f"Loaded HD devotional visual {len(downloaded_imgs)}/{needed_count}.", flush=True)
                time.sleep(1.5)
        except Exception as e:
            print(f"Visual download retry: {e}", flush=True)

    if not downloaded_imgs:
        raise RuntimeError(
            "External gallery unreachable. Please upload 5-6 .jpg or .mp4 files inside an 'assets/' folder in your repo."
        )
    return downloaded_imgs


def generate_video_scenes(script_text, total_audio_duration):
    caption_chunks = split_into_short_captions(script_text)
    num_scenes = max(4, min(len(caption_chunks), 8))
    scene_duration = (total_audio_duration + 0.5) / num_scenes

    visual_pool = prepare_visual_pool(num_scenes)
    clip_files = []

    for i in range(num_scenes):
        kind, src_path = visual_pool[i % len(visual_pool)]
        ov_path = f"scene_ov_{i}.png"
        out_mp4 = f"scene_clip_{i}.mp4"

        scene_quote = caption_chunks[i] if i < len(caption_chunks) else caption_chunks[-1]
        create_caption_overlay_png(scene_quote, out_png=ov_path)

        if kind == "video":
            process_local_video_scene(src_path, ov_path, scene_duration, out_mp4)
        else:
            animate_image_to_moving_clip(src_path, ov_path, scene_duration, i, out_mp4)

        print(f"Scene {i+1}/{num_scenes} rendered cleanly!", flush=True)
        clip_files.append(out_mp4)

    return clip_files


def build_final_video(clip_files, audio_file="voice.mp3", output_video="final_bhakti_reel.mp4"):
    audio = AudioFileClip(audio_file)
    video_clips = [VideoFileClip(mp4_path) for mp4_path in clip_files]

    final_clip = concatenate_videoclips(video_clips, method="compose")
    final_clip = final_clip.set_audio(audio)
    final_clip.write_videofile(
        output_video,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="ultrafast",
        threads=4,
        logger=None,
    )
    audio.close()
    for vc in video_clips:
        vc.close()
    final_clip.close()
    return output_video


def resolve_page_credentials():
    me_res = requests.get(
        "https://graph.facebook.com/v21.0/me",
        params={"access_token": FB_ACCESS_TOKEN, "fields": "id,name"},
        timeout=20,
    ).json()

    if me_res.get("id") == FB_PAGE_ID or "दिव्य भक्ति" in me_res.get("name", ""):
        return me_res["id"], FB_ACCESS_TOKEN

    accounts_res = requests.get(
        "https://graph.facebook.com/v21.0/me/accounts",
        params={"access_token": FB_ACCESS_TOKEN, "limit": 100},
        timeout=20,
    ).json()

    for page in accounts_res.get("data", []):
        if page.get("id") == FB_PAGE_ID or "दिव्य भक्ति" in page.get("name", ""):
            return page["id"], page["access_token"]

    raise RuntimeError(f"Could not verify Page {FB_PAGE_ID} from token: {me_res}")


def post_to_facebook(video_path, title, caption):
    target_page_id, page_token = resolve_page_credentials()
    url = f"https://graph-video.facebook.com/v21.0/{target_page_id}/videos"
    payload = {
        "access_token": page_token,
        "title": title,
        "description": caption,
    }
    with open(video_path, "rb") as video_file:
        files = {"source": ("bhakti_reel.mp4", video_file, "video/mp4")}
        response = requests.post(url, data=payload, files=files, timeout=120)
    result = response.json()
    print("Facebook Response:", result, flush=True)
    if response.status_code != 200 or "error" in result:
        raise RuntimeError(f"Facebook API Error: {result}")


if __name__ == "__main__":
    print("1. SEO Bhakti script, title, hashtags aur keywords ban rahe hain...", flush=True)
    data = generate_content()
    print("Title:", data.get("title", ""), flush=True)
    print("Script:", data["script"], flush=True)

    print("2. Natural human-like Hindi voiceover + background music ban raha hai...", flush=True)
    create_voiceover(data["script"])
    probe_audio = AudioFileClip("voice.mp3")
    voice_duration = probe_audio.duration
    probe_audio.close()

    print("3. Moving HD devotional video scenes + Hindi captions taiyar ho rahe hain...", flush=True)
    scene_clips = generate_video_scenes(
        data["script"],
        voice_duration,
    )

    print("4. Final video render ho rahi hai...", flush=True)
    video_file = build_final_video(scene_clips)

    # Testing mode: Facebook upload abhi band rakha gaya hai
    # print("5. Divya Bhakti Sansar par SEO post ke saath video upload ho raha hai...", flush=True)
    # post_to_facebook(
    #     video_file,
    #     data.get("title", "दिव्य भक्ति संदेश"),
    #     data["caption"],
    # )
    print("Done! Preview video ready in GitHub Artifacts.", flush=True)
