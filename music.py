import io
import json
import re
import time
import wave

import numpy as np
import streamlit as st
from google.genai import types

SR = 22050
# Avval kuchliroq model, bo'lmasa ikkinchisi sinab ko'riladi
MUSIC_MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite"]

STYLES = {
    "Xotirjam": "xotirjam, sekin, yumshoq pianino va pad",
    "Quvnoq": "quvnoq, tez, ko'tarinki kayfiyat",
    "Dramatik": "dramatik, kuchli, kinematografik",
    "Lo-fi": "lo-fi, sokin, orqa fon uchun, yengil baraban",
    "Elektron": "elektron, raqs ritmi, sintezator va kuchli bas",
    "Sirli": "sirli, qorong'u, sekin rivojlanadigan",
    "Rok / Metal": "tez, kuchli, buzilgan elektr gitara (guitar) riflari, bas, qo'sh pedalli baraban",
}
LENGTHS = {"Qisqa (8 takt)": 8, "O'rta (16 takt)": 16, "Uzun (24 takt)": 24}

MUSIC_SYSTEM = """Sen professional bastakorsan. Foydalanuvchi tavsifi asosida musiqa asarini NOTALAR bilan yozasan.
Faqat bitta JSON obyekt qaytar, boshqa hech narsa yozma.

JSON tuzilishi:
{
  "title": "asar nomi",
  "bpm": 100,
  "lyrics": "qo'shiq matni yoki bo'sh satr",
  "tracks": [
    {"instrument": "piano", "notes": [[60, 0, 1, 0.8], [64, 1, 1, 0.7]]}
  ],
  "drums": {"kick": [0, 2], "snare": [1, 3], "hat": [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5]}
}

Qoidalar:
- notes elementi: [midi_raqami, boshlanish_beat, davomiylik_beat, kuch(0..1)].
- Musiqa 4/4 o'lchovda, jami __TOTAL__ beat (har takt 4 beat). boshlanish_beat 0 dan __TOTAL__ gacha.
- midi_raqami 36 dan 96 gacha. Bitta tonallikda qol (masalan C major yoki A minor).
- instrument faqat shulardan biri: piano, synth, bell, bass, pad, guitar (buzilgan elektr gitara, rok va metal uchun).
- Kamida 3 ta trek: melodiya (piano, synth yoki bell), akkordlar (pad), bas (bass). Melodiya takrorlanadigan motivga ega bo'lsin, rivojlansin va oxirida yakunlansin.
- Har trekda ko'pi bilan 120 nota.
- drums: bitta takt ichidagi beat joylari (0 dan 3.99 gacha), barcha taktlarda takrorlanadi. Barabansiz uslub bo'lsa, drums ni {} qilib qoldir.
- lyrics: faqat so'ralganda o'zbek tilida 4-8 qatorli qisqa matn, aks holda bo'sh satr."""

# Cholg'u tovushi: garmonikalar, hujum (s), so'nish tezligi, qo'yib yuborish (s), balandlik
INSTR = {
    "piano": dict(h=[1.0, 0.5, 0.25, 0.12], a=0.005, k=2.2, r=0.25, g=1.0),
    "synth": dict(h=[1.0, 0.0, 0.33, 0.0, 0.2, 0.0, 0.14], a=0.01, k=0.5, r=0.15, g=0.8),
    "bell": dict(h=[1.0, 0.0, 0.0, 0.6, 0.0, 0.0, 0.0, 0.3], a=0.002, k=2.8, r=0.4, g=0.8),
    "bass": dict(h=[1.0, 0.4, 0.15], a=0.005, k=1.2, r=0.1, g=1.1),
    "pad": dict(h=[1.0, 0.3, 0.2], a=0.25, k=0.1, r=0.5, g=0.5),
    "guitar": dict(
        h=[1.0, 0.5, 0.33, 0.25, 0.2, 0.16, 0.14, 0.12], a=0.004, k=0.8, r=0.1, g=0.7, d=4.0
    ),
}


def _clean_json(text):
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model JSON qaytarmadi.")
    return json.loads(text[start : end + 1])


def sanitize(data, bars):
    total = bars * 4
    bpm = float(np.clip(float(data.get("bpm", 100)), 50, 180))
    tracks = []
    for tr in (data.get("tracks") or [])[:5]:
        ins = tr.get("instrument", "piano")
        if ins not in INSTR:
            ins = "piano"
        notes = []
        for n in (tr.get("notes") or [])[:160]:
            try:
                midi, st_b, dur, vel = n[0], n[1], n[2], n[3] if len(n) > 3 else 0.7
                midi = int(np.clip(int(midi), 21, 108))
                st_b = float(st_b)
                dur = float(np.clip(float(dur), 0.05, 16))
                vel = float(np.clip(float(vel), 0.05, 1.0))
                if 0 <= st_b < total:
                    notes.append((midi, st_b, dur, vel))
            except (TypeError, ValueError, IndexError):
                continue
        if notes:
            tracks.append((ins, notes))
    if not tracks:
        raise ValueError("Notalar topilmadi.")
    drums = {}
    for name in ("kick", "snare", "hat"):
        hits = []
        for b in (data.get("drums") or {}).get(name, []) or []:
            try:
                b = float(b)
                if 0 <= b < 4:
                    hits.append(b)
            except (TypeError, ValueError):
                continue
        if hits:
            drums[name] = hits[:32]
    return {
        "title": str(data.get("title") or "Nomsiz asar")[:60],
        "bpm": bpm,
        "lyrics": str(data.get("lyrics") or "").strip(),
        "tracks": tracks,
        "drums": drums,
        "bars": bars,
    }


def _note(freq, dur, ins, vel):
    p = INSTR[ins]
    n = int((dur + p["r"]) * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for i, amp in enumerate(p["h"]):
        f = freq * (i + 1)
        if amp > 0 and f < SR / 2:
            sig += amp * np.sin(2 * np.pi * f * t)
    env = np.minimum(1.0, t / p["a"]) * np.exp(-p["k"] * t)
    rel = np.ones(n)
    late = t > dur
    rel[late] = np.clip(1 - (t[late] - dur) / p["r"], 0, 1)
    if p.get("d"):
        sig = np.tanh(sig * p["d"])
    return sig * env * rel * vel * p["g"] * 0.25


def _drum(kind, rng):
    if kind == "kick":
        t = np.arange(int(0.25 * SR)) / SR
        f = 45 + 75 * np.exp(-t * 30)
        phase = 2 * np.pi * np.cumsum(f) / SR
        return np.sin(phase) * np.exp(-t * 14) * 0.9
    if kind == "snare":
        t = np.arange(int(0.2 * SR)) / SR
        noise = rng.standard_normal(len(t))
        return (noise * np.exp(-t * 20) * 0.35) + (np.sin(2 * np.pi * 180 * t) * np.exp(-t * 25) * 0.3)
    t = np.arange(int(0.06 * SR)) / SR
    noise = np.diff(rng.standard_normal(len(t) + 1))
    return noise * np.exp(-t * 60) * 0.25


def render_wav(song):
    bpm, bars = song["bpm"], song["bars"]
    spb = 60.0 / bpm
    total_beats = bars * 4
    length = int((total_beats * spb + 2.0) * SR)
    mix = np.zeros(length)

    def add(sig, start_s):
        s = int(start_s * SR)
        if s >= length:
            return
        e = min(length, s + len(sig))
        mix[s:e] += sig[: e - s]

    for ins, notes in song["tracks"]:
        for midi, st_b, dur, vel in notes:
            freq = 440.0 * 2 ** ((midi - 69) / 12)
            add(_note(freq, dur * spb, ins, vel), st_b * spb)

    rng = np.random.default_rng(7)
    cache = {k: _drum(k, rng) for k in song["drums"]}
    for bar in range(bars):
        for kind, hits in song["drums"].items():
            for b in hits:
                add(cache[kind], (bar * 4 + b) * spb)

    peak = float(np.max(np.abs(mix))) or 1.0
        mix = np.tanh(mix / peak * 3.0)  # balandroq va zichroq ovoz
    mix = mix / np.max(np.abs(mix)) * 0.98
    fade = int(0.5 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    pcm = (mix * 32767).astype(np.int16)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return buf.getvalue(), length / SR


def compose(client, prompt, style, bars, want_lyrics):
    system = MUSIC_SYSTEM.replace("__TOTAL__", str(bars * 4))
    user = (
        f"Tavsif: {prompt}\n"
        f"Uslub: {style} ({STYLES[style]})\n"
        f"Takt soni: {bars}\n"
        f"Qo'shiq matni: {'kerak' if want_lyrics else 'kerak emas, lyrics ni bo`sh qoldir'}"
    )
    last_err = None
    for attempt in range(3):  # 3 marta urinadi
        for model in MUSIC_MODELS:
            try:
                resp = client.models.generate_content(
                    model=model,
                    contents=user,
                    config=types.GenerateContentConfig(
                        system_instruction=system,
                        response_mime_type="application/json",
                        temperature=1.0,
                    ),
                )
                return sanitize(_clean_json(resp.text), bars)
            except Exception as e:  # keyingi modelni sinab ko'ramiz
                last_err = e
        if attempt < 2:
            time.sleep(5 * (attempt + 1))  # 5, keyin 10 soniya kutadi
    raise last_err


def music_page(client, logo_b64):
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:center;gap:12px;margin:10px 0 4px 0;">
            <img src="data:image/svg+xml;base64,{logo_b64}" width="38" height="38">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:2rem;font-weight:500;">Musiqa yaratish</span>
        </div>
        <p style="text-align:center;color:gray;margin-bottom:18px;">
            EAFX nota yozadi, ilova uni ovozga aylantiradi
        </p>
        """,
        unsafe_allow_html=True,
    )

    if "songs" not in st.session_state:
        st.session_state.songs = []

    prompt = st.text_area(
        "Qanday musiqa kerak?",
        placeholder="Masalan: yomg'irli kechada xotirjam pianino melodiyasi",
        height=100,
        key="music_prompt",
    )
    c1, c2, c3 = st.columns(3)
    style = c1.selectbox("Uslub", list(STYLES.keys()))
    length_label = c2.selectbox("Uzunlik", list(LENGTHS.keys()), index=1)
    want_lyrics = c3.checkbox("Qo'shiq matni ham yozilsin", value=False)

    if st.button("🎵  Yaratish", type="primary", use_container_width=True):
        if not prompt.strip():
            st.warning("Avval qanday musiqa kerakligini yozing.")
        else:
            with st.spinner("EAFX nota yozmoqda va ovozga aylantirmoqda..."):
                try:
                    song = compose(client, prompt.strip(), style, LENGTHS[length_label], want_lyrics)
                    audio, secs = render_wav(song)
                    st.session_state.songs.insert(
                        0, {"title": song["title"], "audio": audio, "secs": secs, "lyrics": song["lyrics"]}
                    )
                except Exception as e:
                    st.error(f"Musiqa yaratib bo'lmadi: {e}")

    for i, s in enumerate(st.session_state.songs):
        st.divider()
        st.subheader(f"🎵 {s['title']}")
        st.caption(f"Davomiyligi: taxminan {int(s['secs'])} soniya")
        st.audio(s["audio"], format="audio/wav")
        st.download_button(
            "⬇️ Yuklab olish (WAV)",
            data=s["audio"],
            file_name=f"eafx_musiqa_{len(st.session_state.songs) - i}.wav",
            mime="audio/wav",
            key=f"dl_song_{i}",
        )
        if s["lyrics"]:
            with st.expander("Qo'shiq matni"):
                st.text(s["lyrics"])

    if st.session_state.songs:
        st.caption("Musiqalar faqat shu sessiyada turadi. Yo'qotmaslik uchun yuklab oling.")


def _norm(text):
    return (text or "").lower().replace("’", "'").replace("ʻ", "'").replace("‘", "'").replace("`", "'")


def is_music_request(text):
    """'musiqa yarat', 'kuy yozib ber' kabi so'rovlarni aniqlaydi."""
    low = _norm(text)
    thing = re.search(r"\b(musiqa\w*|melodiya\w*|kuy(i|ni)?\b|ohang\w*|qo'?shi(q|g')\w*|music|song)", low)
    action = re.search(r"\b(yarat|yasa|yoz|chal|tuz|bastala|create|make|generate)\w*", low)
    # "qo'shiq matni yoz" - faqat matn so'ralgan, oddiy chat javob bersin
    only_text = "matn" in low and not re.search(r"musiqa|melodiya|\bkuy", low)
    return bool(thing and action and not only_text)


def _pick_style(low):
    keys = {
        "Rok / Metal": ("rok", "rock", "metal", "gitara"),
        "Lo-fi": ("lo-fi", "lofi"),
        "Elektron": ("elektron", "raqs", "techno"),
        "Dramatik": ("dramatik", "kino", "epik"),
        "Sirli": ("sirli", "qorong'u", "qo'rqinchli"),
        "Quvnoq": ("quvnoq", "shodon", "bayram"),
    }
    for style, words in keys.items():
        if any(re.search(rf"\b{re.escape(w)}", low) for w in words):
            return style
    return "Xotirjam"


def make_song_message(client, prompt):
    """Musiqa yaratib, chat tarixiga qo'shiladigan xabarni qaytaradi."""
    low = _norm(prompt)
    bars = 8 if "qisqa" in low else 24 if "uzun" in low else 16
    want_lyrics = bool(re.search(r"matn|qo'?shi(q|g')", low))
    try:
        song = compose(client, prompt, _pick_style(low), bars, want_lyrics)
        audio, secs = render_wav(song)
    except Exception as e:
        if "503" in str(e):
            text = "Hozir model juda band. Bir-ikki daqiqadan keyin qayta yozib ko'ring."
        else:
            text = f"Musiqa yaratib bo'lmadi: {e}"
        return {"role": "assistant", "content": text}
    return {
        "role": "assistant",
        "content": f"🎵 **{song['title']}** — taxminan {int(secs)} soniya",
        "audio": audio,
        "lyrics": song["lyrics"],
    }


def show_song(message, key):
    """Xabarda musiqa bo'lsa, pleyer va yuklab olish tugmasini chiqaradi."""
    if not message.get("audio"):
        return
    st.audio(message["audio"], format="audio/wav")
    st.download_button(
        "⬇️ Yuklab olish (WAV)",
        data=message["audio"],
        file_name=f"eafx_musiqa_{key}.wav",
        mime="audio/wav",
        key=f"dl_chat_{key}",
    )
    if message.get("lyrics"):
        with st.expander("Qo'shiq matni"):
            st.text(message["lyrics"])
