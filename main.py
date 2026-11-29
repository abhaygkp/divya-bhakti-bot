import os
import io
import re
import json
import time
import math
import asyncio
import random
import textwrap
import subprocess
import urllib.parse
from PIL import Image, ImageDraw, ImageFont, ImageFilter

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS

import requests
import numpy as np
from google import genai
import edge_tts
from moviepy.editor import (
    ImageClip,
    AudioFileClip,
    concatenate_videoclips,
)

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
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
            "Lord Krishna playing divine flute under glowing kadamba tree at golden sunrise, realistic Indian devotional painting",
            "Sacred Bhagavad Gita open with glowing golden divine light rays and lotus flowers, cinematic 8k",
            "Ancient Vrindavan temple on Yamuna river bank with glowing diyas at twilight, realistic photography",
            "Radiant Lord Krishna peacock feather and golden lotus in divine aura, ultra detailed",
            "Glowing golden brass oil lamps diyas arranged in Indian temple courtyard at dusk, realistic photo",
            "Divine golden sunbeams shining over sacred river Ganga at Varanasi ghats in morning, realistic"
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
            "Majestic Lord Shiva meditating in serene snow-capped Himalayas with crescent moon and Ganga, cinematic 8k",
            "Sacred ancient Kedarnath temple in Himalayas bathed in golden morning sunbeams, realistic photo",
            "Sacred Shivling adorned with bilva leaves, rudraksha and glowing brass diyas in temple, realistic",
            "Evening Ganga Aarti at Varanasi ghats with glowing fire lamps and spiritual atmosphere, realistic",
            "Snow covered Mount Kailash glowing in golden sunrise light, serene spiritual landscape, 8k",
            "Traditional Indian temple bells and glowing oil lamps in ancient stone mandir, warm light"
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
            "Divine Lord Hanuman in devotion with glowing golden aura and sacred gada at sunrise, realistic art",
            "Ancient Hindu temple illuminated with hundreds of glowing oil diyas at dusk, realistic photography",
            "Sacred saffron temple flag fluttering against golden sunrise clouds, cinematic 8k",
            "Glowing golden diya and marigold flowers on ancient temple steps, warm spiritual light",
            "Majestic sunrise over ancient Indian temple spire with golden rays, peaceful spiritual atmosphere",
            "Traditional brass diya flame glowing warmly in dark temple sanctum, hyper realistic"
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
            r = requests.get(url, headers=BROWSER_HEADERS, timeout=15)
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
    1. "title": High-CTR SEO Facebook Video Title (हिंदी + English keywords mix, 6-10 शब्द, जैसे 'भगवद गीता का दिव्य उपदेश 🙏 | Shri Krishna Suvichar')।
    2. "deity_keyword": "{deity_kw}"
    3. "script": शुद्ध देवनागरी हिंदी (Devanagari Hindi script) में 65-80 शब्दों का emotional और natural voiceover text। 5-6 छोटे, भावपूर्ण वाक्य लिखें और स्वाभाविक विराम के लिए अल्पविराम (,) और पूर्णविराम (।) लगाएं। अंत में बोलें: 'ऐसे ही दिव्य विचारों के लिए, हमारे भक्ति पेज को फॉलो करें।' (कोई English अक्षर, bracket या emoji न लिखें)।
    4. "description": 2-3 लाइनों का आकर्षक SEO-optimized हिंदी Facebook description जिसमें मुख्य keywords शामिल हों और दर्शकों से 'राधे राधे' या 'हर हर महादेव' कमेंट करने को कहा गया हो।
    5. "seo_tags": 8-10 high-search Facebook/YouTube bhakti keywords comma-separated string में।
    6. "hashtags": 10 high-reach trending bhakti hashtags space-separated string में।
    7. "image_prompts": 6 detailed English prompts (list of 6 strings) जो realistic Indian temple photography aur divine Hindu devotional painting (vertical 9:16, no text) दिखाएं।
    """

    for attempt in range(2):
        try:
            print(f"Generating SEO content with gemini-3.8-flash (attempt {attempt + 1})...", flush=True)
            response = client.models.generate_content(
                model="gemini-3.8-flash",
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
            print(f"Gemini skipped (attempt {attempt + 1}): {e}", flush=True)
            time.sleep(2)

    print("Using built-in SEO Hindi bhakti script...", flush=True)
    fallback = random.choice(FALLBACK_SCRIPTS).copy()
    fallback["caption"] = format_full_seo_caption(fallback)
    return fallback


def build_natural_hindi_text(text):
    # Clean punctuation without artificial dots so SwaraNeural speaks like a real human narrator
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


def split_text_chunks(text, max_len=170):
    sentences = re.split(r"(?<=[।.!?])\s+", text.strip())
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


def create_ambient_pad(duration_sec, output_file="ambient_bg.mp3"):
    # Ultra-soft warm tanpura-like low harmonic pad (no harsh high frequencies)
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
            print(f"Edge-TTS {voice} skipped/timed out: {e}", flush=True)

    if not voice_ready:
        print("Using fast Google Hindi TTS fallback...", flush=True)
        chunks = split_text_chunks(text, max_len=170)
        with open(raw_voice, "wb") as out_f:
            for chunk in chunks:
                q = urllib.parse.quote(chunk)
                tts_url = f"https://translate.google.com/translate_tts?ie=UTF-8&q={q}&tl=hi&client=tw-ob"
                r = requests.get(tts_url, headers=BROWSER_HEADERS, timeout=15)
                if r.status_code == 200 and len(r.content) > 500:
                    out_f.write(r.content)
                time.sleep(0.3)

    probe = AudioFileClip(raw_voice)
    dur = probe.duration
    probe.close()

    bg_pad = create_ambient_pad(dur)
    # Apply warm human chest resonance EQ + gentle de-essing so AI metallic edge disappears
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


def fit_to_vertical_9_16(img):
    target_w, target_h = 720, 1280
    img = img.convert("RGB")
    w, h = img.size

    # Crop bottom 6% to cleanly remove any AI corner watermark
    img = img.crop((0, 0, w, int(h * 0.94)))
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


def create_rich_temple_aura_art(scene_idx=0):
    # Rich multi-layered golden temple sunbeams + sacred lotus mandala + diya glow (never plain brown!)
    w, h = 720, 1280
    palettes = [
        ((135, 38, 12), (255, 175, 45)),   # Saffron sunrise
        ((72, 18, 82), (255, 190, 70)),    # Royal spiritual purple-gold
        ((120, 22, 22), (255, 185, 55)),   # Crimson sindoor gold
        ((24, 52, 84), (255, 205, 85)),    # Krishna midnight blue-gold
        ((110, 48, 10), (255, 210, 90)),   # Temple diya amber
        ((88, 28, 18), (255, 195, 75)),    # Sacred evening aarti
    ]
    c1, c2 = palettes[scene_idx % len(palettes)]

    y_grid, x_grid = np.ogrid[:h, :w]
    cx, cy = w / 2.0, h * 0.36
    dist = np.sqrt((x_grid - cx) ** 2 + (y_grid - cy) ** 2)
    max_dist = np.sqrt(cx ** 2 + (h - cy) ** 2)
    ratio = np.clip(1.0 - (dist / max_dist) ** 0.75, 0, 1)

    arr = np.zeros((h, w, 3), dtype=np.float32)
    for ch in range(3):
        arr[:, :, ch] = c1[ch] * (1 - ratio) + c2[ch] * ratio

    # Add divine sunbeams radiating from center
    angles = np.arctan2(y_grid - cy, x_grid - cx)
    rays = (np.sin(angles * 16 + scene_idx) * 0.5 + 0.5) * (ratio ** 1.5) * 38
    arr = np.clip(arr + rays[:, :, None], 0, 255).astype(np.uint8)

    img = Image.fromarray(arr).convert("RGBA")
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Draw sacred glowing lotus / mandala rings
    icx, icy = w // 2, int(h * 0.36)
    for r in [230, 185, 140, 95]:
        draw.ellipse(
            [(icx - r, icy - r), (icx + r, icy + r)],
            outline=(255, 235, 150, 145),
            width=3,
        )
    for k in range(24):
        ang = (2 * math.pi * k) / 24
        px = icx + int(185 * math.cos(ang))
        py = icy + int(185 * math.sin(ang))
        draw.ellipse([(px - 28, py - 28), (px + 28, py + 28)], outline=(255, 220, 120, 130), width=2)

    img = Image.alpha_composite(img, overlay).convert("RGB")
    return img


def fetch_wikimedia_devotional_images(deity_keyword, count=6):
    # Use Wikimedia Commons API with full browser headers
    search_queries = [
        f"{deity_keyword} Hindu",
        "Krishna Radha painting",
        "Shiva Hindu temple",
        "Hanuman Hindu art",
        "Ganga Aarti Varanasi",
        "Hindu temple lamp diya",
    ]
    urls = []
    for q in search_queries:
        if len(urls) >= count + 6:
            break
        try:
            r = requests.get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "format": "json",
                    "generator": "search",
                    "gsrsearch": f"filetype:bitmap {q}",
                    "gsrnamespace": 6,
                    "gsrlimit": 6,
                    "prop": "imageinfo",
                    "iiprop": "url",
                    "iiurlwidth": 720,
                },
                headers=BROWSER_HEADERS,
                timeout=12,
            ).json()
            for p in r.get("query", {}).get("pages", {}).values():
                info = p.get("imageinfo", [{}])[0]
                thumb = info.get("thumburl") or info.get("url", "")
                if thumb and thumb.lower().endswith((".jpg", ".jpeg", ".png")) and thumb not in urls:
                    urls.append(thumb)
        except Exception as e:
            print("Wikimedia API warning:", e, flush=True)

    print(f"Found {len(urls)} devotional gallery URLs.", flush=True)
    random.shuffle(urls)
    return urls


def add_hindi_overlay(img, sentence_text, page_title="दिव्य भक्ति संसार"):
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size

    top_font = get_hindi_font(28)
    draw.rounded_rectangle(
        [(w // 2 - 190, 55), (w // 2 + 190, 110)],
        radius=25,
        fill=(20, 12, 5, 190),
        outline=(255, 205, 85, 235),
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
        body_font = get_hindi_font(36)
        wrapped = textwrap.fill(sentence_text.strip(), width=26)
        lines = wrapped.split("\n")[:4]
        line_h = 50
        box_h = len(lines) * line_h + 50
        y_top = h - box_h - 140

        draw.rounded_rectangle(
            [(40, y_top), (w - 40, y_top + box_h)],
            radius=28,
            fill=(15, 10, 5, 200),
            outline=(255, 200, 80, 230),
            width=2,
        )

        curr_y = y_top + 25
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

    return img


def generate_images(prompts, script_text, deity_keyword="Krishna"):
    sentences = [s.strip() for s in re.split(r"(?<=[।.!?])\s+", script_text.strip()) if s.strip()]
    num_scenes = max(4, min(len(sentences), 7))
    wiki_urls = fetch_wikimedia_devotional_images(deity_keyword, count=num_scenes)
    image_files = []

    for i in range(num_scenes):
        filename = f"scene_{i}.jpg"
        prompt_text = prompts[i % len(prompts)]
        full_prompt = (
            f"{prompt_text}, vertical portrait 9:16, realistic divine Hindu devotional art, "
            "warm golden spiritual lighting, cinematic 8k, no text, no watermark"
        )
        base_img = None

        # 1. Try Pollinations AI (with 3.5s spacing so rate-limit doesn't block subsequent scenes)
        encoded_prompt = urllib.parse.quote(full_prompt)
        for model in ["flux", "turbo"]:
            try:
                seed = random.randint(1, 999999)
                url = (
                    f"https://image.pollinations.ai/prompt/{encoded_prompt}"
                    f"?width=720&height=1280&model={model}&seed={seed}&nologo=true"
                )
                r = requests.get(url, headers=BROWSER_HEADERS, timeout=22)
                if r.status_code == 200 and len(r.content) > 8000:
                    raw = Image.open(io.BytesIO(r.content))
                    base_img = fit_to_vertical_9_16(raw)
                    print(f"Scene {i+1}/{num_scenes} generated via Pollinations ({model}).", flush=True)
                    time.sleep(3.5)
                    break
            except Exception as e:
                print(f"Pollinations ({model}) skipped for Scene {i+1}: {e}", flush=True)

        # 2. Try Wikimedia Commons with proper Referer + Browser User-Agent
        if base_img is None and wiki_urls:
            dl_headers = BROWSER_HEADERS.copy()
            dl_headers["Referer"] = "https://commons.wikimedia.org/"
            while wiki_urls:
                w_url = wiki_urls.pop(0)
                try:
                    r = requests.get(w_url, headers=dl_headers, timeout=15)
                    if r.status_code == 200 and len(r.content) > 8000:
                        raw = Image.open(io.BytesIO(r.content))
                        base_img = fit_to_vertical_9_16(raw)
                        print(f"Scene {i+1}/{num_scenes} loaded from real devotional gallery.", flush=True)
                        break
                    else:
                        print(f"Gallery HTTP {r.status_code} for {w_url[:50]}", flush=True)
                except Exception as e:
                    print(f"Gallery download retry: {e}", flush=True)

        # 3. Rich multi-colored radiant temple sunbeams + mandala art (never plain brown!)
        if base_img is None:
            print(f"Rendering radiant temple aura art for Scene {i+1}.", flush=True)
            base_img = create_rich_temple_aura_art(i)

        scene_quote = sentences[i] if i < len(sentences) else sentences[-1]
        final_img = add_hindi_overlay(base_img, scene_quote)
        final_img.save(filename, "JPEG", quality=92)
        image_files.append(filename)

    return image_files


def build_video(image_files, audio_file="voice.mp3", output_video="final_bhakti_reel.mp4"):
    audio = AudioFileClip(audio_file)
    total_duration = audio.duration + 0.6
    clip_duration = total_duration / len(image_files)

    clips = []
    for idx, img_path in enumerate(image_files):
        img = Image.open(img_path).convert("RGB").resize((720, 1280))
        clip = ImageClip(np.array(img)).set_duration(clip_duration)
        if idx > 0:
            clip = clip.crossfadein(0.4)
        clips.append(clip)

    final_clip = concatenate_videoclips(clips, method="compose", padding=-0.4)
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
    final_clip.close()
    return output_video


def resolve_page_credentials():
    me_res = requests.get(
        "https://graph.facebook.com/v21.0/me",
        params={"access_token": FB_ACCESS_TOKEN, "fields": "id,name"},
        timeout=20,
    ).json()

    if me_res.get("id") == FB_PAGE_ID or "दिव्य भक्ति" in me_res.get("name", ""):
        print(f"Verified direct Page token for: {me_res.get('name')} ({me_res.get('id')})", flush=True)
        return me_res["id"], FB_ACCESS_TOKEN

    accounts_res = requests.get(
        "https://graph.facebook.com/v21.0/me/accounts",
        params={"access_token": FB_ACCESS_TOKEN, "limit": 100},
        timeout=20,
    ).json()

    pages = accounts_res.get("data", [])
    for page in pages:
        if page.get("id") == FB_PAGE_ID or "दिव्य भक्ति" in page.get("name", ""):
            print(f"Selected Page: {page.get('name')} ({page.get('id')})", flush=True)
            return page["id"], page["access_token"]

    raise RuntimeError(f"Could not verify Page {FB_PAGE_ID} from token: {me_res}")


def post_to_facebook(video_path, title, caption):
    target_page_id, page_token = resolve_page_credentials()
    print(f"Uploading video to Page ID: {target_page_id}", flush=True)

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

    print("3. Real HD devotional images + Hindi captions taiyar ho rahe hain...", flush=True)
    images = generate_images(
        data["image_prompts"],
        data["script"],
        data.get("deity_keyword", "Krishna"),
    )

    print("4. Final video render ho rahi hai...", flush=True)
    video_file = build_video(images)

    print("5. Divya Bhakti Sansar par SEO post ke saath video upload ho raha hai...", flush=True)
    post_to_facebook(
        video_file,
        data.get("title", "दिव्य भक्ति संदेश"),
        data["caption"],
    )
    print("Done! Video successfully posted with full SEO.", flush=True)
