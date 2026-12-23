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

try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate

    HAS_INDIC = True
except ImportError:
    HAS_INDIC = False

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

st.set_page_config(
    page_title="Native Study Assistant — Holiday Edition",
    page_icon="🎄",
    layout="wide",
)

if "input_text" not in st.session_state:
    st.session_state.input_text = ""
if "results" not in st.session_state:
    st.session_state.results = None


def inject_christmas_theme(enable_animations: bool = True):
    """Apply a festive Christmas theme with poinsettia flowers, garlands, and falling snow."""
    snowflakes_html = ""
    if enable_animations:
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

    st.markdown(
        f"""
        <style>
        /* Festive Winter Background */
        .stApp {{
            background: linear-gradient(160deg, #f0fdf4 0%, #fef2f2 48%, #fffbeb 100%);
            background-attachment: fixed;
        }}

        /* Festive Sidebar */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #14532d 0%, #166534 55%, #1e3a2f 100%);
            border-right: 3px solid #d97706;
        }}
        section[data-testid="stSidebar"] * {{
            color: #f8fafc !important;
        }}
        section[data-testid="stSidebar"] input,
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div {{
            background-color: #ffffff !important;
            color: #1e293b !important;
            border-radius: 8px !important;
            border: 1px solid #fbbf24 !important;
        }}
        section[data-testid="stSidebar"] div[data-baseweb="select"] span,
        section[data-testid="stSidebar"] div[data-baseweb="select"] input,
        section[data-testid="stSidebar"] div[data-baseweb="select"] svg {{
            color: #1e293b !important;
            fill: #1e293b !important;
        }}

        /* Holiday Garland Banner */
        .xmas-banner {{
            background: linear-gradient(120deg, #991b1b 0%, #b91c1c 45%, #166534 100%);
            color: #ffffff;
            padding: 20px 26px;
            border-radius: 16px;
            border: 2px solid #f59e0b;
            box-shadow: 0 8px 24px rgba(153, 27, 27, 0.18);
            margin-bottom: 18px;
            position: relative;
            overflow: hidden;
        }}
        .xmas-banner h1 {{
            margin: 0 0 6px 0;
            font-size: 2rem;
            color: #ffffff !important;
            letter-spacing: 0.3px;
        }}
        .xmas-banner p {{
            margin: 0;
            font-size: 1.02rem;
            color: #fef3c7 !important;
        }}
        .xmas-garland {{
            font-size: 1.25rem;
            letter-spacing: 6px;
            margin-bottom: 8px;
            opacity: 0.95;
        }}

        /* Summary & Quiz Cards */
        .summary-box {{
            background-color: rgba(255, 255, 255, 0.95);
            padding: 20px;
            border-radius: 12px;
            border-left: 5px solid #b91c1c;
            border-top: 1px solid #fde68a;
            border-right: 1px solid #e2e8f0;
            border-bottom: 1px solid #e2e8f0;
            box-shadow: 0 4px 12px rgba(20, 83, 45, 0.08);
            margin-bottom: 14px;
            line-height: 1.65;
            color: #1e293b;
        }}
        .quiz-card {{
            background-color: rgba(255, 255, 255, 0.94);
            padding: 15px 18px;
            border-radius: 10px;
            margin-bottom: 10px;
            border: 1px solid #bbf7d0;
            border-left: 4px solid #15803d;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
            color: #1e293b;
        }}

        /* Festive Primary Button */
        div.stButton > button[kind="primary"] {{
            background: linear-gradient(90deg, #b91c1c 0%, #dc2626 50%, #15803d 100%) !important;
            color: #ffffff !important;
            border: 1px solid #fbbf24 !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            box-shadow: 0 4px 12px rgba(185, 28, 28, 0.25) !important;
        }}
        div.stButton > button[kind="primary"]:hover {{
            filter: brightness(1.06);
            transform: translateY(-1px);
        }}

        /* Falling Snow & Christmas Flowers Layer */
        .xmas-snow-layer {{
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            pointer-events: none;
            z-index: 9999;
            overflow: hidden;
        }}
        .xmas-flake {{
            position: fixed;
            top: -10%;
            user-select: none;
            opacity: 0.85;
            animation-name: xmas-fall, xmas-sway;
            animation-timing-function: linear, ease-in-out;
            animation-iteration-count: infinite, infinite;
            text-shadow: 0 0 6px rgba(255, 255, 255, 0.9);
        }}
        @keyframes xmas-fall {{
            0% {{ top: -10%; opacity: 0.9; }}
            85% {{ opacity: 0.85; }}
            100% {{ top: 105%; opacity: 0.15; }}
        }}
        @keyframes xmas-sway {{
            0%, 100% {{ transform: translateX(0px) rotate(0deg); }}
            50% {{ transform: translateX(26px) rotate(18deg); }}
        }}
        </style>
        {snowflakes_html}
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner="Loading AI summarization model...")
def load_model():
    model_name = "t5-small"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    return tokenizer, model


tokenizer, model = load_model()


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


def summarize_long_text(text, summary_length="Medium"):
    words = text.split()
    chunks = [" ".join(words[i : i + 280]) for i in range(0, len(words), 280)]
    summaries = []
    length_map = {"Short": (20, 60), "Medium": (35, 110), "Detailed": (60, 160)}
    min_l, max_l = length_map.get(summary_length, (35, 110))

    for chunk in chunks:
        inputs = tokenizer(
            "summarize: " + chunk,
            return_tensors="pt",
            max_length=512,
            truncation=True,
        )
        ids = model.generate(
            inputs["input_ids"],
            max_length=max_l,
            min_length=min_l,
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


def generate_quiz_questions(english_summary):
    sentences = [s.strip() for s in english_summary.split(".") if len(s.strip()) > 25]
    quizzes = []
    for sent in sentences[:3]:
        words = re.findall(r"\b[A-Za-z]{6,}\b", sent)
        if words:
            target_word = random.choice(words)
            blank_sent = re.sub(rf"\b{target_word}\b", "_______", sent, count=1)
            quizzes.append({"question": blank_sent + ".", "answer": target_word})
    return quizzes


def extract_key_takeaways(text):
    parts = re.split(r"[.।。۔!?]+", text)
    return [p.strip() for p in parts if len(p.strip()) > 5]


# Sidebar controls
with st.sidebar:
    st.header("🎄 Study Settings")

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

    summary_length = st.select_slider(
        "📏 Summary Detail Level:",
        options=["Short", "Medium", "Detailed"],
        value="Medium",
    )
    slow_audio = st.checkbox("🐢 Slow Audio Speed", value=False)
    enable_festive_fx = st.checkbox(
        "❄️ Falling Snow & Holiday Flowers",
        value=True,
    )

    st.markdown("---")
    st.caption("🎁 Happy Holidays! Study smarter in any language.")

# Apply Christmas styling and snowfall
inject_christmas_theme(enable_animations=enable_festive_fx)

# Festive Header Banner
st.markdown(
    """
    <div class="xmas-banner">
        <div class="xmas-garland">🎄 🌺 ❄️ 🎁 ⭐ 🔔 🌸 ❄️ 🎄</div>
        <h1>🎓 Native Study Assistant</h1>
        <p>Paste complex English chapters or study notes to get a <b>simplified summary, audio lesson, and practice quiz</b> in 80+ languages.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

SAMPLE_TEXT = (
    "Photosynthesis is the biological process by which green plants, algae, and certain bacteria "
    "transform light energy from the sun into chemical energy. During this process, plants capture "
    "sunlight using chlorophyll present in their leaves. They absorb water from the soil through "
    "their roots and take in carbon dioxide from the air through tiny pores called stomata. "
    "Using solar energy, plants convert water and carbon dioxide into glucose, which serves as "
    "food for the plant to grow, and release oxygen back into the atmosphere as a byproduct. "
    "This oxygen is essential for the survival of almost all living organisms on Earth."
)

col_input, col_output = st.columns([1.05, 1], gap="large")

with col_input:
    st.subheader("🎁 1. Study Material")
    b1, b2 = st.columns(2)
    with b1:
        if st.button("✨ Load Sample Science Note", use_container_width=True):
            st.session_state.input_text = SAMPLE_TEXT
    with b2:
        if st.button("🗑️ Clear Text", use_container_width=True):
            st.session_state.input_text = ""
            st.session_state.results = None

    input_text = st.text_area(
        "Paste your lesson or study notes here:",
        value=st.session_state.input_text,
        height=250,
    )
    st.session_state.input_text = input_text
    word_count = len(input_text.split()) if input_text.strip() else 0
    st.caption(f"📊 Word Count: **{word_count} words**")
    process_btn = st.button(
        "🚀 Summarize, Translate & Create Audio",
        type="primary",
        use_container_width=True,
    )

if process_btn:
    if not input_text.strip() or word_count < 15:
        st.warning("⚠️ Please paste a paragraph with at least 15 words to generate a summary.")
    else:
        with st.status(
            "🎅 AI is processing your notes into simpler forms...", expanded=True
        ) as status:
            st.write("1️⃣ Summarizing your notes into a simpler form...")
            eng_summary = summarize_long_text(input_text, summary_length)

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

            st.write("3️⃣ Generating audio lesson & practice quiz...")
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

            st.session_state.results = {
                "lang_label": lang_label,
                "final_summary": final_summary,
                "eng_summary": eng_summary,
                "audio_data": audio_data,
                "quizzes": generate_quiz_questions(eng_summary),
            }
            status.update(label="🎄 Study Kit Ready!", state="complete", expanded=False)

with col_output:
    st.subheader("📖 2. Simplified Study Kit")
    if st.session_state.results:
        res = st.session_state.results
        tab1, tab2, tab3 = st.tabs(
            [f"🗣️ {res['lang_label']}", "🇬🇧 English Summary", "📝 Practice Quiz"]
        )

        with tab1:
            st.markdown(
                f"<div class='summary-box'>{res['final_summary']}</div>",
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
                    "but your translated summary and practice quiz are ready."
                )
            d1, d2 = st.columns(2)
            with d1:
                st.download_button(
                    "📄 Download Notes (.txt)",
                    data=res["final_summary"],
                    file_name="notes.txt",
                    use_container_width=True,
                )
            with d2:
                if res["audio_data"]:
                    st.download_button(
                        "🎵 Download Audio (.mp3)",
                        data=res["audio_data"],
                        file_name="audio.mp3",
                        mime="audio/mp3",
                        use_container_width=True,
                    )
        with tab2:
            st.markdown(
                f"<div class='summary-box'>{res['eng_summary']}</div>",
                unsafe_allow_html=True,
            )
        with tab3:
            if res["quizzes"]:
                for idx, q in enumerate(res["quizzes"], 1):
                    st.markdown(
                        f"<div class='quiz-card'><b>Q{idx}:</b> {q['question']}</div>",
                        unsafe_allow_html=True,
                    )
                    with st.expander(f"👀 Show Answer {idx}"):
                        st.success(f"**Correct Answer:** {q['answer']}")
            else:
                st.info(
                    "Please paste a slightly longer paragraph to generate practice quiz questions."
                )
    else:
        st.info(
            "👈 Paste your chapter on the left or click **'Load Sample Science Note'** to try it out!"
        )
