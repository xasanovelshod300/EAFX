import re
import time

import streamlit as st
from google.genai import types

import music

IMAGE_SYSTEM = (
    "Sen mohir rassomsan. Foydalanuvchi so'ragan narsani bitta SVG rasm qilib chiz. "
    "Faqat SVG kodini qaytar. xmlns va viewBox='0 0 512 512' bo'lsin. "
    "Chiroyli ranglar, gradientlar va detallar ishlat. Tashqi havola va script ishlatma."
)


def is_image_request(text):
    low = (text or "").lower().replace("’", "'").replace("ʻ", "'")
    thing = re.search(r"\b(rasm(?!iy)|surat|portret|logo|picture|image)", low)
    action = re.search(r"\b(yarat|chiz|yasa|create|draw|generate)", low)
    return bool(thing and action)


def is_music_request(text):
    """app.py shu nom bilan chaqiradi: musiqa ham, rasm ham."""
    return is_image_request(text) or music.is_music_request(text)


def make_song_message(client, prompt):
    if not is_image_request(prompt):
        return music.make_song_message(client, prompt)
    error = None
    for attempt in range(3):
        try:
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(system_instruction=IMAGE_SYSTEM),
            )
            found = re.search(r"<svg.*</svg>", resp.text or "", re.DOTALL)
            if found:
                return {"role": "assistant", "content": "🎨 Mana, chizib berdim!", "svg": found.group(0)}
            error = "rasm kodi kelmadi"
        except Exception as e:
            error = e
        time.sleep(3)
    return {"role": "assistant", "content": f"Rasm chiza olmadim: {error}"}


def show_song(message, key):
    if not message.get("svg"):
        music.show_song(message, key)
        return
    st.image(message["svg"], width=400)
    st.download_button(
        "⬇️ Rasmni yuklab olish",
        data=message["svg"],
        file_name="eafx_rasm.svg",
        mime="image/svg+xml",
        key=f"dl_img_{key}",
    )
