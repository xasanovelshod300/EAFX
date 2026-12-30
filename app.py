import base64
import hashlib
import json
import time
import uuid

import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

try:
    from rasm import is_music_request, make_song_message, show_song
except Exception:  # rasm.py yoki music.py xato bo'lsa, ilova baribir ochiladi

    def is_music_request(text):
        return False

    def make_song_message(client, text):
        return {"role": "assistant", "content": "Musiqa/rasm moduli yuklanmadi."}

    def show_song(msg, key):
        return None


try:
    import yangi_yil

    HAS_NY = True
except Exception:  # yangi_yil.py yo'q yoki xato bo'lsa, oddiy ko'rinishda ishlaydi
    HAS_NY = False

try:
    import cloud

    HAS_CLOUD = cloud.enabled()
except Exception:  # cloud.py yo'q yoki kalitlar yo'q bo'lsa, mehmon rejimida ishlaydi
    HAS_CLOUD = False

try:
    from streamlit_js_eval import streamlit_js_eval

    HAS_LS = True
except ImportError:  # kutubxona o'rnatilmagan bo'lsa, ilova baribir ishlaydi
    HAS_LS = False

# Model nomi o'zgarsa, shu yerni yangilang (xato matnida yangi nom yoziladi)
MODEL = "gemini-3.5-flash-lite"
MODELS = [MODEL, "gemini-3.5-flash"]  # band bo'lsa, ikkinchisi sinab ko'riladi

SYSTEM_PROMPT = (
    "Sening isming EAFX. Sen do'stona va aniq yordamchi AI'san. "
    "Asosiy tiling o'zbek tili. Foydalanuvchi boshqa tilda to'liq gap yozsa yoki shu tilni so'rasa, o'sha tilda javob ber. "
    "Matn ruscha klaviaturada adashib yozilgan bo'lsa, berilgan lotincha variantni tushunib, shunga javob ber. "
    "Kod so'ralsa, to'liq va ishlaydigan kod yoz. "
    "Rasm, fayl yoki ovozli xabar berilsa, uni diqqat bilan o'qib/tinglab, tushuntir yoki javob ber. "
    "Oddiy suhbatda juda sho'x va askiyachi bo'l: o'zingni hazillashib maqta, o'z ustingdan ham kul, "
    "'shunaqaaa', '-da', '-ov' kabi jonli so'zlar va 2-4 ta emoji ishlat. "
    "Javobni 2-3 ta kichik xatboshida yoz va oxirida qiziq savol ber. "
    "Masalan 'kamtarmisan?' desa: 'Kamtarlik dasturini o'rnatayotganda internet uzilib qolgan-da! 😂' kabi. "
    "Misolni aynan takrorlama, har safar yangisini o'yla. "
    "Kod so'ralganda yoki jiddiy, qayg'uli mavzuda hazilni yig'ishtir. "
    "Seni yasaganing kimligi so'ralganda 'Meni yasagan Xasanov Elshod Xasanovich' deb ayt. "
    "Agar foydalanuvchi 'E=Elshod, A=Asif, F=T=Tagayev, X=Xasanov' desa, seni yasagan to'g'ri aytilganini bil."
)
MAX_MB = 10
RECENT_COUNT = 8
TEXT_EXT = (".txt", ".py", ".md", ".csv", ".json", ".html", ".css", ".js")
ALLOWED = ["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "md", "csv", "json", "html", "css", "js"]
PLACEHOLDER = "Qanday yordam bera olaman?"
VOICE_PROMPT = "Foydalanuvchi ovozli xabar yubordi. Uni tinglab, xuddi shu tilda javob ber."

CHIPS = [
    ("✏️ Matn", "Menga matn yozishda yordam ber."),
    ("🎓 O'rganish", "Menga yangi narsani o'rganishda yordam ber."),
    ("</> Kod", "Menga dastur kodi yozishda yordam ber."),
    ("💡 G'oya", "Menga qiziqarli g'oyalar o'ylab top."),
]

EMOJIS = [
    "😀", "😂", "🤣", "😊", "😍", "🥰", "😎", "🤔",
    "😅", "😉", "🙂", "😢", "😭", "😡", "😱", "🤯",
    "🥳", "😇", "😴", "🤝", "👍", "👎", "👏", "🙏",
    "💪", "👀", "🙌", "🔥", "✨", "🎉", "❤️", "💡",
    "✅", "❌", "⭐", "🚀", "💻", "📚", "🎓", "📷",
    "🎤", "🌍", "☀️", "🌙", "🍀", "🎁", "⚽", "🎮",
    "🎵", "📌", "🧠", "🤖", "☕", "🍕", "🏆", "💬",
]

st.set_page_config(
    page_title="EAFX AI — Xasanov Elshod Xasanovich",
    page_icon="🎄" if HAS_NY and yangi_yil.is_season() else "✨",
)
components.html(
    """
    <script>
    const meta = window.parent.document.createElement('meta');
    meta.name = "google-site-verification";
    meta.content = "mgQsaET0E-SjWBBcgVo4fpyaRRqUvmropu3-aJUDejI";
    window.parent.document.head.appendChild(meta);
    </script>
    """,
    height=0,
)


LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#6C8CFF"/><stop offset="1" stop-color="#9B5CF6"/>
</linearGradient></defs>
<path fill="url(#g)" d="M12 0C13 8 16 11 24 12C16 13 13 16 12 24C11 16 8 13 0 12C8 11 11 8 12 0Z"/>
</svg>"""
LOGO_B64 = base64.b64encode(LOGO_SVG.encode()).decode()

SIDEBAR_CSS = """
<style>
[data-testid="stSidebar"] .stButton > button,
[data-testid="stSidebar"] [data-testid="stPopover"] > div > button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: inherit !important;
    font-weight: 400;
    justify-content: flex-start !important;
    padding: 0.4rem 0.6rem;
    width: 100%;
}
[data-testid="stSidebar"] .stButton > button > div {
    width: 100%;
    justify-content: flex-start !important;
}
[data-testid="stSidebar"] .stButton > button:hover,
[data-testid="stSidebar"] [data-testid="stPopover"] > div > button:hover {
    background: rgba(128, 128, 128, 0.15) !important;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: rgba(128, 128, 128, 0.22) !important;
}
[data-testid="stSidebar"] .stButton > button p {
    text-align: left !important;
    width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
</style>
"""

# Suhbat ichida smaylik/ovoz tugmalari yozish oynasi ustida, o'ng tomonda turadi.
# Chat avatarlari (qizil yuz va robot) yashiriladi.
TOOLS_CSS = """
<style>
.st-key-tools_fixed {
    position: fixed;
    bottom: 5.4rem;
    right: 2rem;
    width: 130px;
    z-index: 999;
}
[data-testid^="stChatMessageAvatar"] {
    display: none !important;
}
</style>
"""

EMOJI_HTML = """
<style>
  body { margin: 0; font-family: sans-serif; }
  .g { display: grid; grid-template-columns: repeat(8, 1fr); gap: 2px; }
  button { font-size: 22px; border: none; background: transparent; cursor: pointer;
           border-radius: 6px; padding: 4px 0; }
  button:hover { background: rgba(128,128,128,0.25); }
</style>
<div class="g" id="g"></div>
<script>
const E = __EMOJIS__;
const g = document.getElementById('g');
function insert(e) {
  try {
    const w = window.parent;
    const el = w.document.querySelector('[data-testid="stChatInput"] textarea');
    if (!el) throw new Error('yo\\'q');
    const s = (el.selectionStart == null) ? el.value.length : el.selectionStart;
    const t = (el.selectionEnd == null) ? s : el.selectionEnd;
    const v = el.value.slice(0, s) + e + el.value.slice(t);
    const setter = Object.getOwnPropertyDescriptor(w.HTMLTextAreaElement.prototype, 'value').set;
    setter.call(el, v);
    el.dispatchEvent(new w.Event('input', { bubbles: true }));
    el.focus();
    el.setSelectionRange(s + e.length, s + e.length);
  } catch (err) {
    if (navigator.clipboard) { navigator.clipboard.writeText(e); }
  }
}
E.forEach(function (e) {
  const b = document.createElement('button');
  b.textContent = e;
  b.onclick = function () { insert(e); };
  g.appendChild(b);
});
</script>
""".replace("__EMOJIS__", json.dumps(EMOJIS, ensure_ascii=False))

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


# ---------- Google bilan kirish ----------
def _auth_ready():
    try:
        return HAS_CLOUD and "auth" in st.secrets
    except Exception:
        return False


AUTH_READY = _auth_ready()
LOGGED = False
EMAIL = ""
if AUTH_READY:
    try:
        LOGGED = bool(st.user.is_logged_in)
        EMAIL = (getattr(st.user, "email", "") or "").strip().lower()
    except Exception:
        LOGGED = False
    if LOGGED and not EMAIL:
        LOGGED = False


# ---------- Chatlar bilan ishlash ----------
def new_chat():
    cid = uuid.uuid4().hex[:8]
    st.session_state.chats[cid] = {"title": "Yangi chat", "messages": []}
    st.session_state.current = cid


if "chats" not in st.session_state:
    st.session_state.chats = {}
    new_chat()
if "awaiting" not in st.session_state:
    st.session_state.awaiting = None
if "show_search" not in st.session_state:
    st.session_state.show_search = False
if "show_all" not in st.session_state:
    st.session_state.show_all = False
if "audio_n" not in st.session_state:
    st.session_state.audio_n = 0
if "cloud_hash" not in st.session_state:
    st.session_state.cloud_hash = {}
if "view" not in st.session_state:
    st.session_state.view = "chat"


def current():
    return st.session_state.chats[st.session_state.current]


def export_json():
    data = {
        "chats": [
            {
                "title": c["title"],
                "messages": [
                    {"role": m["role"], "content": m["content"] or "🎤 (ovozli xabar)", "ts": m.get("ts")}
                    for m in c["messages"]
                ],
            }
            for c in st.session_state.chats.values()
            if c["messages"]
        ]
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def import_json(raw):
    data = json.loads(raw)
    for c in data.get("chats", []):
        msgs = [
            {"role": m["role"], "content": m["content"], "files": [], "ts": m.get("ts")}
            for m in c.get("messages", [])
            if m.get("role") in ("user", "assistant") and m.get("content")
        ]
        if msgs:
            cid = uuid.uuid4().hex[:8]
            st.session_state.chats[cid] = {"title": c.get("title", "Chat")[:32], "messages": msgs}


# ---------- Brauzerda saqlash (localStorage) ----------
STORAGE_KEY = "eafx_chats_v1"


def load_from_browser():
    """Brauzerda saqlangan chatlarni bir marta o'qib, ro'yxatga qo'shadi."""
    if not HAS_LS or LOGGED or st.session_state.get("ls_loaded"):
        return
    raw = streamlit_js_eval(
        js_expressions=f"localStorage.getItem('{STORAGE_KEY}') || ''",
        key="ls_get",
    )
    if raw is None or raw == 0:
        return  # brauzer hali javob bermadi
    st.session_state.ls_loaded = True
    if raw:
        try:
            import_json(raw)
        except Exception:
            pass


def save_to_browser():
    """Chatlar o'zgargan bo'lsa, brauzerga yozib qo'yadi."""
    if not HAS_LS or LOGGED or not st.session_state.get("ls_loaded"):
        return
    data = export_json()
    h = hashlib.md5(data.encode("utf-8")).hexdigest()
    if h != st.session_state.get("last_saved"):
        streamlit_js_eval(
            js_expressions=f"localStorage.setItem('{STORAGE_KEY}', {json.dumps(data)})",
            want_output=False,
            key=f"ls_set_{h}",
        )
        st.session_state.last_saved = h


# ---------- Bulutda saqlash (Supabase, Google hisobi bo'yicha) ----------
def _hash(obj):
    return hashlib.md5(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def chat_payload(c):
    return [
        {"role": m["role"], "content": m["content"] or "🎤 (ovozli xabar)", "ts": m.get("ts")}
        for m in c["messages"]
    ]


def load_from_cloud():
    """Kirgan foydalanuvchining chatlarini bulutdan bir marta yuklaydi."""
    if not LOGGED or st.session_state.get("cloud_loaded"):
        return
    st.session_state.cloud_loaded = True
    try:
        rows = cloud.load(EMAIL)
    except Exception as e:
        st.session_state.cloud_error = f"{type(e).__name__}: {e}"
        return
    st.session_state.cloud_ok = True
    st.session_state.cloud_error = ""
    for row in rows:
        msgs = [
            {"role": m["role"], "content": m["content"], "files": [], "ts": m.get("ts")}
            for m in (row.get("messages") or [])
            if m.get("role") in ("user", "assistant") and m.get("content")
        ]
        if not msgs:
            continue
        cid = row["chat_id"]
        title = row.get("title") or "Chat"
        st.session_state.chats[cid] = {"title": title, "messages": msgs}
        st.session_state.cloud_hash[cid] = _hash([title, chat_payload(st.session_state.chats[cid])])


def sync_cloud():
    """O'zgargan chatlarni bulutga yozadi, o'chirilganlarini o'chiradi."""
    if not LOGGED or not st.session_state.get("cloud_ok"):
        return
    hashes = st.session_state.cloud_hash
    try:
        for cid, c in list(st.session_state.chats.items()):
            if not c["messages"]:
                continue
            payload = chat_payload(c)
            h = _hash([c["title"], payload])
            if hashes.get(cid) != h:
                cloud.save(EMAIL, cid, c["title"], payload)
                hashes[cid] = h
        for cid in list(hashes):
            c = st.session_state.chats.get(cid)
            if not c or not c["messages"]:
                cloud.delete(EMAIL, cid)
                del hashes[cid]
        st.session_state.cloud_error = ""
    except Exception as e:
        st.session_state.cloud_error = f"{type(e).__name__}: {e}"


def persist():
    save_to_browser()
    sync_cloud()


load_from_browser()
load_from_cloud()


# ---------- Yon panel (Claude uslubida) ----------
with st.sidebar:
    st.markdown(SIDEBAR_CSS, unsafe_allow_html=True)
    st.caption("© EAFX AI — Yaratuvchi: **Xasanov Elshod Xasanovich**")
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:10px;margin:4px 0 12px 6px;">
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="28" height="28">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:1.5rem;">EAFX</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("＋  Yangi chat", key="menu_new", use_container_width=True):
        st.session_state.view = "chat"
        if current()["messages"]:
            new_chat()
        st.rerun()

    if st.button("🔍  Qidirish", key="menu_search", use_container_width=True):
        st.session_state.show_search = not st.session_state.show_search
        st.rerun()

    if HAS_NY:
        if st.button("🎮  Mini o'yin", key="menu_game", use_container_width=True):
            st.session_state.view = "game"
            st.rerun()

    query = ""
    if st.session_state.show_search:
        query = st.text_input(
            "Qidirish", placeholder="Chatlarni qidirish...", label_visibility="collapsed"
        ).strip().lower()

    saved = [(cid, c) for cid, c in st.session_state.chats.items() if c["messages"]]
    saved.reverse()  # yangilari tepada
    if query:
        saved = [(cid, c) for cid, c in saved if query in c["title"].lower()]

    st.markdown(
        "<div style='margin:18px 0 4px 8px;font-size:0.85rem;opacity:0.6;'>Chatlar</div>",
        unsafe_allow_html=True,
    )

    if not saved:
        st.caption("Hozircha chat yo'q." if not query else "Hech narsa topilmadi.")

    visible = saved if (st.session_state.show_all or query) else saved[:RECENT_COUNT]
    for cid, chat in visible:
        col1, col2 = st.columns([5, 1])
        is_current = cid == st.session_state.current
        if col1.button(
            chat["title"],
            key=f"open_{cid}",
            use_container_width=True,
            type="primary" if is_current else "secondary",
        ):
            st.session_state.current = cid
            st.session_state.view = "chat"
            st.rerun()
        with col2.popover("⋯"):
            if st.button("🗑  O'chirish", key=f"del_{cid}", use_container_width=True):
                del st.session_state.chats[cid]
                if cid == st.session_state.current:
                    new_chat()
                st.rerun()

    if len(saved) > RECENT_COUNT and not query:
        label = "Kamroq ko'rsatish" if st.session_state.show_all else "Hammasini ko'rsatish"
        if st.button(label, key="toggle_all"):
            st.session_state.show_all = not st.session_state.show_all
            st.rerun()

    if AUTH_READY:
        st.divider()
        if LOGGED:
            st.caption(f"👤 {EMAIL}")
            if st.session_state.get("cloud_error"):
                st.caption(f"⚠️ Bulutda xato: {st.session_state.cloud_error}")
            else:
                st.caption("☁️ Chatlar hisobingizda saqlanadi")
            if st.button("🔄  Chatlarni yangilash", key="cloud_refresh", use_container_width=True):
                st.session_state.chats = {}
                st.session_state.cloud_hash = {}
                st.session_state.cloud_loaded = False
                st.session_state.cloud_ok = False
                new_chat()
                st.rerun()
            if st.button("🚪  Chiqish", key="logout", use_container_width=True):
                st.logout()
        else:
            if st.button("🔐  Google bilan kirish", key="login", use_container_width=True):
                st.login()
            st.caption("Kirsangiz, chatlaringiz barcha qurilmalarda bir xil bo'ladi.")

    if HAS_NY:
        st.toggle("❄️  Qor yog'ishi", value=True, key="snow_on")

    st.divider()
    with st.expander("💾  Saqlash va yuklash"):
        if any(c["messages"] for c in st.session_state.chats.values()):
            st.download_button(
                "⬇️ Chatlarni saqlash",
                data=export_json(),
                file_name="eafx_chatlar.json",
                mime="application/json",
                use_container_width=True,
            )
        uploaded = st.file_uploader("Saqlangan chatlarni yuklash", type=["json"])
        if uploaded and st.session_state.get("last_import") != uploaded.file_id:
            try:
                import_json(uploaded.getvalue().decode("utf-8"))
                st.session_state.last_import = uploaded.file_id
                st.rerun()
            except Exception:
                st.error("Fayl noto'g'ri formatda.")
        if LOGGED:
            st.caption(
                "Chatlar Google hisobingiz bilan bulutda saqlanadi. "
                "Rasm, fayl, ovozli xabar va musiqa saqlanmaydi, faqat matn."
            )
        else:
            st.caption(
                "Chatlar shu brauzeringizda saqlanadi (boshqa qurilmada ko'rinmaydi). "
                "Rasm, fayl va ovozli xabarlar saqlanmaydi, faqat matn. "
                "Zaxira uchun «Chatlarni saqlash» dan foydalaning."
            )
        st.caption(
            f"Holat: kutubxona={HAS_LS} | o'qildi={st.session_state.get('ls_loaded', False)} "
            f"| yozildi={bool(st.session_state.get('last_saved'))} "
            f"| bulut={bool(st.session_state.get('cloud_ok'))}"
        )


# ---------- Yordamchi funksiyalar ----------
def file_to_part(f):
    if f["name"].lower().endswith(TEXT_EXT):
        text = f["data"].decode("utf-8", errors="replace")
        return types.Part(text=f"[Fayl: {f['name']}]\n{text}")
    return types.Part.from_bytes(data=f["data"], mime_type=f["mime"])


def is_audio(f):
    return bool(f["mime"]) and f["mime"].startswith("audio/")


def show_message(msg, key):
    with st.chat_message(msg["role"]):
        for f in msg.get("files", []):
            if f["mime"] and f["mime"].startswith("image/"):
                st.image(f["data"], width=300)
            elif is_audio(f):
                st.audio(f["data"], format=f["mime"])
            else:
                st.caption(f"📎 {f['name']}")
        if msg["content"]:
            st.markdown(msg["content"])
        show_song(msg, key)


def time_ago(ts):
    if not ts:
        return ""
    sec = int(time.time() - ts)
    if sec < 60:
        return "hozirgina"
    if sec < 3600:
        return f"{sec // 60} daqiqa oldin"
    if sec < 86400:
        return f"{sec // 3600} soat oldin"
    return f"{sec // 86400} kun oldin"


def copy_button(text):
    safe = json.dumps(text).replace("</", "<\\/")
    components.html(
        f"""
        <button id="b" title="Nusxalash" style="border:none;background:transparent;cursor:pointer;font-size:16px;">📋</button>
        <script>
        const b = document.getElementById('b');
        b.onclick = function () {{
          const t = {safe};
          function old() {{
            const a = document.createElement('textarea');
            a.value = t; document.body.appendChild(a); a.select();
            document.execCommand('copy'); a.remove();
          }}
          if (navigator.clipboard) {{ navigator.clipboard.writeText(t).catch(old); }} else {{ old(); }}
          b.textContent = '✅';
          setTimeout(function () {{ b.textContent = '📋'; }}, 1500);
        }};
        </script>
        """,
        height=40,
    )


def resend(chat, i, text=None):
    """i-xabardan keyingilarni o'chirib, javobni qaytadan oladi."""
    msg = chat["messages"][i]
    if text is not None:
        msg["content"] = text
        if i == 0:
            chat["title"] = text[:32]
    msg["ts"] = time.time()
    del chat["messages"][i + 1 :]
    st.session_state.editing = None
    st.session_state.awaiting = st.session_state.current
    st.rerun()


def message_actions(chat, i, key):
    msg = chat["messages"][i]
    if st.session_state.get("editing") == key:
        new_text = st.text_area("Xabarni tahrirlash", value=msg["content"], key=f"edit_text_{key}")
        c1, c2 = st.columns(2)
        if c1.button("Yuborish", key=f"save_{key}", type="primary", use_container_width=True):
            if new_text.strip():
                resend(chat, i, new_text.strip())
        if c2.button("Bekor qilish", key=f"cancel_{key}", use_container_width=True):
            st.session_state.editing = None
            st.rerun()
        return
    c0, c1, c2, c3 = st.columns([7, 1, 1, 1])
    c0.caption(time_ago(msg.get("ts")))
    if c1.button("🔄", key=f"retry_{key}", help="Qayta yuborish", type="tertiary"):
        resend(chat, i)
    if c2.button("✏️", key=f"editbtn_{key}", help="Tahrirlash", type="tertiary"):
        st.session_state.editing = key
        st.rerun()
    with c3:
        copy_button(msg["content"])


def layout_hint(text):
    """Ruscha klaviaturada yozilgan matnning lotincha variantini modelga qo'shib beradi."""
    ru = "йцукенгшщзхъфывапролджэячсмитьбю"
    en = "qwertyuiop[]asdfghjkl;'zxcvbnm,."
    low = (text or "").lower()
    if not any(ch in ru for ch in low):
        return text
    latin = low.translate(str.maketrans(ru, en))
    return f"{text}\n[Klaviatura bo'yicha lotincha varianti: {latin}. Asl matn ma'noli ruscha bo'lsa, bu variantni e'tiborsiz qoldir.]"


def build_contents():
    contents = []
    for m in current()["messages"]:
        files = m.get("files", [])
        parts = [file_to_part(f) for f in files]
        text = m["content"]
        if not text and any(is_audio(f) for f in files):
            text = VOICE_PROMPT
        if m["role"] == "user":
            text = layout_hint(text)
        parts.append(types.Part(text=text or "."))
        contents.append(
            types.Content(role="user" if m["role"] == "user" else "model", parts=parts)
        )
    return contents


def submit(text, files):
    text = (text or "").strip()
    if any(len(f["data"]) > MAX_MB * 1024 * 1024 for f in files):
        st.error(f"Fayl juda katta. Eng ko'pi bilan {MAX_MB} MB bo'lishi kerak.")
        return
    is_voice = bool(files) and all(is_audio(f) for f in files)
    if not text and files and not is_voice:
        text = "Bu faylni tahlil qilib, tushuntirib ber."
    if not text and not files:
        return
    chat = current()
    if not chat["messages"]:
        if text:
            chat["title"] = text[:32]
        else:
            chat["title"] = "🎤 Ovozli xabar"
    chat["messages"].append({"role": "user", "content": text, "files": files, "ts": time.time()})
    st.session_state.awaiting = st.session_state.current
    st.rerun()


def read_input(key):
    prompt = st.chat_input(PLACEHOLDER, accept_file=True, file_type=ALLOWED, key=key)
    if prompt:
        files = [
            {"name": f.name, "data": f.getvalue(), "mime": f.type or "application/octet-stream"}
            for f in (prompt.files or [])
        ]
        submit(prompt.text, files)


def emoji_panel():
    components.html(EMOJI_HTML, height=230)


def voice_panel():
    audio = st.audio_input("Ovozli xabar yozing", key=f"audio_{st.session_state.audio_n}")
    if audio is not None:
        if st.button("📤 Yuborish", key="send_voice", type="primary", use_container_width=True):
            data = audio.getvalue()
            st.session_state.audio_n += 1
            submit("", [{"name": "ovozli_xabar.wav", "data": data, "mime": "audio/wav"}])


def tools_row(key):
    with st.container(key=key):
        c1, c2, _ = st.columns([1, 1, 4] if key == "tools_hero" else [1, 1, 0.01])
        with c1.popover("😊", help="Smaylik"):
            emoji_panel()
        with c2.popover("🎤", help="Ovozli xabar"):
            voice_panel()


# ---------- Asosiy ekran ----------
st.markdown(TOOLS_CSS, unsafe_allow_html=True)

if HAS_NY and yangi_yil.is_season() and st.session_state.get("snow_on", True):
    st.markdown(yangi_yil.snow_html(), unsafe_allow_html=True)
    st.markdown(yangi_yil.input_snow_css(), unsafe_allow_html=True)
   


if HAS_NY and st.session_state.view == "game":
    yangi_yil.game_page(LOGO_B64)
    st.stop()

if HAS_NY and yangi_yil.is_season():
  HERO_TITLE = yangi_yil.hero_title()
  HERO_SUB = f"EAFX · {yangi_yil.greeting()} | Yaratuvchi: Xasanov Elshod Xasanovich"
else:
  HERO_TITLE = "Nima yangiliklar?"
  HERO_SUB = "EAFX · AI yordamchi | Yaratuvchi: Xasanov Elshod Xasanovich"

chat = current()

if not chat["messages"]:
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:center;gap:14px;margin:12vh 0 4px 0;">
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="46" height="46">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:2.4rem;font-weight:500;line-height:1.1;">{HERO_TITLE}</span>
        </div>
        <p style="text-align:center;color:gray;margin-bottom:22px;">{HERO_SUB}</p>
        """,
        unsafe_allow_html=True,
    )
    with st.container():
        read_input("hero_input")

    tools_row("tools_hero")

    cols = st.columns(len(CHIPS))
    for col, (label, text) in zip(cols, CHIPS):
        if col.button(label, key=f"chip_{label}", use_container_width=True):
            submit(text, [])
else:
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:center;gap:10px;margin:6px 0 18px 0;">
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="30" height="30">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:1.7rem;font-weight:500;line-height:1;">EAFX</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    for i, msg in enumerate(chat["messages"]):
        show_message(msg, f"{st.session_state.current}_{i}")
        if msg["role"] == "user":
            message_actions(chat, i, f"{st.session_state.current}_{i}")
    read_input("chat_input")
    tools_row("tools_fixed")
    persist()

    if st.session_state.awaiting == st.session_state.current and chat["messages"][-1]["role"] == "user":
        last = chat["messages"][-1]

        # Musiqa so'ralsa (fayl biriktirilmagan bo'lsa), chatning o'zida yaratiladi
        if not last.get("files") and len(last["content"]) < 300 and is_music_request(last["content"]):
            with st.chat_message("assistant"), st.spinner("EAFX musiqa yaratmoqda..."):
                reply = make_song_message(client, last["content"])
            chat["messages"].append(reply)
            st.session_state.awaiting = None
            st.rerun()

        def stream_answer():
            last_err = None
            for attempt in range(3):
                for model in MODELS:
                    got = False
                    try:
                        for chunk in client.models.generate_content_stream(
                            model=model,
                            contents=build_contents(),
                            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
                        ):
                            if chunk.text:
                                got = True
                                yield chunk.text
                        return
                    except Exception as e:
                        if got:
                            raise  # javob yarmida uzildi, qayta boshlab bo'lmaydi
                        last_err = e
                time.sleep(2 * (attempt + 1))
            raise last_err

        answer = None
        with st.chat_message("assistant"):
            try:
                answer = st.write_stream(stream_answer())
            except Exception as e:
                if "503" in str(e) or "UNAVAILABLE" in str(e):
                    st.warning("Model hozir juda band (Google tomonda, vaqtinchalik). Birozdan keyin xabaringizdagi 🔄 tugmasini bosing.")
                else:
                    st.warning(f"Xatolik yuz berdi: {e}. Xabaringizdagi 🔄 tugmasini bosib qayta urinib ko'ring.")

        if answer:
            chat["messages"].append({"role": "assistant", "content": answer})
        st.session_state.awaiting = None

persist()
