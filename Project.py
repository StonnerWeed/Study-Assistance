import html
import io
import json
import random
import re
import urllib.parse
import urllib.request

import streamlit as st
from deep_translator import GoogleTranslator, MyMemoryTranslator
from gtts import gTTS
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

# Optional libraries (gracefully handled if not yet installed)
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

# Comprehensive catalog of Indian and international languages
# Format: (Display Label, Google Translate Code, gTTS Code or None, MyMemory Code)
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

SAMPLE_NOTES = {
    "🧬 Biology — Photosynthesis": (
        "Photosynthesis is the biological process by which green plants, algae, and certain bacteria "
        "transform light energy from the sun into chemical energy. During this process, plants capture "
        "sunlight using chlorophyll present in their leaves. They absorb water from the soil through "
        "their roots and take in carbon dioxide from the air through tiny pores called stomata. "
        "Using solar energy, plants convert water and carbon dioxide into glucose, which serves as "
        "food for the plant to grow, and release oxygen back into the atmosphere as a byproduct. "
        "This oxygen is essential for the survival of almost all living organisms on Earth."
    ),
    "🏛️ History — Industrial Revolution": (
        "The Industrial Revolution began in Great Britain in the late eighteenth century and transformed "
        "agrarian economies into industrialized, urban societies. Innovations such as the steam engine, "
        "mechanized textile looms, and improved iron production dramatically increased manufacturing output. "
        "Railways and steamships revolutionized transportation, linking distant markets and accelerating "
        "global trade. While industrialization raised productivity and eventually improved living standards, "
        "it also brought crowded cities, difficult factory working conditions, and significant environmental "
        "changes that reshaped modern society."
    ),
    "💻 Computer Science — Machine Learning": (
        "Machine learning is a subfield of artificial intelligence that enables computers to learn patterns "
        "from data without being explicitly programmed for every rule. In supervised learning, algorithms "
        "train on labeled examples to predict outcomes such as email spam detection or medical diagnoses. "
        "Unsupervised learning discovers hidden structures in unlabeled datasets, like customer segmentation. "
        "Modern deep learning uses multi-layered neural networks to achieve high accuracy in speech recognition, "
        "language translation, and computer vision tasks."
    ),
    "📈 Economics — Supply & Demand": (
        "The law of supply and demand explains how prices are determined in a market economy. When the "
        "demand for a product increases while its supply remains limited, prices tend to rise as buyers "
        "compete for scarce goods. Conversely, when supply exceeds consumer demand, sellers lower prices "
        "to clear excess inventory. The equilibrium price occurs at the point where the quantity supplied "
        "equals the quantity demanded, balancing the incentives of both producers and consumers."
    ),
}

MODEL_OPTIONS = {
    "⚡ Fast & Lightweight (t5-small)": "t5-small",
    "🧠 Higher Quality (distilbart-cnn-12-6)": "sshleifer/distilbart-cnn-12-6",
}

st.set_page_config(
    page_title="Native Study Assistant",
    page_icon="🎓",
    layout="wide",
)

# Initialize session state
defaults = {
    "input_text": "",
    "results": None,
    "last_uploaded_file": None,
    "flashcard_idx": 0,
    "flashcard_flipped": False,
    "quiz_submitted": False,
    "quiz_answers": {},
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


def inject_theme(theme_name: str, enable_animations: bool = True):
    """Apply high-contrast Christmas, Classic Light, or Midnight Dark styling."""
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
        snowflakes_html = f'<div class="xmas-snow-layer" aria-hidden="true">{flake_divs}</div>'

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
        .stApp [data-testid="stAppViewContainer"] h1,
        .stApp [data-testid="stAppViewContainer"] h2,
        .stApp [data-testid="stAppViewContainer"] h3,
        .stApp [data-testid="stAppViewContainer"] p,
        .stApp [data-testid="stAppViewContainer"] label,
        .stApp [data-testid="stAppViewContainer"] li,
        .stApp [data-testid="stAppViewContainer"] small,
        .stApp [data-testid="stCaptionContainer"],
        .stApp button[data-baseweb="tab"] {
            color: #1e293b !important;
        }
        /* Main area widgets */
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
        /* Festive Sidebar */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #14532d 0%, #166534 55%, #1e3a2f 100%) !important;
            border-right: 3px solid #d97706;
        }
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] small,
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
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
        /* Dark inputs, selects, textareas */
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
        /* Dark file uploader, alerts, and secondary buttons */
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
    else:  # Classic Light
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
        /* Light inputs, selects, textareas */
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
    """

    st.markdown(f"<style>{shared_css}\n{css}</style>{snowflakes_html}", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading AI summarization model...")
def load_model(model_name: str):
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    return tokenizer, model


def extract_text_from_upload(uploaded_file):
    """Extract plain text from an uploaded PDF, DOCX, or TXT file."""
    filename = uploaded_file.name.lower()
    if filename.endswith(".txt"):
        return uploaded_file.read().decode("utf-8", errors="ignore"), None
    if filename.endswith(".pdf"):
        if not HAS_PYPDF:
            return None, "Please add `pypdf` to your requirements.txt to read PDF files."
        reader = PdfReader(uploaded_file)
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip(), None
    if filename.endswith(".docx"):
        if not HAS_DOCX:
            return None, "Please add `python-docx` to your requirements.txt to read Word files."
        document = docx.Document(uploaded_file)
        text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
        return text.strip(), None
    return None, "Unsupported file format. Please upload a PDF, DOCX, or TXT file."


@st.cache_data(show_spinner=False)
def robust_translate(text, target_lang):
    if target_lang == "en" or not text.strip():
        return text

    # 1. Direct Google GTX API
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

    # 2. deep_translator Google
    try:
        return GoogleTranslator(source="auto", target=target_lang).translate(text)
    except Exception:
        pass

    # 3. MyMemory Fallback
    try:
        mm_target = MYMEMORY_MAP.get(target_lang, target_lang)
        return MyMemoryTranslator(source="en-GB", target=mm_target).translate(text)
    except Exception:
        return text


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
    return " ".join(summaries)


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
    parts = re.split(r"[.।。۔!?]+", text)
    return [p.strip() for p in parts if len(p.strip()) > 5]


STOPWORDS = {
    "through", "between", "because", "without", "another", "against", "however",
    "several", "certain", "various", "becomes", "general", "usually", "process",
    "changes", "present", "example", "including", "different", "important",
    "following", "whereas", "although", "together", "sometimes", "throughout",
}


def generate_flashcards_and_mcqs(english_summary, source_text):
    """Build interactive flashcards and multiple-choice questions from the summary."""
    sentences = [s.strip() for s in re.split(r"[.!?]+", english_summary) if len(s.strip()) > 25]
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
        mcqs.append(
            {
                "question": blank_sent + ".",
                "options": options,
                "answer": target_word,
                "explanation": sent + ".",
            }
        )

    return flashcards, mcqs


def build_printable_html_sheet(res):
    """Create a self-contained printable HTML study sheet supporting all international scripts."""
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
  <h2>🗣️ Translated Summary</h2>
  <div class="box">{html.escape(res['final_summary'])}</div>
  <h2>📌 Key Takeaways</h2>
  <ul>{takeaways_li}</ul>
  <h2>🇬🇧 English Reference Summary</h2>
  <div class="box">{html.escape(res['eng_summary'])}</div>
  <h2>📝 Practice Quiz & Answer Key</h2>
  {quiz_html or '<p>No quiz questions generated for this passage.</p>'}
</body>
</html>"""


def build_pdf_study_sheet(res):
    """Generate a PDF study sheet using fpdf2 when installed."""
    if not HAS_FPDF:
        return None

    def latin_safe(text):
        return text.encode("latin-1", "ignore").decode("latin-1").strip()

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Native Study Assistant - Study Sheet", ln=True)
    pdf.set_font("Helvetica", "I", 10)
    pdf.cell(0, 7, f"Language: {latin_safe(res['lang_label']) or 'Selected Language'}", ln=True)
    pdf.ln(4)

    translated_safe = latin_safe(res["final_summary"])
    if len(translated_safe) >= max(15, len(res["final_summary"]) // 3):
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Translated Summary", ln=True)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, translated_safe)
        pdf.ln(4)
    else:
        pdf.set_font("Helvetica", "I", 10)
        pdf.multi_cell(
            0,
            6,
            "Note: Non-Latin script summary is included in the Printable HTML Study Sheet and .txt download for full font fidelity.",
        )
        pdf.ln(3)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "English Summary", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin_safe(res["eng_summary"]))
    pdf.ln(4)

    if res["mcqs"]:
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Practice Quiz", ln=True)
        pdf.set_font("Helvetica", "", 11)
        for i, q in enumerate(res["mcqs"], 1):
            pdf.multi_cell(0, 6, f"Q{i}. {latin_safe(q['question'])}")
            pdf.multi_cell(0, 6, f"   Options: {latin_safe(', '.join(q['options']))}")
            pdf.multi_cell(0, 6, f"   Answer: {latin_safe(q['answer'])}")
            pdf.ln(2)

    raw_pdf = pdf.output(dest="S")
    return bytes(raw_pdf) if isinstance(raw_pdf, (bytes, bytearray)) else raw_pdf.encode("latin-1")


# Sidebar controls
with st.sidebar:
    st.header("⚙️ Study Settings")

    theme_choice = st.selectbox(
        "🎨 App Theme:",
        options=["🎄 Christmas", "🎓 Classic Light", "🌙 Midnight Dark"],
        index=0,
    )

    enable_festive_fx = False
    if theme_choice == "🎄 Christmas":
        enable_festive_fx = st.checkbox("❄️ Falling Snow & Holiday Flowers", value=True)

    st.markdown("---")
    lang_search = st.text_input(
        "🔍 Search Languages:",
        placeholder="e.g., Spanish, German, Japanese, Hindi...",
    ).strip()

    if lang_search:
        query = lang_search.lower()
        filtered_languages = [
            lang
            for lang in LANGUAGES
            if query in lang[0].lower() or query in lang[1].lower()
        ]
    else:
        filtered_languages = LANGUAGES

    st.caption(f"🌐 Showing {len(filtered_languages)} of {len(LANGUAGES)} languages")

    if filtered_languages:
        target_lang = st.selectbox(
            "🗣️ Output Language:",
            options=filtered_languages,
            format_func=lambda x: x[0],
        )
    else:
        st.warning(f"No languages found matching '{lang_search}'. Defaulting to English.")
        target_lang = LANGUAGES[0]

    st.markdown("---")
    model_choice_label = st.selectbox(
        "🤖 Summarization Model:",
        options=list(MODEL_OPTIONS.keys()),
        index=0,
        help="t5-small is faster on free hosting; DistilBART produces richer academic summaries.",
    )
    selected_model_name = MODEL_OPTIONS[model_choice_label]

    summary_length = st.select_slider(
        "📏 Summary Detail Level:",
        options=["Short", "Medium", "Detailed"],
        value="Medium",
    )
    slow_audio = st.checkbox("🐢 Slow Audio Speed", value=False)

    st.markdown("---")
    if theme_choice == "🎄 Christmas":
        st.caption("🎁 Happy Holidays! Study smarter in 80+ languages.")
    else:
        st.caption("📚 Study smarter in 80+ languages.")

# Apply selected theme
inject_theme(theme_choice, enable_animations=enable_festive_fx)

# Load selected model
tokenizer, model = load_model(selected_model_name)

# Hero Banner (kept flush-left so Markdown never treats indented HTML as a code block)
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
        extracted, err = extract_text_from_upload(uploaded_file)
        if err:
            st.error(err)
        elif extracted:
            st.session_state.input_text = extracted
            st.session_state.last_uploaded_file = uploaded_file.name
            st.success(
                f"✅ Loaded **{len(extracted.split())} words** from `{uploaded_file.name}`."
            )
        else:
            st.warning("No readable text was found in that file.")

    sample_col, load_col, clear_col = st.columns([2.0, 1.35, 0.85])
    with sample_col:
        selected_sample = st.selectbox(
            "Sample Library",
            options=list(SAMPLE_NOTES.keys()),
            label_visibility="collapsed",
        )
    with load_col:
        if st.button("✨ Load Sample", use_container_width=True):
            st.session_state.input_text = SAMPLE_NOTES[selected_sample]
            st.session_state.last_uploaded_file = None
    with clear_col:
        if st.button("🗑️ Clear", use_container_width=True):
            st.session_state.input_text = ""
            st.session_state.results = None
            st.session_state.last_uploaded_file = None
            st.session_state.quiz_submitted = False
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
            st.write("1️⃣ Summarizing your notes into a simpler form...")
            eng_summary = summarize_long_text(
                input_text, tokenizer, model, selected_model_name, summary_length
            )

            lang_label, lang_code, gtts_code, _ = target_lang
            st.write(f"2️⃣ Translating into **{lang_label}**...")
            try:
                if lang_code == "hinglish":
                    final_summary, tts_text = convert_to_hinglish(eng_summary)
                    tts_lang = "hi"
                elif lang_code != "en":
                    final_summary = robust_translate(eng_summary, lang_code)
                    tts_lang = gtts_code
                    tts_text = final_summary
                else:
                    final_summary = eng_summary
                    tts_lang = "en"
                    tts_text = eng_summary
            except Exception:
                final_summary = eng_summary
                tts_lang = "en"
                tts_text = eng_summary

            st.write("3️⃣ Generating audio lesson, flashcards & practice quiz...")
            audio_data = None
            if tts_lang:
                audio_buffer = io.BytesIO()
                try:
                    tts = gTTS(text=tts_text, lang=tts_lang, slow=slow_audio)
                    tts.write_to_fp(audio_buffer)
                    audio_buffer.seek(0)
                    audio_data = audio_buffer.getvalue()
                except Exception:
                    audio_data = None

            flashcards, mcqs = generate_flashcards_and_mcqs(eng_summary, input_text)

            st.session_state.results = {
                "lang_label": lang_label,
                "final_summary": final_summary,
                "eng_summary": eng_summary,
                "audio_data": audio_data,
                "flashcards": flashcards,
                "mcqs": mcqs,
            }
            st.session_state.flashcard_idx = 0
            st.session_state.flashcard_flipped = False
            st.session_state.quiz_submitted = False
            st.session_state.quiz_answers = {}

            done_label = "🎄 Study Kit Ready!" if theme_choice == "🎄 Christmas" else "✅ Study Kit Ready!"
            status.update(label=done_label, state="complete", expanded=False)

with col_output:
    st.subheader("📖 2. Simplified Study Kit")
    if st.session_state.results:
        res = st.session_state.results
        tab1, tab2, tab3, tab4 = st.tabs(
            [
                f"🗣️ {res['lang_label']}",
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
            for pt in extract_key_takeaways(res["final_summary"]):
                st.markdown(f"- {pt}")

            if res["audio_data"]:
                st.markdown("### 🎧 Audio Lesson")
                st.audio(res["audio_data"], format="audio/mp3")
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
                else:
                    st.caption("Tip: Add `fpdf2` to requirements.txt to enable direct `.pdf` export.")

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
                for idx, q in enumerate(mcqs):
                    st.markdown(
                        f"<div class='quiz-card'><b>Q{idx + 1}:</b> {html.escape(q['question'])}</div>",
                        unsafe_allow_html=True,
                    )
                    choice = st.radio(
                        f"Select answer for Q{idx + 1}:",
                        options=q["options"],
                        key=f"mcq_choice_{idx}",
                        index=None,
                        label_visibility="collapsed",
                    )
                    st.session_state.quiz_answers[idx] = choice

                qcol1, qcol2 = st.columns(2)
                with qcol1:
                    if st.button("✅ Check My Score", type="primary", use_container_width=True):
                        st.session_state.quiz_submitted = True
                with qcol2:
                    if st.button("🔄 Reset Quiz", use_container_width=True):
                        st.session_state.quiz_submitted = False
                        st.session_state.quiz_answers = {}
                        for idx in range(len(mcqs)):
                            st.session_state.pop(f"mcq_choice_{idx}", None)
                        st.rerun()

                if st.session_state.quiz_submitted:
                    correct_count = 0
                    for idx, q in enumerate(mcqs):
                        picked = st.session_state.quiz_answers.get(idx)
                        if picked == q["answer"]:
                            correct_count += 1
                            st.success(f"**Q{idx + 1}: Correct!** ({q['answer']})")
                        else:
                            st.error(
                                f"**Q{idx + 1}: Incorrect.** You selected `{picked or 'None'}` — "
                                f"Correct answer: **{q['answer']}**"
                            )
                    pct = int((correct_count / len(mcqs)) * 100)
                    st.info(f"🏆 **Final Score: {correct_count} / {len(mcqs)} ({pct}%)**")
                    if pct == 100:
                        st.balloons()
            else:
                st.info("Please paste a slightly longer paragraph to generate a multiple-choice quiz.")
    else:
        st.info(
            "👈 Upload a PDF/Word file, pick a sample from the library, or paste your chapter on the left to get started!"
        )
