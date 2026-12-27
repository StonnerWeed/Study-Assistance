import asyncio
from concurrent.futures import ThreadPoolExecutor
import base64
import difflib
import html
import io
import json
import random
import re
import textwrap
import urllib.parse
import urllib.request
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
try:
    from deep_translator import GoogleTranslator, MyMemoryTranslator

    HAS_DEEP_TRANSLATOR = True
except ImportError:
    HAS_DEEP_TRANSLATOR = False

try:
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    HAS_TRANSFORMERS = True
except ImportError:
    HAS_TRANSFORMERS = False

try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate

    HAS_INDIC = True
except ImportError:
    HAS_INDIC = False

try:
    from pypdf import PdfReader

    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

try:
    import docx

    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    from fpdf import FPDF

    HAS_FPDF = True
except ImportError:
    HAS_FPDF = False

try:
    from google import genai
    from google.genai import types

    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

try:
    import edge_tts

    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False

EDGE_VOICE_MAP = {
    "en": ("en-US-AvaMultilingualNeural", "en-US-AndrewMultilingualNeural"),
    "hi": ("hi-IN-SwaraNeural", "hi-IN-MadhurNeural"),
    "hinglish": ("hi-IN-SwaraNeural", "hi-IN-MadhurNeural"),
    "mr": ("mr-IN-AarohiNeural", "mr-IN-ManoharNeural"),
    "ta": ("ta-IN-PallaviNeural", "ta-IN-ValluvarNeural"),
    "te": ("te-IN-ShrutiNeural", "te-IN-MohanNeural"),
    "bn": ("bn-IN-TanishaaNeural", "bn-IN-BashkarNeural"),
    "gu": ("gu-IN-DhwaniNeural", "gu-IN-NiranjanNeural"),
    "kn": ("kn-IN-SapnaNeural", "kn-IN-GaganNeural"),
    "ml": ("ml-IN-SobhanaNeural", "ml-IN-MidhunNeural"),
    "ur": ("ur-PK-UzmaNeural", "ur-PK-AsadNeural"),
    "ne": ("ne-NP-HemkalaNeural", "ne-NP-SagarNeural"),
    "si": ("si-LK-ThiliniNeural", "si-LK-SameeraNeural"),
    "es": ("es-ES-ElviraNeural", "es-ES-AlvaroNeural"),
    "de": ("de-DE-KatjaNeural", "de-DE-ConradNeural"),
    "fr": ("fr-FR-DeniseNeural", "fr-FR-HenriNeural"),
    "it": ("it-IT-ElsaNeural", "it-IT-DiegoNeural"),
    "pt": ("pt-BR-FranciscaNeural", "pt-BR-AntonioNeural"),
    "ru": ("ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"),
    "ja": ("ja-JP-NanamiNeural", "ja-JP-KeitaNeural"),
    "ko": ("ko-KR-SunHiNeural", "ko-KR-InJoonNeural"),
    "zh-CN": ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural"),
    "zh-TW": ("zh-TW-HsiaoChenNeural", "zh-TW-YunJheNeural"),
    "ar": ("ar-SA-ZariyahNeural", "ar-SA-HamedNeural"),
    "nl": ("nl-NL-ColetteNeural", "nl-NL-MaartenNeural"),
    "tr": ("tr-TR-EmelNeural", "tr-TR-AhmetNeural"),
    "pl": ("pl-PL-ZofiaNeural", "pl-PL-MarekNeural"),
    "sv": ("sv-SE-SofieNeural", "sv-SE-MattiasNeural"),
    "no": ("nb-NO-PernilleNeural", "nb-NO-FinnNeural"),
    "da": ("da-DK-ChristelNeural", "da-DK-JeppeNeural"),
    "fi": ("fi-FI-NooraNeural", "fi-FI-HarriNeural"),
    "el": ("el-GR-AthinaNeural", "el-GR-NestorasNeural"),
    "cs": ("cs-CZ-VlastaNeural", "cs-CZ-AntoninNeural"),
    "hu": ("hu-HU-NoemiNeural", "hu-HU-TamasNeural"),
    "ro": ("ro-RO-AlinaNeural", "ro-RO-EmilNeural"),
    "uk": ("uk-UA-PolinaNeural", "uk-UA-OstapNeural"),
    "vi": ("vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"),
    "th": ("th-TH-PremwadeeNeural", "th-TH-NiwatNeural"),
    "id": ("id-ID-GadisNeural", "id-ID-ArdiNeural"),
    "ms": ("ms-MY-YasminNeural", "ms-MY-OsmanNeural"),
    "tl": ("fil-PH-BlessicaNeural", "fil-PH-AngeloNeural"),
    "sw": ("sw-KE-ZuriNeural", "sw-KE-RafikiNeural"),
    "iw": ("he-IL-HilaNeural", "he-IL-AvriNeural"),
    "fa": ("fa-IR-DilaraNeural", "fa-IR-FaridNeural"),
    "bg": ("bg-BG-KalinaNeural", "bg-BG-BorislavNeural"),
    "hr": ("hr-HR-GabrijelaNeural", "hr-HR-SreckoNeural"),
    "sk": ("sk-SK-ViktoriaNeural", "sk-SK-LukasNeural"),
    "sl": ("sl-SI-PetraNeural", "sl-SI-RokNeural"),
    "sr": ("sr-RS-SophieNeural", "sr-RS-NicholasNeural"),
    "et": ("et-EE-AnuNeural", "et-EE-KertNeural"),
    "lv": ("lv-LV-EveritaNeural", "lv-LV-NilsNeural"),
    "lt": ("lt-LT-OnaNeural", "lt-LT-LeonasNeural"),
    "is": ("is-IS-GudrunNeural", "is-IS-GunnarNeural"),
    "ca": ("ca-ES-JoanaNeural", "ca-ES-EnricNeural"),
    "gl": ("gl-ES-SabelaNeural", "gl-ES-RoiNeural"),
    "ga": ("ga-IE-OrlaNeural", "ga-IE-ColmNeural"),
    "cy": ("cy-GB-NiaNeural", "cy-GB-AledNeural"),
    "af": ("af-ZA-AdriNeural", "af-ZA-WillemNeural"),
    "sq": ("sq-AL-AnilaNeural", "sq-AL-IlirNeural"),
    "am": ("am-ET-MekdesNeural", "am-ET-AmehaNeural"),
    "az": ("az-AZ-BanuNeural", "az-AZ-BabekNeural"),
    "bs": ("bs-BA-VesnaNeural", "bs-BA-GoranNeural"),
    "ka": ("ka-GE-EkaNeural", "ka-GE-GiorgiNeural"),
    "kk": ("kk-KZ-AigulNeural", "kk-KZ-DauletNeural"),
    "km": ("km-KH-SreymomNeural", "km-KH-PisethNeural"),
    "lo": ("lo-LA-KeomanyNeural", "lo-LA-ChanthavongNeural"),
    "mk": ("mk-MK-MarijaNeural", "mk-MK-AleksandarNeural"),
    "mn": ("mn-MN-YesuiNeural", "mn-MN-BataaNeural"),
    "my": ("my-MM-NilarNeural", "my-MM-ThihaNeural"),
    "ps": ("ps-AF-LatifaNeural", "ps-AF-GulNawazNeural"),
    "so": ("so-SO-UbaxNeural", "so-SO-MuuseNeural"),
    "uz": ("uz-UZ-MadinaNeural", "uz-UZ-SardorNeural"),
    "zu": ("zu-ZA-ThandoNeural", "zu-ZA-ThembaNeural"),
}

CLIPCHAMP_ENGLISH_VOICES = {
    "Neerja (India — Expressive)": "en-IN-NeerjaExpressiveNeural",
    "Prabhat (India — Clear)": "en-IN-PrabhatNeural",
    "Ava (US — Warm & Expressive)": "en-US-AvaMultilingualNeural",
    "Andrew (US — Calm Studio)": "en-US-AndrewMultilingualNeural",
    "Emma (US — Friendly & Clear)": "en-US-EmmaMultilingualNeural",
    "Brian (US — Deep Narrator)": "en-US-BrianMultilingualNeural",
    "Sonia (UK — British Natural)": "en-GB-SoniaNeural",
    "Ryan (UK — British Warm)": "en-GB-RyanNeural",
}

LANGUAGES = [
    ("Simplified English", "en", "en", "en-GB"),
    ("Spanish (Español)", "es", "es", "es-ES"),
    ("German (Deutsch)", "de", "de", "de-DE"),
    ("French (Français)", "fr", "fr", "fr-FR"),
    ("Italian (Italiano)", "it", "it", "it-IT"),
    ("Portuguese (Português)", "pt", "pt", "pt-PT"),
    ("Russian (Русский)", "ru", "ru", "ru-RU"),
    ("Japanese (日本語)", "ja", "ja", "ja-JP"),
    ("Korean (한국어)", "ko", "ko", "ko-KR"),
    ("Chinese Simplified (简体中文)", "zh-CN", "zh-CN", "zh-CN"),
    ("Chinese Traditional (繁體中文)", "zh-TW", "zh-TW", "zh-TW"),
    ("Arabic (العربية)", "ar", "ar", "ar-SA"),
    ("Hindi (हिंदी)", "hi", "hi", "hi-IN"),
    ("Hinglish (Chat Style)", "hinglish", "hi", "hi-IN"),
    ("Dutch (Nederlands)", "nl", "nl", "nl-NL"),
    ("Turkish (Türkçe)", "tr", "tr", "tr-TR"),
    ("Polish (Polski)", "pl", "pl", "pl-PL"),
    ("Swedish (Svenska)", "sv", "sv", "sv-SE"),
    ("Norwegian (Norsk)", "no", "no", "nb-NO"),
    ("Danish (Dansk)", "da", "da", "da-DK"),
    ("Finnish (Suomi)", "fi", "fi", "fi-FI"),
    ("Greek (Ελληνικά)", "el", "el", "el-GR"),
    ("Czech (Čeština)", "cs", "cs", "cs-CZ"),
    ("Hungarian (Magyar)", "hu", "hu", "hu-HU"),
    ("Romanian (Română)", "ro", "ro", "ro-RO"),
    ("Ukrainian (Українська)", "uk", "uk", "uk-UA"),
    ("Vietnamese (Tiếng Việt)", "vi", "vi", "vi-VN"),
    ("Thai (ไทย)", "th", "th", "th-TH"),
    ("Indonesian (Bahasa Indonesia)", "id", "id", "id-ID"),
    ("Malay (Bahasa Melayu)", "ms", "ms", "ms-MY"),
    ("Filipino / Tagalog", "tl", "tl", "tl-PH"),
    ("Swahili (Kiswahili)", "sw", "sw", "sw-KE"),
    ("Hebrew (עברית)", "iw", "iw", "he-IL"),
    ("Persian / Farsi (فارسی)", "fa", None, "fa-IR"),
    ("Urdu (اردو)", "ur", "ur", "ur-PK"),
    ("Bengali (বাংলা)", "bn", "bn", "bn-IN"),
    ("Marathi (मराठी)", "mr", "mr", "mr-IN"),
    ("Tamil (தமிழ்)", "ta", "ta", "ta-IN"),
    ("Telugu (తెలుగు)", "te", "te", "te-IN"),
    ("Gujarati (ગુજરાતી)", "gu", "gu", "gu-IN"),
    ("Kannada (ಕನ್ನಡ)", "kn", "kn", "kn-IN"),
    ("Malayalam (മലയാളം)", "ml", "ml", "ml-IN"),
    ("Punjabi (ਪੰਜਾਬੀ)", "pa", "pa", "pa-IN"),
    ("Nepali (नेपाली)", "ne", "ne", "ne-NP"),
    ("Sinhala (සිංහල)", "si", "si", "si-LK"),
    ("Odia (ଓଡ଼ିଆ)", "or", None, "or-IN"),
    ("Assamese (অসমীয়া)", "as", None, "as-IN"),
    ("Bulgarian (Български)", "bg", "bg", "bg-BG"),
    ("Croatian (Hrvatski)", "hr", "hr", "hr-HR"),
    ("Slovak (Slovenčina)", "sk", "sk", "sk-SK"),
    ("Slovenian (Slovenščina)", "sl", None, "sl-SI"),
    ("Serbian (Српски)", "sr", "sr", "sr-RS"),
    ("Estonian (Eesti)", "et", "et", "et-EE"),
    ("Latvian (Latviešu)", "lv", "lv", "lv-LV"),
    ("Lithuanian (Lietuvių)", "lt", None, "lt-LT"),
    ("Icelandic (Íslenska)", "is", "is", "is-IS"),
    ("Catalan (Català)", "ca", "ca", "ca-ES"),
    ("Basque (Euskara)", "eu", "eu", "eu-ES"),
    ("Galician (Galego)", "gl", "gl", "gl-ES"),
    ("Irish (Gaeilge)", "ga", None, "ga-IE"),
    ("Welsh (Cymraeg)", "cy", "cy", "cy-GB"),
    ("Afrikaans", "af", "af", "af-ZA"),
    ("Albanian (Shqip)", "sq", "sq", "sq-AL"),
    ("Amharic (አማርኛ)", "am", "am", "am-ET"),
    ("Armenian (Հայերեն)", "hy", None, "hy-AM"),
    ("Azerbaijani (Azərbaycan)", "az", None, "az-AZ"),
    ("Belarusian (Беларуская)", "be", None, "be-BY"),
    ("Bosnian (Bosanski)", "bs", "bs", "bs-BA"),
    ("Georgian (ქართული)", "ka", None, "ka-GE"),
    ("Hausa", "ha", "ha", "ha-NE"),
    ("Kazakh (Қазақ)", "kk", None, "kk-KZ"),
    ("Khmer (ខ្មែរ)", "km", "km", "km-KH"),
    ("Lao (ລາວ)", "lo", None, "lo-LA"),
    ("Latin (Latina)", "la", "la", "la-VA"),
    ("Macedonian (Македонски)", "mk", None, "mk-MK"),
    ("Mongolian (Монгол)", "mn", None, "mn-MN"),
    ("Myanmar / Burmese (မြန်မာ)", "my", "my", "my-MM"),
    ("Pashto (پښتو)", "ps", None, "ps-PK"),
    ("Somali (Soomaali)", "so", None, "so-SO"),
    ("Uzbek (Oʻzbek)", "uz", None, "uz-UZ"),
    ("Yoruba (Yorùbá)", "yo", None, "yo-NG"),
    ("Zulu (isiZulu)", "zu", None, "zu-ZA"),
]

MYMEMORY_MAP = {code: mm_code for _, code, _, mm_code in LANGUAGES}

MODEL_OPTIONS = {
    "✨ Gemini 3.5 Flash-Lite (Google — Fast & Free Tier)": ("google", "gemini-3.5-flash-lite"),
    "✨ Gemini 3.8 Flash (Google — Free Tier)": ("google", "gemini-3.8-flash"),
    "✨ Gemini 3.6 Flash (Google — Free Tier)": ("google", "gemini-3.6-flash"),
    "✨ Gemini 3.1 Flash-Lite (Google — Free Tier)": ("google", "gemini-3.1-flash-lite"),
    "✨ Gemini Helium (Google — General Purpose)": ("google", "gemini-helium"),
    "✨ Gemini 4 Hydrogen (Google — Fast & Smart)": ("google", "gemini-4-hydrogen"),
    "💎 Gemini 4 Neon (Google — Pro / Credits)": ("google", "gemini-4-neon"),
    "💎 Gemini 4 Carbon (Google — Flagship / Credits)": ("google", "gemini-4-carbon"),
    "💎 Gemini 3.1 Pro Preview (Google — Credits)": ("google", "gemini-3.1-pro-preview"),
    "☁️ Cloudflare — Gemma 4 26B (Free Neurons)": ("cloudflare", "@cf/google/gemma-4-26b-a4b-it"),
    "☁️ Cloudflare — GPT-OSS 120B (Free Neurons)": ("cloudflare", "@cf/openai/gpt-oss-120b"),
    "☁️ Cloudflare — GPT-OSS 20B (Free Neurons)": ("cloudflare", "@cf/openai/gpt-oss-20b"),
    "☁️ Cloudflare — Qwen 3.8 27B (Free Neurons)": ("cloudflare", "@cf/qwen/qwen3.8-27b"),
    "☁️ Cloudflare — DeepSeek V4.1 Flash (Free Neurons)": ("cloudflare", "@cf/deepseek-ai/deepseek-v4.1-flash-1214"),
    "☁️ Cloudflare — Llama 4 Scout 17B (Free Neurons)": ("cloudflare", "@cf/meta/llama-4-scout-17b-16e-instruct"),
    "☁️ Cloudflare — GLM 4.7 Flash (Free Neurons)": ("cloudflare", "@cf/zai-org/glm-4.7-flash"),
    "⚡ Local Fast & Lightweight (t5-small)": ("local", "t5-small"),
    "🧠 Local Higher Quality (distilbart-cnn-12-6)": ("local", "sshleifer/distilbart-cnn-12-6"),
}

st.set_page_config(
    page_title="Native Study Assistant",
    page_icon="🎓",
    layout="wide",
)

defaults = {
    "input_text": "",
    "results": None,
    "last_uploaded_file": None,
    "flashcard_idx": 0,
    "flashcard_flipped": False,
    "uploaded_pdf_bytes": None,
    "quiz_celebrated": False,
    "quiz_answers": {},
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

def inject_theme(theme_name: str, enable_animations: bool = True):
    snowflakes_html = ""
    if theme_name == "🎄 Christmas" and enable_animations:
        flakes = [
            ("❄️", 4, 11, 0, 1.3),
            ("❅", 11, 14, 2, 1.1),
            ("🌺", 17, 17, 4, 1.2),
            ("❆", 24, 10, 1, 1.4),
            ("❄️", 31, 13, 3, 1.0),
            ("🌸", 38, 18, 5, 1.1),
            ("❅", 45, 12, 0.5, 1.3),
            ("❄️", 52, 15, 2.5, 1.2),
            ("✨", 59, 11, 1.5, 1.0),
            ("❆", 66, 14, 4.5, 1.4),
            ("🌺", 73, 19, 3.2, 1.2),
            ("❄️", 80, 10.5, 0.8, 1.3),
            ("❅", 87, 13.5, 2.2, 1.1),
            ("❆", 93, 16, 4.0, 1.2),
        ]
        flake_divs = "".join(
            f'<div class="xmas-flake" style="left:{left}%; animation-duration:{dur}s; '
            f'animation-delay:{delay}s; font-size:{size}rem;">{symbol}</div>'
            for symbol, left, dur, delay, size in flakes
        )
        santa_html = (
            '<div class="santa-sleigh" aria-hidden="true">'
            '<span class="santa-bubble">Ho Ho Ho! 🎄</span>'
            '<span class="santa-crew">🦌🦌🦌 🛷🎅 🎁✨🎁</span>'
            '</div>'
        )
        snowflakes_html = (
            f'<div class="xmas-snow-layer" aria-hidden="true">{flake_divs}</div>'
            f'{santa_html}'
        )

    if theme_name == "🎄 Christmas":
        css = """
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        .stApp {
            background: linear-gradient(160deg, #f0fdf4 0%, #fef2f2 48%, #fffbeb 100%) !important;
            background-attachment: fixed;
            color: #1e293b !important;
        }
        .stApp [data-testid="stMain"] h1,
        .stApp [data-testid="stMain"] h2,
        .stApp [data-testid="stMain"] h3,
        .stApp [data-testid="stMain"] p,
        .stApp [data-testid="stMain"] label,
        .stApp [data-testid="stMain"] li,
        .stApp [data-testid="stMain"] small,
        .stApp [data-testid="stMain"] [data-testid="stCaptionContainer"],
        .stApp [data-testid="stMain"] button[data-baseweb="tab"] {
            color: #1e293b !important;
        }
        .stApp textarea,
        .stApp input[type="text"],
        .stApp div[data-baseweb="select"] > div {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border: 1px solid #cbd5e1 !important;
        }
        .stApp div[data-baseweb="select"] span,
        .stApp div[data-baseweb="select"] input,
        .stApp div[data-baseweb="select"] svg {
            color: #1e293b !important;
            fill: #1e293b !important;
        }
        .stApp textarea::placeholder,
        .stApp input::placeholder {
            color: #64748b !important;
            opacity: 1 !important;
        }
        section[data-testid="stFileUploaderDropzone"] {
            background-color: #ffffff !important;
            border: 1px dashed #15803d !important;
            color: #1e293b !important;
        }
        section[data-testid="stFileUploaderDropzone"] * {
            color: #1e293b !important;
        }
        div[data-testid="stAlert"] {
            background-color: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            color: #1e293b !important;
        }
        div[data-testid="stAlert"] * {
            color: #1e293b !important;
        }
        div.stButton > button:not([kind="primary"]),
        div.stDownloadButton > button {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border: 1px solid #cbd5e1 !important;
        }
        div.stButton > button:not([kind="primary"]) *,
        div.stDownloadButton > button * {
            color: #1e293b !important;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #14532d 0%, #166534 55%, #1e3a2f 100%) !important;
            border-right: 3px solid #d97706;
        }
        .stApp section[data-testid="stSidebar"] h1,
        .stApp section[data-testid="stSidebar"] h2,
        .stApp section[data-testid="stSidebar"] h3,
        .stApp section[data-testid="stSidebar"] p,
        .stApp section[data-testid="stSidebar"] label,
        .stApp section[data-testid="stSidebar"] label *,
        .stApp section[data-testid="stSidebar"] small,
        .stApp section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
        .stApp section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
        .stApp section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
            color: #f8fafc !important;
        }
        section[data-testid="stSidebar"] input,
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border-radius: 8px !important;
            border: 1px solid #fbbf24 !important;
        }
        section[data-testid="stSidebar"] div[data-baseweb="select"] span,
        section[data-testid="stSidebar"] div[data-baseweb="select"] input,
        section[data-testid="stSidebar"] div[data-baseweb="select"] svg {
            color: #1e293b !important;
            fill: #1e293b !important;
        }
        .hero-banner {
            background: linear-gradient(120deg, #991b1b 0%, #b91c1c 45%, #166534 100%) !important;
            color: #ffffff !important;
            border: 2px solid #f59e0b;
            box-shadow: 0 8px 24px rgba(153, 27, 27, 0.18);
        }
        .hero-banner h1 { color: #ffffff !important; }
        .hero-banner p, .hero-banner b { color: #fef3c7 !important; }
        .summary-box {
            background-color: rgba(255, 255, 255, 0.97) !important;
            border-left: 5px solid #b91c1c;
            border-top: 1px solid #fde68a;
            border-right: 1px solid #e2e8f0;
            border-bottom: 1px solid #e2e8f0;
            color: #1e293b !important;
        }
        .quiz-card, .flashcard-box {
            background-color: rgba(255, 255, 255, 0.96) !important;
            border: 1px solid #bbf7d0;
            border-left: 5px solid #15803d;
            color: #1e293b !important;
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #b91c1c 0%, #dc2626 50%, #15803d 100%) !important;
            color: #ffffff !important;
            border: 1px solid #fbbf24 !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }
        div.stButton > button[kind="primary"] * { color: #ffffff !important; }
        """
    elif theme_name == "🌙 Midnight Dark":
        css = """
        header[data-testid="stHeader"] {
            background: #0f172a !important;
        }
        .stApp {
            background: linear-gradient(160deg, #0f172a 0%, #111827 55%, #1e1b4b 100%) !important;
            color: #f1f5f9 !important;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
        .stApp li, .stApp small, .stApp [data-testid="stCaptionContainer"],
        .stApp button[data-baseweb="tab"] {
            color: #f1f5f9 !important;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #020617 0%, #0f172a 100%) !important;
            border-right: 1px solid #334155;
        }
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] small,
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #f1f5f9 !important;
        }
        .stApp textarea,
        .stApp input,
        .stApp div[data-baseweb="select"] > div {
            background-color: #1e293b !important;
            color: #f8fafc !important;
            border: 1px solid #475569 !important;
            border-radius: 8px !important;
        }
        .stApp div[data-baseweb="select"] span,
        .stApp div[data-baseweb="select"] input,
        .stApp div[data-baseweb="select"] svg {
            color: #f8fafc !important;
            fill: #f8fafc !important;
        }
        .stApp textarea::placeholder,
        .stApp input::placeholder {
            color: #94a3b8 !important;
            opacity: 1 !important;
        }
        section[data-testid="stFileUploaderDropzone"] {
            background-color: #1e293b !important;
            border: 1px dashed #64748b !important;
            color: #f1f5f9 !important;
        }
        section[data-testid="stFileUploaderDropzone"] * {
            color: #f1f5f9 !important;
        }
        section[data-testid="stFileUploaderDropzone"] button {
            background-color: #334155 !important;
            color: #f8fafc !important;
            border: 1px solid #64748b !important;
        }
        div[data-testid="stAlert"] {
            background-color: #1e293b !important;
            border: 1px solid #475569 !important;
            color: #f1f5f9 !important;
        }
        div[data-testid="stAlert"] * {
            color: #f1f5f9 !important;
        }
        div.stButton > button:not([kind="primary"]),
        div.stDownloadButton > button {
            background-color: #1e293b !important;
            color: #f8fafc !important;
            border: 1px solid #475569 !important;
        }
        div.stButton > button:not([kind="primary"]) *,
        div.stDownloadButton > button * {
            color: #f8fafc !important;
        }
        div.stButton > button:not([kind="primary"]):hover,
        div.stDownloadButton > button:hover {
            background-color: #334155 !important;
            border-color: #818cf8 !important;
        }
        .hero-banner {
            background: linear-gradient(120deg, #1e1b4b 0%, #312e81 55%, #0f766e 100%) !important;
            color: #ffffff !important;
            border: 1px solid #6366f1;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
        }
        .hero-banner h1 { color: #ffffff !important; }
        .hero-banner p, .hero-banner b { color: #e2e8f0 !important; }
        .summary-box {
            background-color: #1e293b !important;
            border-left: 5px solid #818cf8;
            border-top: 1px solid #334155;
            border-right: 1px solid #334155;
            border-bottom: 1px solid #334155;
            color: #f1f5f9 !important;
        }
        .quiz-card, .flashcard-box {
            background-color: #1e293b !important;
            border: 1px solid #334155;
            border-left: 5px solid #2dd4bf;
            color: #f1f5f9 !important;
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #4f46e5 0%, #0ea5e9 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }
        div.stButton > button[kind="primary"] * { color: #ffffff !important; }
        """
    else:
        css = """
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        .stApp {
            background: linear-gradient(160deg, #f8fafc 0%, #eef2ff 100%) !important;
            color: #1e293b !important;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
        .stApp li, .stApp small, .stApp [data-testid="stCaptionContainer"],
        .stApp button[data-baseweb="tab"] {
            color: #1e293b !important;
        }
        section[data-testid="stSidebar"] {
            background: #f1f5f9 !important;
            border-right: 1px solid #cbd5e1;
        }
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] small,
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #1e293b !important;
        }
        .stApp textarea,
        .stApp input,
        .stApp div[data-baseweb="select"] > div {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 8px !important;
        }
        .stApp div[data-baseweb="select"] span,
        .stApp div[data-baseweb="select"] input,
        .stApp div[data-baseweb="select"] svg {
            color: #1e293b !important;
            fill: #1e293b !important;
        }
        .stApp textarea::placeholder,
        .stApp input::placeholder {
            color: #64748b !important;
            opacity: 1 !important;
        }
        section[data-testid="stFileUploaderDropzone"] {
            background-color: #ffffff !important;
            border: 1px dashed #6366f1 !important;
            color: #1e293b !important;
        }
        section[data-testid="stFileUploaderDropzone"] * {
            color: #1e293b !important;
        }
        div[data-testid="stAlert"] {
            background-color: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            color: #1e293b !important;
        }
        div[data-testid="stAlert"] * {
            color: #1e293b !important;
        }
        div.stButton > button:not([kind="primary"]),
        div.stDownloadButton > button {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border: 1px solid #cbd5e1 !important;
        }
        div.stButton > button:not([kind="primary"]) *,
        div.stDownloadButton > button * {
            color: #1e293b !important;
        }
        .hero-banner {
            background: linear-gradient(120deg, #312e81 0%, #4f46e5 60%, #2563eb 100%) !important;
            color: #ffffff !important;
            border: 1px solid #818cf8;
            box-shadow: 0 8px 24px rgba(79, 70, 229, 0.16);
        }
        .hero-banner h1 { color: #ffffff !important; }
        .hero-banner p, .hero-banner b { color: #e0e7ff !important; }
        .summary-box {
            background-color: #ffffff !important;
            border-left: 5px solid #4f46e5;
            border-top: 1px solid #e2e8f0;
            border-right: 1px solid #e2e8f0;
            border-bottom: 1px solid #e2e8f0;
            color: #1e293b !important;
        }
        .quiz-card, .flashcard-box {
            background-color: #ffffff !important;
            border: 1px solid #cbd5e1;
            border-left: 5px solid #4f46e5;
            color: #1e293b !important;
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #4f46e5 0%, #2563eb 100%) !important;
            color: #ffffff !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }
        div.stButton > button[kind="primary"] * { color: #ffffff !important; }
        """

    shared_css = """
        .hero-banner {
            padding: 20px 26px;
            border-radius: 16px;
            margin-bottom: 18px;
            position: relative;
            overflow: hidden;
        }
        .hero-banner h1 {
            margin: 0 0 6px 0;
            font-size: 2rem;
            letter-spacing: 0.3px;
        }
        .hero-banner p { margin: 0; font-size: 1.02rem; }
        .xmas-garland {
            font-size: 1.25rem;
            letter-spacing: 6px;
            margin-bottom: 8px;
            opacity: 0.95;
        }
        .summary-box {
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
            margin-bottom: 14px;
            line-height: 1.65;
        }
        .quiz-card {
            padding: 15px 18px;
            border-radius: 10px;
            margin-bottom: 10px;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
        }
        .flashcard-box {
            padding: 28px 24px;
            border-radius: 14px;
            min-height: 170px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            text-align: center;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.08);
            margin: 10px 0 16px 0;
        }
        .flashcard-badge {
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 1px;
            opacity: 0.72;
            margin-bottom: 10px;
        }
        .flashcard-text {
            font-size: 1.15rem;
            line-height: 1.6;
        }
        .xmas-snow-layer {
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            pointer-events: none;
            z-index: 9999;
            overflow: hidden;
        }
        .xmas-flake {
            position: fixed;
            top: -10%;
            user-select: none;
            opacity: 0.85;
            animation-name: xmas-fall, xmas-sway;
            animation-timing-function: linear, ease-in-out;
            animation-iteration-count: infinite, infinite;
            text-shadow: 0 0 6px rgba(255, 255, 255, 0.9);
        }
        @keyframes xmas-fall {
            0% { top: -10%; opacity: 0.9; }
            85% { opacity: 0.85; }
            100% { top: 105%; opacity: 0.15; }
        }
        @keyframes xmas-sway {
            0%, 100% { transform: translateX(0px) rotate(0deg); }
            50% { transform: translateX(26px) rotate(18deg); }
        }
        .santa-sleigh {
            position: fixed;
            top: 13vh;
            left: 0;
            z-index: 10000;
            pointer-events: none;
            user-select: none;
            display: flex;
            flex-direction: column;
            align-items: center;
            white-space: nowrap;
            transform: translateX(115vw);
            opacity: 0;
            animation: santa-flyby 240s linear 3s infinite;
            filter: drop-shadow(0 6px 12px rgba(153, 27, 27, 0.35));
        }
        .santa-bubble {
            background: rgba(153, 27, 27, 0.92);
            color: #fef3c7;
            border: 1px solid #fbbf24;
            border-radius: 999px;
            padding: 3px 12px;
            font-size: 0.85rem;
            font-weight: 700;
            margin-bottom: 4px;
            box-shadow: 0 3px 10px rgba(0, 0, 0, 0.2);
        }
        .santa-crew {
            font-size: 2.3rem;
            letter-spacing: 3px;
        }
        @keyframes santa-flyby {
            0% { transform: translate(115vw, 0px); opacity: 0; }
            0.3% { transform: translate(108vw, -6px); opacity: 1; }
            2.5% { transform: translate(40vw, -26px); opacity: 1; }
            5.0% { transform: translate(-45vw, 10px); opacity: 1; }
            5.5% { transform: translate(-55vw, 14px); opacity: 0; }
            100% { transform: translate(-55vw, 14px); opacity: 0; }
        }
    """

    st.markdown(f"<style>{shared_css}\n{css}</style>{snowflakes_html}", unsafe_allow_html=True)

@st.cache_resource(show_spinner="Loading AI summarization model...")
def load_model(model_name: str):
    if not HAS_TRANSFORMERS:
        return None, None
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    return tokenizer, model

def clean_extracted_text(text):
    cleaned_lines = []
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue
        if re.fullmatch(r"\d{1,4}", line):
            continue
        if re.search(r"\.indd\s+\d+", line, re.IGNORECASE):
            continue
        if re.match(r"^Reprint\s+\d{4}", line, re.IGNORECASE):
            continue
        if re.fullmatch(r"[\d\s\-–—/|]+", line):
            continue
        cleaned_lines.append(line)
    joined = " ".join(cleaned_lines)
    joined = re.sub(r"(\w+)-\s+(\w+)", r"\1\2", joined)
    return re.sub(r"\s+", " ", joined).strip()


def deduplicate_sentences(text):
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    kept = []
    norm_kept = []
    for sent in raw_sentences:
        norm = re.sub(r"[^a-z0-9\s]", "", sent.lower()).strip()
        if len(norm) < 8:
            continue
        is_dup = False
        for prev in norm_kept:
            if norm in prev or prev in norm:
                is_dup = True
                break
            if difflib.SequenceMatcher(None, norm, prev).ratio() >= 0.78:
                is_dup = True
                break
        if not is_dup:
            kept.append(sent)
            norm_kept.append(norm)
    return " ".join(kept) if kept else text.strip()


def extract_text_from_upload(uploaded_file):
    filename = uploaded_file.name.lower()
    raw_bytes = uploaded_file.getvalue()
    if filename.endswith(".txt"):
        return clean_extracted_text(raw_bytes.decode("utf-8", errors="ignore")), None, None
    if filename.endswith(".pdf"):
        if not HAS_PYPDF:
            return None, None, "Please add `pypdf` to your requirements.txt to read PDF files."
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return clean_extracted_text("\n".join(pages)), raw_bytes, None
    if filename.endswith(".docx"):
        if not HAS_DOCX:
            return None, None, "Please add `python-docx` to your requirements.txt to read Word files."
        document = docx.Document(io.BytesIO(raw_bytes))
        text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
        return clean_extracted_text(text), None, None
    return None, None, "Unsupported file format. Please upload a PDF, DOCX, or TXT file."

@st.cache_data(show_spinner=False)
def robust_translate(text, target_lang):
    if target_lang == "en" or not text.strip():
        return text

    try:
        encoded = urllib.parse.quote(text)
        url = (
            f"https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=en&tl={target_lang}&dt=t&q={encoded}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            translated = "".join([s[0] for s in data[0] if s[0]])
            if translated:
                return translated
    except Exception:
        pass

    if HAS_DEEP_TRANSLATOR:
        try:
            return GoogleTranslator(source="auto", target=target_lang).translate(text)
        except Exception:
            pass

        try:
            mm_target = MYMEMORY_MAP.get(target_lang, target_lang)
            return MyMemoryTranslator(source="en-GB", target=mm_target).translate(text)
        except Exception:
            pass

    return text

def get_secret_value(key_name):
    try:
        return str(st.secrets.get(key_name, "")).strip()
    except Exception:
        return ""


def get_gemini_api_key():
    return get_secret_value("GEMINI_API_KEY")


def get_cloudflare_credentials():
    return get_secret_value("CLOUDFLARE_ACCOUNT_ID"), get_secret_value("CLOUDFLARE_API_KEY")

def split_clean_sentences(text):
    if not text or not text.strip():
        return []
    sentences = []
    buf = []
    in_double = False
    in_curly = False
    chars = text.strip()
    n = len(chars)
    for i, ch in enumerate(chars):
        buf.append(ch)
        if ch == '"':
            in_double = not in_double
        elif ch == "“":
            in_curly = True
        elif ch == "”":
            in_curly = False
        if not in_double and not in_curly and ch in ".!?।。۔":
            next_ch = chars[i + 1] if i + 1 < n else ""
            if not next_ch or next_ch.isspace():
                cand = "".join(buf).strip()
                if len(cand) >= 12:
                    sentences.append(cand)
                buf = []
    rem = "".join(buf).strip()
    if len(rem) >= 12:
        sentences.append(rem)
    return sentences


def build_study_kit_prompt(summary_length="Medium"):
    length_guide = {
        "Short": "3 to 4 concise sentences",
        "Medium": "5 to 8 clear sentences",
        "Detailed": "9 to 12 thorough sentences",
    }
    target_len = length_guide.get(summary_length, "5 to 8 clear sentences")
    return (
        "You are an expert science and study tutor. Analyze this study material (including all diagrams, "
        "experiments, and callout boxes if a PDF is attached) and return ONLY valid JSON with these exact keys:\n"
        f"1. 'summary': clear, simple English summary in {target_len} as plain sentences with no bullet points, "
        "no markdown symbols, and no repeated sentences.\n"
        "2. 'key_takeaways': list of 4 to 5 complete, concise takeaway sentences.\n"
        "3. 'diagram_title': short descriptive title for a visual process/concept diagram.\n"
        "4. 'diagram_steps': list of 4 to 6 ordered visual diagram nodes, each an object with "
        "'icon' (single emoji), 'label' (2 to 5 word heading), and 'detail' (short 6 to 14 word visual explanation).\n"
        "5. 'visual_cards': list of 4 concept cards, each with 'icon' (single emoji), 'title' (2 to 5 words), "
        "'explanation' (1 to 2 clear sentences explaining how it works), and 'example' (concrete real-life example or experiment variable).\n"
        "6. 'flashcards': list of 4 conceptual study flashcards, each with 'front' (clear question) and 'back' (concise answer).\n"
        "7. 'mcqs': list of 4 real conceptual exam multiple-choice questions (NOT fill-in-the-blank). "
        "Each MCQ object MUST have: 'question' (full conceptual question), 'options' (list of exactly 4 distinct answer strings), "
        "'answer' (exact string matching one of the 4 options), 'explanation' (1 concise sentence explaining why the right answer is correct), "
        "and 'wrong_reasons' (object mapping EACH of the 3 wrong option strings verbatim to a 1-sentence explanation of why that specific option is wrong)."
    )


def parse_study_kit_json(raw):
    cleaned = (raw or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
    if not cleaned.startswith("{"):
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            cleaned = cleaned[first_brace : last_brace + 1]
    data = json.loads(cleaned)

    summary = deduplicate_sentences(str(data.get("summary", "")).strip())
    takeaways = [str(t).strip() for t in data.get("key_takeaways", []) if str(t).strip()]

    diagram_steps = []
    for stp in data.get("diagram_steps", []):
        if isinstance(stp, dict) and stp.get("label"):
            diagram_steps.append(
                {
                    "icon": str(stp.get("icon", "🔹")).strip() or "🔹",
                    "label": str(stp["label"]).strip(),
                    "detail": str(stp.get("detail", "")).strip(),
                }
            )

    visual_cards = []
    for item in data.get("visual_cards", []):
        if isinstance(item, dict) and item.get("title") and item.get("explanation"):
            visual_cards.append(
                {
                    "icon": str(item.get("icon", "💡")).strip() or "💡",
                    "title": str(item["title"]).strip(),
                    "explanation": str(item["explanation"]).strip(),
                    "example": str(item.get("example", "")).strip(),
                }
            )

    clean_cards = []
    for c in data.get("flashcards", []):
        if isinstance(c, dict) and c.get("front") and c.get("back"):
            clean_cards.append({"front": str(c["front"]).strip(), "back": str(c["back"]).strip()})

    clean_mcqs = []
    for q in data.get("mcqs", []):
        if not isinstance(q, dict):
            continue
        opts = [str(o).strip() for o in q.get("options", []) if str(o).strip()]
        ans = str(q.get("answer", "")).strip()
        if len(opts) == 4 and ans in opts and q.get("question"):
            wrong_map = q.get("wrong_reasons") if isinstance(q.get("wrong_reasons"), dict) else {}
            clean_wrong = {str(k).strip(): str(v).strip() for k, v in wrong_map.items()}
            random.shuffle(opts)
            clean_mcqs.append(
                {
                    "question": str(q["question"]).strip(),
                    "options": opts,
                    "answer": ans,
                    "explanation": str(q.get("explanation", "")).strip() or f"{ans} is the correct answer.",
                    "wrong_reasons": clean_wrong,
                }
            )

    return {
        "summary": summary,
        "takeaways": takeaways,
        "visual_guide": {
            "diagram_title": str(data.get("diagram_title", "Visual Concept Flow")).strip(),
            "diagram_steps": diagram_steps,
            "visual_cards": visual_cards,
        },
        "flashcards": clean_cards,
        "mcqs": clean_mcqs,
    }


def generate_full_study_kit_with_gemini(text, api_key, model_id="gemini-3.5-flash-lite", summary_length="Medium", pdf_bytes=None):
    prompt = build_study_kit_prompt(summary_length)
    client = genai.Client(api_key=api_key)
    if pdf_bytes:
        contents = [
            types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"),
            prompt,
        ]
    else:
        contents = f"{prompt}\n\nStudy material:\n{text}"

    response = client.models.generate_content(
        model=model_id,
        contents=contents,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return parse_study_kit_json(response.text or "")


def generate_full_study_kit_with_cloudflare(text, account_id, api_key, model_id, summary_length="Medium"):
    prompt = build_study_kit_prompt(summary_length)
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"
    payload = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": "Return ONLY a valid JSON object with no markdown fences or extra commentary."},
            {"role": "user", "content": f"{prompt}\n\nStudy material:\n{text[:24000]}"},
        ],
        "temperature": 0.3,
        "max_tokens": 2500,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "NativeStudyAssistant/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    choices = body.get("choices") or []
    content = ""
    if choices and isinstance(choices[0], dict):
        msg = choices[0].get("message") or {}
        content = msg.get("content") or ""
    return parse_study_kit_json(content)


def generate_local_visual_guide(english_summary):
    points = split_clean_sentences(english_summary)[:5]
    if not points:
        return {"diagram_title": "Chapter Concept Flow", "diagram_steps": [], "visual_cards": []}

    icons = ["🔍", "⚙️", "🔬", "🌍", "✨"]
    steps = []
    cards = []
    for i, pt in enumerate(points):
        short_detail = pt if len(pt) <= 82 else pt[:79].rsplit(" ", 1)[0] + "..."
        steps.append(
            {
                "icon": icons[i % len(icons)],
                "label": f"Step {i + 1}",
                "detail": short_detail,
            }
        )
        cards.append(
            {
                "icon": icons[i % len(icons)],
                "title": f"Key Concept {i + 1}",
                "explanation": pt,
                "example": "",
            }
        )
    return {
        "diagram_title": "Chapter Concept Flow",
        "diagram_steps": steps,
        "visual_cards": cards,
    }


def render_svg_diagram(diagram_title, diagram_steps, theme_name):
    if not diagram_steps:
        return
    is_dark = theme_name == "🌙 Midnight Dark"
    is_xmas = theme_name == "🎄 Christmas"

    canvas_bg = "#0f172a" if is_dark else ("#fffbeb" if is_xmas else "#f8fafc")
    card_bg = "#1e293b" if is_dark else "#ffffff"
    border_c = "#6366f1" if is_dark else ("#b91c1c" if is_xmas else "#4f46e5")
    accent_c = "#2dd4bf" if is_dark else ("#15803d" if is_xmas else "#2563eb")
    title_c = "#f8fafc" if is_dark else "#1e293b"
    detail_c = "#cbd5e1" if is_dark else "#475569"
    arrow_c = "#fbbf24" if is_xmas else ("#818cf8" if is_dark else "#4f46e5")

    box_w = 520
    box_x = 40
    svg_w = 600
    gap = 28
    y = 20
    elements = []

    for i, stp in enumerate(diagram_steps):
        icon = html.escape(stp.get("icon", "🔹"))
        label = html.escape(stp.get("label", f"Step {i + 1}"))
        wrapped = textwrap.wrap(stp.get("detail", ""), width=56)[:2]
        box_h = 62 + len(wrapped) * 18

        elements.append(
            f'<rect x="{box_x}" y="{y}" width="{box_w}" height="{box_h}" rx="12" '
            f'fill="{card_bg}" stroke="{border_c}" stroke-width="2" />'
        )
        elements.append(
            f'<rect x="{box_x}" y="{y}" width="8" height="{box_h}" rx="4" fill="{accent_c}" />'
        )
        elements.append(
            f'<text x="{box_x + 22}" y="{y + 28}" fill="{title_c}" '
            f'font-family="system-ui, sans-serif" font-size="15" font-weight="700">'
            f'{icon}  {label}</text>'
        )
        for j, line in enumerate(wrapped):
            elements.append(
                f'<text x="{box_x + 22}" y="{y + 50 + j * 18}" fill="{detail_c}" '
                f'font-family="system-ui, sans-serif" font-size="13">'
                f'{html.escape(line)}</text>'
            )

        if i < len(diagram_steps) - 1:
            ax = box_x + box_w // 2
            y1 = y + box_h
            y2 = y1 + gap - 6
            elements.append(
                f'<line x1="{ax}" y1="{y1}" x2="{ax}" y2="{y2}" stroke="{arrow_c}" stroke-width="2.5" />'
            )
            elements.append(
                f'<polygon points="{ax - 6},{y2 - 2} {ax + 6},{y2 - 2} {ax},{y2 + 6}" fill="{arrow_c}" />'
            )
        y += box_h + gap

    svg_h = y + 6
    svg_markup = (
        f'<div style="background:{canvas_bg}; border:1px solid {border_c}; border-radius:14px; '
        f'padding:14px; margin-bottom:16px; overflow-x:auto;">'
        f'<svg viewBox="0 0 {svg_w} {svg_h}" width="100%" style="max-width:640px; display:block; margin:0 auto;">'
        + "".join(elements)
        + "</svg></div>"
    )
    st.markdown(svg_markup, unsafe_allow_html=True)

def summarize_long_text(text, tokenizer, model, model_name, summary_length="Medium"):
    words = text.split()
    chunk_size = 280 if "t5" in model_name.lower() else 420
    chunks = [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size)]
    summaries = []
    length_map = {"Short": (20, 60), "Medium": (35, 110), "Detailed": (60, 160)}
    min_l, max_l = length_map.get(summary_length, (35, 110))

    for chunk in chunks:
        prefix = "summarize: " if "t5" in model_name.lower() else ""
        inputs = tokenizer(
            prefix + chunk,
            return_tensors="pt",
            max_length=1024 if "bart" in model_name.lower() else 512,
            truncation=True,
        )
        ids = model.generate(
            inputs["input_ids"],
            max_length=max_l,
            min_length=min(min_l, max(10, len(chunk.split()) // 2)),
            length_penalty=2.0,
            num_beams=4,
            early_stopping=True,
        )
        part = tokenizer.decode(ids[0], skip_special_tokens=True)
        part = ". ".join([s.strip().capitalize() for s in part.split(".") if s.strip()])
        summaries.append(part + ".")
    return deduplicate_sentences(" ".join(summaries))

def convert_to_hinglish(english_text):
    hindi_text = robust_translate(english_text, "hi")
    if HAS_INDIC:
        raw_roman = transliterate(hindi_text, sanscript.DEVANAGARI, sanscript.ITRANS)
        for k, v in {
            "A": "aa",
            "I": "ee",
            "U": "oo",
            "M": "n",
            ".n": "n",
            ".N": "n",
            "Ch": "chh",
            "shh": "sh",
        }.items():
            raw_roman = raw_roman.replace(k, v)
        return raw_roman.capitalize(), hindi_text
    return hindi_text, hindi_text

def extract_key_takeaways(text):
    return [s.rstrip(".।。۔") for s in split_clean_sentences(text) if len(s.strip()) > 10]

STOPWORDS = {
    "through", "between", "because", "without", "another", "against", "however",
    "several", "certain", "various", "becomes", "general", "usually", "process",
    "changes", "present", "example", "including", "different", "important",
    "following", "whereas", "although", "together", "sometimes", "throughout",
}

def generate_flashcards_and_mcqs(english_summary, source_text):
    sentences = [s for s in split_clean_sentences(english_summary) if len(s) > 35 and s[0].isalnum()]
    pool_words = list(
        {
            w.lower()
            for w in re.findall(r"\b[A-Za-z]{6,}\b", source_text + " " + english_summary)
            if w.lower() not in STOPWORDS
        }
    )

    flashcards = []
    mcqs = []
    used_answers = set()

    for sent in sentences[:5]:
        candidates = [
            w
            for w in re.findall(r"\b[A-Za-z]{6,}\b", sent)
            if w.lower() not in STOPWORDS and w.lower() not in used_answers
        ]
        if not candidates:
            candidates = re.findall(r"\b[A-Za-z]{6,}\b", sent)
        if not candidates:
            continue

        target_word = max(candidates, key=len)
        used_answers.add(target_word.lower())
        blank_sent = re.sub(rf"\b{re.escape(target_word)}\b", "_______", sent, count=1)

        flashcards.append(
            {
                "front": f"Fill in the key term:\n{blank_sent}.",
                "back": f"{target_word}\n\nContext: {sent}.",
                "term": target_word,
            }
        )

        distractors = [w for w in pool_words if w != target_word.lower()]
        random.shuffle(distractors)
        fallback_distractors = ["structure", "function", "energy", "system", "method", "balance"]
        chosen_distractors = [d.capitalize() if target_word[0].isupper() else d for d in distractors[:3]]
        while len(chosen_distractors) < 3:
            extra = fallback_distractors[len(chosen_distractors)]
            if extra.lower() != target_word.lower():
                chosen_distractors.append(extra)

        options = chosen_distractors + [target_word]
        random.shuffle(options)
        wrong_reasons = {
            opt: f"'{opt}' does not fit this concept — the chapter specifically describes '{target_word}' here."
            for opt in options
            if opt != target_word
        }
        mcqs.append(
            {
                "question": blank_sent + ".",
                "options": options,
                "answer": target_word,
                "explanation": sent + ".",
                "wrong_reasons": wrong_reasons,
            }
        )

    return flashcards, mcqs

async def _edge_tts_synthesize(text, voice, rate_str):
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate_str)
    buf = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    return buf.getvalue()

def _run_async(coro):
    try:
        asyncio.get_running_loop()
        with ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()
    except RuntimeError:
        return asyncio.run(coro)

def generate_natural_audio(
    text, lang_code, voice_gender="Female", speed_pct=0, override_voice=None
):
    voice_pair = EDGE_VOICE_MAP.get(lang_code)
    chosen_voice = override_voice or (
        (voice_pair[0] if voice_gender == "Female" else voice_pair[1]) if voice_pair else None
    )
    if HAS_EDGE_TTS and chosen_voice and text.strip():
        rate_str = f"{speed_pct:+d}%"
        try:
            audio_bytes = _run_async(_edge_tts_synthesize(text, chosen_voice, rate_str))
            if audio_bytes:
                return audio_bytes, f"Microsoft Neural Voice ({chosen_voice})"
        except Exception:
            if lang_code == "en" and chosen_voice != "en-US-AriaNeural":
                try:
                    audio_bytes = _run_async(
                        _edge_tts_synthesize(text, "en-US-AriaNeural", rate_str)
                    )
                    if audio_bytes:
                        return audio_bytes, "Microsoft Neural Voice (en-US-AriaNeural)"
                except Exception:
                    pass

    return None, None

async def _edge_santa_voice():
    communicate = edge_tts.Communicate(
        text="Ho ho ho! Merry Christmas! Happy studying!",
        voice="en-US-GuyNeural",
        rate="-8%",
        pitch="-18Hz",
    )
    buf = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    return buf.getvalue()

def get_santa_audio_bytes():
    candidates = [
        Path(__file__).resolve().parent / "ho-ho-ho-merry-christmas.mp3",
        Path.cwd() / "ho-ho-ho-merry-christmas.mp3",
        Path("ho-ho-ho-merry-christmas.mp3"),
    ]
    for audio_path in candidates:
        if audio_path.is_file():
            try:
                data = audio_path.read_bytes()
                if data:
                    return data
            except Exception:
                pass
    if HAS_EDGE_TTS:
        try:
            data = _run_async(_edge_santa_voice())
            if data:
                return data
        except Exception:
            pass
    return None

def render_santa_sound_button(repeat_every_ms=240000):
    audio_bytes = get_santa_audio_bytes()
    if not audio_bytes:
        st.warning("Could not load Santa audio.")
        return
    b64_audio = base64.b64encode(audio_bytes).decode("ascii")
    player_html = (
        "<style>"
        "html, body { margin: 0; padding: 0; background: transparent; overflow: hidden; }"
        ".santa-btn {"
        "  width: 100%; padding: 9px 12px; border-radius: 10px;"
        "  border: 1px solid #fbbf24; cursor: pointer; font-family: system-ui, sans-serif;"
        "  font-size: 14px; font-weight: 700; color: #ffffff;"
        "  background: linear-gradient(90deg, #b91c1c 0%, #dc2626 55%, #15803d 100%);"
        "  box-shadow: 0 3px 10px rgba(0, 0, 0, 0.25);"
        "}"
        ".santa-btn:hover { filter: brightness(1.08); }"
        "</style>"
        f'<audio id="santaAudio" preload="auto" src="data:audio/mp3;base64,{b64_audio}"></audio>'
        '<button class="santa-btn" onclick="playSantaCheer()">🎅 Play &#39;Ho Ho Ho!&#39;</button>'
        "<script>"
        "let timerStarted = false;"
        "function playSantaCheer() {"
        "  const el = document.getElementById('santaAudio');"
        "  if (el) {"
        "    el.currentTime = 0;"
        "    el.play().catch((err) => { console.log(err); });"
        "  }"
        "  if (!timerStarted) {"
        "    timerStarted = true;"
        f"    setInterval(playSantaCheer, {repeat_every_ms});"
        "  }"
        "}"
        "</script>"
    )
    components.html(player_html, height=48)

def build_printable_html_sheet(res):
    is_same_as_eng = res["final_summary"].strip() == res["eng_summary"].strip()
    eng_ref_html = (
        ""
        if is_same_as_eng
        else f"<h2>🇬🇧 English Reference Summary</h2><div class='box'>{html.escape(res['eng_summary'])}</div>"
    )
    takeaways_li = "".join(
        f"<li>{html.escape(pt)}</li>" for pt in extract_key_takeaways(res["final_summary"])
    )
    quiz_html = "".join(
        f"<div class='q'><strong>Q{i}.</strong> {html.escape(q['question'])}<br>"
        f"<em>Options:</em> {html.escape(', '.join(q['options']))}<br>"
        f"<span class='ans'>Answer: {html.escape(q['answer'])}</span></div>"
        for i, q in enumerate(res["mcqs"], 1)
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Study Sheet — {html.escape(res['lang_label'])}</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 800px; margin: 32px auto; padding: 0 20px; color: #1e293b; line-height: 1.65; }}
  h1 {{ color: #991b1b; border-bottom: 2px solid #f59e0b; padding-bottom: 8px; }}
  h2 {{ color: #166534; margin-top: 24px; }}
  .box {{ background: #f8fafc; border-left: 4px solid #b91c1c; padding: 16px; border-radius: 8px; }}
  .q {{ background: #f0fdf4; border: 1px solid #bbf7d0; padding: 12px; border-radius: 8px; margin-bottom: 10px; }}
  .ans {{ color: #15803d; font-weight: 600; }}
  .print-btn {{ background: #166534; color: #fff; border: none; padding: 10px 18px; border-radius: 8px; cursor: pointer; font-size: 1rem; margin-bottom: 16px; }}
  @media print {{ .print-btn {{ display: none; }} }}
</style>
</head>
<body>
  <button class="print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>
  <h1>🎓 Native Study Assistant — Study Sheet</h1>
  <p><strong>Language:</strong> {html.escape(res['lang_label'])}</p>
  <h2>🗣️ Summary</h2>
  <div class="box">{html.escape(res['final_summary'])}</div>
  <h2>📌 Key Takeaways</h2>
  <ul>{takeaways_li}</ul>
  {eng_ref_html}
  <h2>📝 Practice Quiz & Answer Key</h2>
  {quiz_html or '<p>No quiz questions generated for this passage.</p>'}
</body>
</html>"""

def build_pdf_study_sheet(res):
    if not HAS_FPDF:
        return None

    def latin_safe(text):
        cleaned = str(text or "").encode("latin-1", "ignore").decode("latin-1")
        return re.sub(r"\s+", " ", cleaned).strip()

    try:
        pdf = FPDF()
        pdf.set_margins(15, 15, 15)
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        page_w = pdf.epw

        def write_line(text, h=6):
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(page_w, h, text)

        pdf.set_font("Helvetica", "B", 16)
        write_line("Native Study Assistant - Study Sheet", h=9)
        pdf.set_font("Helvetica", "I", 10)
        write_line(f"Language: {latin_safe(res['lang_label']) or 'Selected Language'}", h=6)
        pdf.ln(4)

        translated_safe = latin_safe(res["final_summary"])
        if len(translated_safe) >= max(15, len(res["final_summary"]) // 3):
            pdf.set_font("Helvetica", "B", 13)
            write_line("Translated Summary", h=8)
            pdf.set_font("Helvetica", "", 11)
            write_line(translated_safe, h=6)
            pdf.ln(4)
        else:
            pdf.set_font("Helvetica", "I", 10)
            write_line(
                "Note: Non-Latin script summary is included in the Printable HTML Study Sheet and .txt download for full font fidelity.",
                h=6,
            )
            pdf.ln(3)

        if res["final_summary"].strip() != res["eng_summary"].strip():
            pdf.set_font("Helvetica", "B", 13)
            write_line("English Summary", h=8)
            pdf.set_font("Helvetica", "", 11)
            write_line(latin_safe(res["eng_summary"]), h=6)
            pdf.ln(4)

        if res["mcqs"]:
            pdf.set_font("Helvetica", "B", 13)
            write_line("Practice Quiz", h=8)
            pdf.set_font("Helvetica", "", 11)
            for i, q in enumerate(res["mcqs"], 1):
                write_line(f"Q{i}. {latin_safe(q['question'])}", h=6)
                write_line(f"Options: {latin_safe(', '.join(q['options']))}", h=6)
                write_line(f"Answer: {latin_safe(q['answer'])}", h=6)
                pdf.ln(2)

        raw_pdf = pdf.output()
        return bytes(raw_pdf) if isinstance(raw_pdf, (bytes, bytearray)) else raw_pdf.encode("latin-1")
    except Exception:
        return None

with st.sidebar:
    st.header("⚙️ Study Settings")

    theme_choice = st.selectbox(
        "🎨 App Theme:",
        options=["🎄 Christmas", "🎓 Classic Light", "🌙 Midnight Dark"],
        index=0,
    )

    enable_festive_fx = False
    enable_santa_sound = False
    if theme_choice == "🎄 Christmas":
        enable_festive_fx = st.checkbox("❄️ Falling Snow, Flowers & Santa", value=True)
        enable_santa_sound = st.checkbox("🔔 Santa 'Ho Ho Ho!' Sound", value=True)
        if enable_santa_sound:
            render_santa_sound_button(repeat_every_ms=240000)
            st.caption("Click once to play & unlock the 4-minute Santa cheer timer.")

    st.markdown("---")
    target_lang = st.selectbox(
        "🗣️ Output Language (click & type to search):",
        options=LANGUAGES,
        format_func=lambda x: x[0],
        placeholder="Type to search 80+ languages...",
    )
    st.caption(f"🌐 {len(LANGUAGES)} languages available — click the box above and type to search.")

    st.markdown("---")
    gemini_api_key = get_gemini_api_key()
    cf_account_id, cf_api_key = get_cloudflare_credentials()
    model_keys = list(MODEL_OPTIONS.keys())
    if HAS_GENAI and gemini_api_key:
        default_model_idx = 0
    elif cf_account_id and cf_api_key:
        default_model_idx = next((i for i, k in enumerate(model_keys) if MODEL_OPTIONS[k][0] == "cloudflare"), 0)
    else:
        default_model_idx = next((i for i, k in enumerate(model_keys) if MODEL_OPTIONS[k][0] == "local"), 0)
    model_choice_label = st.selectbox(
        "🤖 Summarization Model:",
        options=model_keys,
        index=default_model_idx,
        help="Google Gemini models read PDFs + diagrams natively (GEMINI_API_KEY). Cloudflare Workers AI uses CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_KEY.",
    )
    selected_provider, selected_model_id = MODEL_OPTIONS[model_choice_label]
    if selected_provider == "google":
        if not HAS_GENAI:
            st.warning("Add `google-genai` to requirements.txt to use Google Gemini models. Falling back to t5-small.")
        elif not gemini_api_key:
            st.warning("Add `GEMINI_API_KEY` in Streamlit Secrets to use Google Gemini models. Falling back to t5-small.")
    elif selected_provider == "cloudflare":
        if not cf_account_id or not cf_api_key:
            st.warning("Add `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_KEY` in Streamlit Secrets to use Cloudflare Workers AI. Falling back to t5-small.")

    summary_length = st.select_slider(
        "📏 Summary Detail Level:",
        options=["Short", "Medium", "Detailed"],
        value="Medium",
    )
    selected_english_voice = None
    if not HAS_EDGE_TTS:
        st.warning("Add `edge-tts` to requirements.txt to enable Microsoft Clipchamp-style neural voices.")
    if target_lang[1] == "en":
        voice_preset = st.selectbox(
            "🎙️ Narrator Voice (Microsoft Neural):",
            options=list(CLIPCHAMP_ENGLISH_VOICES.keys()),
            index=0,
        )
        selected_english_voice = CLIPCHAMP_ENGLISH_VOICES[voice_preset]
        voice_gender = "Female"
    else:
        voice_gender = st.radio(
            "🎙️ Narrator Voice (Microsoft Neural):",
            options=["Female", "Male"],
            horizontal=True,
        )
    speech_speed = st.slider(
        "⏩ Speech Speed (%):",
        min_value=-30,
        max_value=30,
        value=0,
        step=5,
        help="Negative values speak slower; positive values speak faster.",
    )

    st.markdown("---")
    if theme_choice == "🎄 Christmas":
        st.caption("🎁 Happy Holidays! Study smarter in 80+ languages.")
    else:
        st.caption("📚 Study smarter in 80+ languages.")

inject_theme(theme_choice, enable_animations=enable_festive_fx)

use_google_api = (
    selected_provider == "google" and HAS_GENAI and bool(gemini_api_key)
)
use_cloudflare_api = (
    selected_provider == "cloudflare" and bool(cf_account_id) and bool(cf_api_key)
)
use_cloud_api = use_google_api or use_cloudflare_api
active_local_model = selected_model_id if selected_provider == "local" else "t5-small"
tokenizer, model = (None, None) if use_cloud_api else load_model(active_local_model)

garland_html = (
    '<div class="xmas-garland">🎄 🌺 ❄️ 🎁 ⭐ 🔔 🌸 ❄️ 🎄</div>'
    if theme_choice == "🎄 Christmas"
    else ""
)
hero_html = (
    f'<div class="hero-banner">'
    f'{garland_html}'
    f'<h1>🎓 Native Study Assistant</h1>'
    f'<p>Upload a PDF/Word chapter or paste your study notes to get a '
    f'<b>simplified summary, audio lesson, flashcards, and scored quiz</b> in 80+ languages.</p>'
    f'</div>'
)
st.markdown(hero_html, unsafe_allow_html=True)

col_input, col_output = st.columns([1.05, 1], gap="large")

with col_input:
    st.subheader("📥 1. Study Material")

    uploaded_file = st.file_uploader(
        "📄 Upload a chapter or lecture file (.pdf, .docx, .txt):",
        type=["pdf", "docx", "txt"],
    )
    if uploaded_file is not None and uploaded_file.name != st.session_state.last_uploaded_file:
        extracted, pdf_raw, err = extract_text_from_upload(uploaded_file)
        if err:
            st.error(err)
        elif extracted or pdf_raw:
            st.session_state.input_text = extracted or ""
            st.session_state.uploaded_pdf_bytes = pdf_raw
            st.session_state.last_uploaded_file = uploaded_file.name
            extra_note = " (diagrams + text ready for Gemini)" if pdf_raw else ""
            st.success(
                f"✅ Loaded **{len((extracted or '').split())} words** from `{uploaded_file.name}`{extra_note}."
            )
        else:
            st.warning("No readable text was found in that file.")

    if st.button("🗑️ Clear Text", use_container_width=True):
        st.session_state.input_text = ""
        st.session_state.results = None
        st.session_state.last_uploaded_file = None
        st.session_state.uploaded_pdf_bytes = None
        st.session_state.quiz_celebrated = False
        st.session_state.quiz_answers = {}

    input_text = st.text_area(
        "Paste your lesson or study notes here:",
        value=st.session_state.input_text,
        height=240,
    )
    st.session_state.input_text = input_text
    word_count = len(input_text.split()) if input_text.strip() else 0
    st.caption(f"📊 Word Count: **{word_count} words**")

    process_btn = st.button(
        "🚀 Summarize, Translate & Build Study Kit",
        type="primary",
        use_container_width=True,
    )

if process_btn:
    if not input_text.strip() or word_count < 15:
        st.warning("⚠️ Please paste or upload at least 15 words to generate a study kit.")
    else:
        with st.status(
            "🤖 AI is processing your notes into simpler forms...", expanded=True
        ) as status:
            st.write("1️⃣ Analyzing notes, diagrams & building study kit...")
            active_pdf_bytes = st.session_state.uploaded_pdf_bytes if st.session_state.last_uploaded_file else None
            cloud_kit = None
            cloud_err = None
            if use_google_api:
                try:
                    cloud_kit = generate_full_study_kit_with_gemini(
                        input_text,
                        gemini_api_key,
                        model_id=selected_model_id,
                        summary_length=summary_length,
                        pdf_bytes=active_pdf_bytes,
                    )
                except Exception as exc:
                    cloud_err = f"Google Gemini ({selected_model_id}): {str(exc)[:180]}"
                    cloud_kit = None
            elif use_cloudflare_api:
                try:
                    cloud_kit = generate_full_study_kit_with_cloudflare(
                        input_text,
                        cf_account_id,
                        cf_api_key,
                        model_id=selected_model_id,
                        summary_length=summary_length,
                    )
                except Exception as exc:
                    cloud_err = f"Cloudflare ({selected_model_id}): {str(exc)[:180]}"
                    cloud_kit = None

            if cloud_kit and cloud_kit.get("summary"):
                eng_summary = cloud_kit["summary"]
                takeaways_eng = cloud_kit.get("takeaways") or extract_key_takeaways(eng_summary)
                flashcards = cloud_kit.get("flashcards") or []
                mcqs = cloud_kit.get("mcqs") or []
                visual_guide = cloud_kit.get("visual_guide") or generate_local_visual_guide(eng_summary)
            else:
                if cloud_err:
                    st.warning(f"⚠️ Cloud API could not respond ({cloud_err}) — switched to local fallback.")
                if tokenizer is None or model is None:
                    tokenizer, model = load_model(active_local_model)
                eng_summary = summarize_long_text(
                    input_text, tokenizer, model, active_local_model, summary_length
                )
                takeaways_eng = extract_key_takeaways(eng_summary)
                flashcards, mcqs = generate_flashcards_and_mcqs(eng_summary, input_text)
                visual_guide = generate_local_visual_guide(eng_summary)

            if not flashcards or not mcqs:
                fb_cards, fb_mcqs = generate_flashcards_and_mcqs(eng_summary, input_text)
                flashcards = flashcards or fb_cards
                mcqs = mcqs or fb_mcqs

            lang_label, lang_code, _, _ = target_lang
            st.write(f"2️⃣ Translating into **{lang_label}**...")
            try:
                if lang_code == "hinglish":
                    final_summary, tts_text = convert_to_hinglish(eng_summary)
                    final_takeaways = extract_key_takeaways(final_summary)
                elif lang_code != "en":
                    final_summary = robust_translate(eng_summary, lang_code)
                    tts_text = final_summary
                    final_takeaways = extract_key_takeaways(final_summary)
                else:
                    final_summary = eng_summary
                    tts_text = eng_summary
                    final_takeaways = takeaways_eng
            except Exception:
                final_summary = eng_summary
                tts_text = eng_summary
                final_takeaways = takeaways_eng

            st.write("3️⃣ Generating Microsoft Neural audio lesson...")
            audio_data, audio_engine = generate_natural_audio(
                tts_text,
                lang_code,
                voice_gender,
                speech_speed,
                override_voice=selected_english_voice if lang_code == "en" else None,
            )

            st.session_state.results = {
                "lang_label": lang_label,
                "final_summary": final_summary,
                "final_takeaways": final_takeaways,
                "eng_summary": eng_summary,
                "audio_data": audio_data,
                "audio_engine": audio_engine,
                "flashcards": flashcards,
                "mcqs": mcqs,
                "visual_guide": visual_guide,
            }
            st.session_state.flashcard_idx = 0
            st.session_state.flashcard_flipped = False
            st.session_state.quiz_celebrated = False
            st.session_state.quiz_answers = {}

            done_label = "🎄 Study Kit Ready!" if theme_choice == "🎄 Christmas" else "✅ Study Kit Ready!"
            status.update(label=done_label, state="complete", expanded=False)

with col_output:
    st.subheader("📖 2. Simplified Study Kit")
    if st.session_state.results:
        res = st.session_state.results
        tab1, tab_vis, tab2, tab3, tab4 = st.tabs(
            [
                f"🗣️ {res['lang_label']}",
                "🎨 Visual Guide",
                "🇬🇧 English",
                "🃏 Flashcards",
                "📝 Scored Quiz",
            ]
        )

        with tab1:
            st.markdown(
                f"<div class='summary-box'>{html.escape(res['final_summary'])}</div>",
                unsafe_allow_html=True,
            )
            st.markdown("**📌 Key Takeaways:**")
            for pt in res.get("final_takeaways") or extract_key_takeaways(res["final_summary"]):
                st.markdown(f"- {pt}")

            if res["audio_data"]:
                st.markdown("### 🎧 Audio Lesson")
                st.audio(res["audio_data"], format="audio/mp3")
                if res.get("audio_engine"):
                    st.caption(f"🎙️ Powered by {res['audio_engine']}")
            else:
                st.info(
                    f"🔇 Audio narration is not available for **{res['lang_label']}**, "
                    "but your translated summary, flashcards, and quiz are ready."
                )

            st.markdown("### 📥 Export Study Kit")
            d1, d2 = st.columns(2)
            with d1:
                st.download_button(
                    "📄 Download Notes (.txt)",
                    data=res["final_summary"],
                    file_name="study_notes.txt",
                    use_container_width=True,
                )
            with d2:
                if res["audio_data"]:
                    st.download_button(
                        "🎵 Download Audio (.mp3)",
                        data=res["audio_data"],
                        file_name="audio_lesson.mp3",
                        mime="audio/mp3",
                        use_container_width=True,
                    )

            d3, d4 = st.columns(2)
            with d3:
                html_sheet = build_printable_html_sheet(res)
                st.download_button(
                    "🖨️ Printable Study Sheet (.html)",
                    data=html_sheet,
                    file_name="study_sheet.html",
                    mime="text/html",
                    use_container_width=True,
                )
            with d4:
                pdf_bytes = build_pdf_study_sheet(res)
                if pdf_bytes:
                    st.download_button(
                        "📕 Download PDF Sheet (.pdf)",
                        data=pdf_bytes,
                        file_name="study_sheet.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
                elif not HAS_FPDF:
                    st.caption("Tip: Add `fpdf2` to requirements.txt to enable direct `.pdf` export.")
                else:
                    st.caption("PDF export unavailable for this passage — use the Printable Study Sheet (.html).")

        with tab_vis:
            vg = res.get("visual_guide") or {}
            steps_v = vg.get("diagram_steps", [])
            if steps_v:
                st.markdown(f"### 🗺️ {vg.get('diagram_title', 'Visual Concept Flow')}")
                render_svg_diagram(vg.get("diagram_title", "Visual Concept Flow"), steps_v, theme_choice)
            cards_v = vg.get("visual_cards", [])
            if cards_v:
                st.markdown("### 🧩 Visual Concept Breakdown")
                for vc in cards_v:
                    ex_html = (
                        f"<br><span style='opacity:0.85;'><b>Example:</b> {html.escape(vc['example'])}</span>"
                        if vc.get("example")
                        else ""
                    )
                    st.markdown(
                        f"<div class='quiz-card'>"
                        f"<b>{html.escape(vc['icon'])} {html.escape(vc['title'])}</b><br>"
                        f"{html.escape(vc['explanation'])}{ex_html}"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
            if not steps_v and not cards_v:
                st.info("Generate a study kit to view visual diagrams and concept cards.")

        with tab2:
            st.markdown(
                f"<div class='summary-box'>{html.escape(res['eng_summary'])}</div>",
                unsafe_allow_html=True,
            )

        with tab3:
            cards = res.get("flashcards", [])
            if cards:
                idx = st.session_state.flashcard_idx % len(cards)
                card = cards[idx]
                is_flipped = st.session_state.flashcard_flipped
                badge = f"Card {idx + 1} of {len(cards)} • {'ANSWER' if is_flipped else 'PROMPT'}"
                content = card["back"] if is_flipped else card["front"]
                safe_content = html.escape(content).replace("\n", "<br>")

                card_html = (
                    f'<div class="flashcard-box">'
                    f'<div class="flashcard-badge">{badge}</div>'
                    f'<div class="flashcard-text">{safe_content}</div>'
                    f'</div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)

                fc1, fc2, fc3 = st.columns(3)
                with fc1:
                    if st.button("⬅️ Previous", use_container_width=True):
                        st.session_state.flashcard_idx = (idx - 1) % len(cards)
                        st.session_state.flashcard_flipped = False
                        st.rerun()
                with fc2:
                    flip_label = "🔄 Show Prompt" if is_flipped else "👀 Flip Card"
                    if st.button(flip_label, use_container_width=True):
                        st.session_state.flashcard_flipped = not is_flipped
                        st.rerun()
                with fc3:
                    if st.button("Next ➡️", use_container_width=True):
                        st.session_state.flashcard_idx = (idx + 1) % len(cards)
                        st.session_state.flashcard_flipped = False
                        st.rerun()
            else:
                st.info("Paste a slightly longer passage to generate interactive flashcards.")

        with tab4:
            mcqs = res.get("mcqs", [])
            if mcqs:
                labels = ["A", "B", "C", "D"]
                for idx, q in enumerate(mcqs):
                    st.markdown(
                        f"<div class='quiz-card'><b>Q{idx + 1}:</b> {html.escape(q['question'])}</div>",
                        unsafe_allow_html=True,
                    )
                    picked = st.session_state.quiz_answers.get(idx)
                    for opt_i, opt in enumerate(q["options"]):
                        prefix = labels[opt_i] if opt_i < len(labels) else str(opt_i + 1)
                        marker = ""
                        if picked == opt:
                            marker = " ✅" if opt == q["answer"] else " ❌"
                        if st.button(
                            f"{prefix}. {opt}{marker}",
                            key=f"mcq_btn_{idx}_{opt_i}",
                            use_container_width=True,
                        ):
                            st.session_state.quiz_answers[idx] = opt
                            st.rerun()

                    if picked is not None:
                        if picked == q["answer"]:
                            st.success(f"✅ **Correct!** {q.get('explanation', '')}")
                        else:
                            wrong_map = q.get("wrong_reasons", {})
                            why_wrong = wrong_map.get(
                                picked,
                                f"'{picked}' does not match what the chapter states for this question.",
                            )
                            st.error(f"❌ **Wrong!** Why **{picked}** is incorrect: {why_wrong}")
                            st.info(
                                f"✅ **Correct Answer:** {q['answer']} — {q.get('explanation', '')}"
                            )

                answered_count = len(st.session_state.quiz_answers)
                if answered_count > 0:
                    correct_count = sum(
                        1
                        for i, q in enumerate(mcqs)
                        if st.session_state.quiz_answers.get(i) == q["answer"]
                    )
                    if answered_count == len(mcqs):
                        pct = int((correct_count / len(mcqs)) * 100)
                        st.info(f"🏆 **Final Score: {correct_count} / {len(mcqs)} ({pct}%)**")
                        if pct == 100 and not st.session_state.quiz_celebrated:
                            st.session_state.quiz_celebrated = True
                            st.balloons()
                    else:
                        st.caption(
                            f"📊 Progress: {answered_count} / {len(mcqs)} answered • {correct_count} correct so far"
                        )

                    if st.button("🔄 Reset Quiz", use_container_width=True):
                        st.session_state.quiz_answers = {}
                        st.session_state.quiz_celebrated = False
                        st.rerun()
            else:
                st.info("Please paste a slightly longer paragraph to generate a multiple-choice quiz.")
    else:
        st.info(
            "👈 Upload a PDF/Word file or paste your chapter on the left to get started!"
        )
