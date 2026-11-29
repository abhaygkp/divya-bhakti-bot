import os
import io
import re
import json
import time
import math
import base64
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
from google.genai import types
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
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

FALLBACK_SCRIPTS = [
    {
        "title": "भगवद गीता का जीवन बदलने वाला उपदेश 🙏 | Shri Krishna Motivational Suvichar",
        "deity_keyword": "Krishna",
        "script": "राधे राधे। श्रीमद्भगवद्गीता में भगवान श्रीकृष्ण कहते हैं, कि मनुष्य का अधिकार केवल कर्म करने में है, उसके फल की चिंता करने में नहीं। जब आप बिना किसी भय और स्वार्थ के अपना कर्तव्य निभाते हैं, तो स्वयं ईश्वर आपके मार्ग की हर बाधा को दूर कर देते हैं। मन को शांत रखें, और प्रभु पर अटूट विश्वास बनाए रखें। ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।",
        "description": "कर्म करो और फल की चिंता प्रभु श्रीकृष्ण पर छोड़ दो। जीवन की हर उलझन को दूर करने वाला श्रीमद्भगवद्गीता का दिव्य संदेश। कमेंट में 'राधे राधे' जरूर लिखें! 🙏✨",
        "seo_tags": "Shri Krishna Suvichar, Bhagavad Gita Quotes in Hindi, Radhe Radhe Status, Morning Bhakti Video, Krishna Vani, Sanatan Dharma, Hindi Motivational Video, Divya Bhakti Sansar",
        "hashtags": "#ShriKrishna #BhagavadGita #RadheRadhe #KrishnaVani #BhaktiReels #Suvichar #SanatanDharma #SpiritualIndia #MorningMotivation #DivyaBhaktiSansar",
        "image_prompts": [
            "Divine golden bamboo flute with vibrant peacock feather resting on pink lotus petals beside Yamuna river at golden sunrise, realistic Indian devotional art, vertical 9:16, no text",
            "Sacred open Bhagavad Gita book on carved wooden stand surrounded by glowing brass oil diyas and marigold flowers, warm divine sunbeams, vertical 9:16, no text",
            "Magnificent ancient Prem Mandir temple in Vrindavan illuminated with warm golden lights at twilight, peaceful spiritual atmosphere, vertical 9:16, realistic photography",
            "Glowing golden brass oil lamps diyas arranged on ancient stone temple steps with rose petals at dusk, warm bokeh light, vertical 9:16, hyper realistic",
            "Divine golden sunrays piercing through morning mist over sacred river Ganga at Varanasi ghats with temple spires, vertical 9:16, cinematic 8k",
            "Ornate ancient Indian brass temple bells hanging in golden sunlight with incense smoke rising gently, peaceful spiritual mood, vertical 9:16, realistic",
            "Radiant golden sunrise over sacred temple kalash dome with glowing divine aura in sky, serene spiritual artwork, vertical 9:16, no text"
        ],
    },
    {
        "title": "महादेव की कृपा से हर संकट दूर होगा 🔱 | Har Har Mahadev Bhakti Status",
        "deity_keyword": "Shiva",
        "script": "हर हर महादेव। जीवन में जब भी कोई बड़ा संकट आए, तो घबराएं नहीं, बस सच्चे मन से महादेव का स्मरण करें। भोलेनाथ अपने भक्तों की हर पुकार सुनते हैं, और विष को भी अमृत में बदल देते हैं। श्रद्धा और धैर्य ही शिव भक्ति की सबसे बड़ी शक्ति है। आज का दिन महादेव के आशीर्वाद से मंगलमय हो। ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।",
        "description": "जिनके सिर पर महादेव का हाथ है, उन्हें किसी संकट से डरने की क्या बात है। भोलेनाथ की कृपा पाने के लिए यह दिव्य संदेश जरूर सुनें। कमेंट में 'हर हर महादेव' लिखें! 🔱🕉️",
        "seo_tags": "Har Har Mahadev Status, Lord Shiva Bhakti Video, Bholenath Suvichar, Kedarnath Darshan, Shiv Shakti Quotes, Morning Bhakti Sandesh, Sanatan Dharma, Divya Bhakti Sansar",
        "hashtags": "#HarHarMahadev #Mahadev #Bholenath #ShivShakti #OmNamahShivaya #BhaktiReels #Suvichar #SanatanDharma #ViralBhakti #DivyaBhaktiSansar",
        "image_prompts": [
            "Majestic ancient Kedarnath temple surrounded by snow-capped Himalayan peaks bathed in golden morning sunbeams, vertical 9:16, realistic photography",
            "Sacred black stone Shivling adorned with fresh green bilva leaves, rudraksha beads and glowing brass oil diyas inside temple sanctum, vertical 9:16, realistic",
            "Sacred iron Trishul and Damru silhouette against dramatic golden sunrise clouds in snow-covered Himalayas, spiritual atmosphere, vertical 9:16, cinematic 8k",
            "Grand evening Ganga Aarti at Dashashwamedh Ghat Varanasi with glowing multi-tiered fire lamps and reflections on river, vertical 9:16, realistic",
            "Sacred snow-covered Mount Kailash glowing in golden dawn light with serene turquoise lake below, spiritual landscape, vertical 9:16, 8k",
            "Ancient stone Shiva temple courtyard with glowing oil diyas, incense smoke and warm golden light rays, peaceful devotional mood, vertical 9:16",
            "Crescent moon shining softly above snow-capped Himalayan mountain peak at twilight with golden spiritual glow, vertical 9:16, realistic"
        ],
    },
    {
        "title": "संकट मोचन हनुमान जी की अद्भुत शक्ति 🚩 | Jai Bajrangbali Bhakti Video",
        "deity_keyword": "Hanuman",
        "script": "जय श्री राम। जय बजरंगबली। जहां प्रभु श्रीराम का नाम लिया जाता है, वहां हनुमान जी स्वयं अपने भक्तों की रक्षा के लिए उपस्थित रहते हैं। हनुमान चालीसा का नियमित पाठ, मन से हर भय, नकारात्मकता और संकट को दूर कर असीम साहस प्रदान करता है। सच्ची भक्ति से असंभव कार्य भी संभव हो जाते हैं। ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।",
        "description": "संकट कटे मिटे सब पीरा, जो सुमिरै हनुमत बलबीरा। बजरंगबली की कृपा और सकारात्मक ऊर्जा के लिए इस वीडियो को शेयर करें। कमेंट में 'जय श्री राम' लिखें! 🚩🙏",
        "seo_tags": "Jai Hanuman Status, Bajrangbali Bhakti Video, Hanuman Chalisa Benefits, Jai Shri Ram Quotes, Sankat Mochan Hanuman, Morning Devotional Video, Divya Bhakti Sansar",
        "hashtags": "#JaiHanuman #Bajrangbali #JaiShriRam #SankatMochan #HanumanChalisa #BhaktiReels #Suvichar #SanatanDharma #SpiritualVibes #DivyaBhaktiSansar",
        "image_prompts": [
            "Ornate golden Gada mace resting on carved stone pedestal surrounded by glowing oil diyas and marigold flowers at sunrise, vertical 9:16, realistic 8k",
            "Grand ancient Hindu temple illuminated with hundreds of glowing clay diyas at dusk, warm golden spiritual atmosphere, vertical 9:16, realistic photography",
            "Sacred saffron Hindu temple flag fluttering gracefully against golden sunrise clouds over ancient mandir spire, vertical 9:16, cinematic 8k",
            "Glowing brass diya flame with fresh orange marigold garlands and vermilion tilak on temple altar, warm divine lighting, vertical 9:16, hyper realistic",
            "Majestic golden sunrise rays shining behind ancient Indian temple tower with flying birds in peaceful morning sky, vertical 9:16, realistic",
            "Traditional Indian temple courtyard with rows of glowing oil lamps and fragrant incense smoke at evening prayer, vertical 9:16, realistic",
            "Sacred mountain peak glowing in golden sunrise light with divine sunbeams radiating across sky, spiritual devotional art, vertical 9:16"
        ],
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
    
    सिर्फ valid JSON format में जवाब दें, जिसमें यह 7 keys हों:
    1. "title": High-CTR SEO Facebook Video Title (हिंदी + English keywords mix, 6-10 शब्द)।
    2. "deity_keyword": "{deity_kw}"
    3. "script": शुद्ध देवनागरी हिंदी में 65-80 शब्दों का emotional और natural voiceover text। 5-6 छोटे वाक्य लिखें। अंत में बोलें: 'ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।' (कोई English अक्षर या emoji न लिखें)।
    4. "description": 2-3 लाइनों का SEO-optimized हिंदी Facebook description।
    5. "seo_tags": 8-10 high-search bhakti keywords comma-separated string में।
    6. "hashtags": 10 trending bhakti hashtags space-separated string में।
    7. "image_prompts": 7 detailed English prompts (list of 7 strings) जो scenic Indian temple architecture, glowing diyas, sacred lotus, Himalayan sunrise, Ganga aarti, flute & peacock feather, aur divine spiritual atmosphere (vertical 9:16, no human faces, no text) दिखाएं।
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


def generate_image_with_gemini_api(client, prompt_text, out_jpg):
    full_prompt = (
        f"{prompt_text}, vertical 9:16 portrait aspect ratio, realistic Indian devotional photography "
        "and divine spiritual art, warm golden lighting, ultra detailed 8k, no text, no watermark"
    )

    # 1. Try official Imagen 3 via Gemini API
    for imagen_model in ["imagen-3.0-generate-002", "imagen-3.0-fast-generate-001"]:
        try:
            res = client.models.generate_images(
                model=imagen_model,
                prompt=full_prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio="9:16",
                    output_mime_type="image/jpeg",
                ),
            )
            if res.generated_images:
                img_bytes = res.generated_images[0].image.image_bytes
                img = Image.open(io.BytesIO(img_bytes)).convert("RGB").resize((720, 1280), Image.Resampling.LANCZOS)
                img.save(out_jpg, "JPEG", quality=93)
                print(f"Generated AI image via {imagen_model}.", flush=True)
                return True
        except Exception as e:
            print(f"{imagen_model} skipped: {e}", flush=True)

    # 2. Try Gemini native image generation models
    for gem_img_model in ["gemini-2.5-flash-image", "gemini-2.0-flash-exp-image-generation"]:
        try:
            res = client.models.generate_content(
                model=gem_img_model,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                ),
            )
            for cand in getattr(res, "candidates", []) or []:
                for part in getattr(cand.content, "parts", []) or []:
                    if getattr(part, "inline_data", None) and part.inline_data.data:
                        raw_bytes = part.inline_data.data
                        if isinstance(raw_bytes, str):
                            raw_bytes = base64.b64decode(raw_bytes)
                        img = Image.open(io.BytesIO(raw_bytes)).convert("RGB").resize((720, 1280), Image.Resampling.LANCZOS)
                        img.save(out_jpg, "JPEG", quality=93)
                        print(f"Generated AI image via {gem_img_model}.", flush=True)
                        return True
        except Exception as e:
            print(f"{gem_img_model} skipped: {e}", flush=True)

    return False


def animate_scene_to_moving_clip(bg_jpg_path, overlay_png_path, duration_sec, scene_idx, out_mp4):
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


def generate_ai_video_scenes(prompts, script_text, total_audio_duration):
    client = genai.Client(api_key=GEMINI_API_KEY)
    caption_chunks = split_into_short_captions(script_text)
    num_scenes = max(4, min(len(caption_chunks), 8))
    scene_duration = (total_audio_duration + 0.5) / num_scenes

    clip_files = []
    last_good_bg = None

    for i in range(num_scenes):
        bg_path = f"scene_bg_{i}.jpg"
        ov_path = f"scene_ov_{i}.png"
        mp4_path = f"scene_clip_{i}.mp4"

        prompt_text = prompts[i % len(prompts)]
        print(f"Creating AI image {i+1}/{num_scenes} from prompt...", flush=True)
        ok = generate_image_with_gemini_api(client, prompt_text, bg_path)

        if ok:
            last_good_bg = bg_path
            time.sleep(2.5)
        elif last_good_bg and os.path.exists(last_good_bg):
            # Reuse a previously generated genuine AI image with opposite zoom direction
            Image.open(last_good_bg).save(bg_path, "JPEG", quality=93)
        else:
            raise RuntimeError("Gemini Image API did not return an image—check GEMINI_API_KEY quota/billing.")

        scene_quote = caption_chunks[i] if i < len(caption_chunks) else caption_chunks[-1]
        create_caption_overlay_png(scene_quote, out_png=ov_path)

        animate_scene_to_moving_clip(bg_path, ov_path, scene_duration, i, mp4_path)
        print(f"Scene {i+1}/{num_scenes} rendered into moving HD video clip!", flush=True)
        clip_files.append(mp4_path)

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

    print("3. Prompt se AI devotional images aur moving video scenes ban rahe hain...", flush=True)
    scene_clips = generate_ai_video_scenes(
        data.get("image_prompts", FALLBACK_SCRIPTS[0]["image_prompts"]),
        data["script"],
        voice_duration,
    )

    print("4. Final moving video render ho rahi hai...", flush=True)
    video_file = build_final_video(scene_clips)

    # Testing mode: Facebook upload abhi band rakha gaya hai
    # print("5. Divya Bhakti Sansar par SEO post ke saath video upload ho raha hai...", flush=True)
    # post_to_facebook(
    #     video_file,
    #     data.get("title", "दिव्य भक्ति संदेश"),
    #     data["caption"],
    # )
    print("Done! Preview video ready in GitHub Artifacts.", flush=True)
