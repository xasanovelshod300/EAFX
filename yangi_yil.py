import base64
import random
from datetime import datetime, timedelta, timezone

import streamlit as st
import streamlit.components.v1 as components

TZ = timezone(timedelta(hours=5))  # Toshkent vaqti


def _now():
    return datetime.now(TZ)


def is_season():
    """Yangi yil bezagi 1-dekabrdan 14-yanvargacha yoqiladi."""
    n = _now()
    return n.month == 12 or (n.month == 1 and n.day <= 14)


def hero_title():
    return "Qor yog'sin ❄️"


def greeting():
    n = _now()
    if n.month == 1:
        return f"Yangi {n.year}-yil muborak! 🎉"
    left = datetime(n.year + 1, 1, 1, tzinfo=TZ) - n
    if left.days >= 1:
        return f"Yangi yilga {left.days} kun qoldi 🎄"
    return f"Yangi yilga {left.seconds // 3600} soat qoldi 🎆"


SNOW_CSS = """
<style>
.eafx-snow { position: fixed; inset: 0; pointer-events: none; z-index: 1; overflow: hidden; }
.eafx-snow .f { position: absolute; top: -2rem; animation-name: eafx-fall; animation-timing-function: linear;
                animation-iteration-count: infinite; }
.eafx-snow .f i { display: block; font-style: normal; color: #8ab4f8; text-shadow: 0 0 5px rgba(120,160,255,.7);
                  animation-name: eafx-sway; animation-timing-function: ease-in-out;
                  animation-iteration-count: infinite; animation-direction: alternate; }
@keyframes eafx-fall { to { transform: translateY(108vh); } }
@keyframes eafx-sway { from { transform: translateX(-18px); } to { transform: translateX(18px); } }
@media (prefers-reduced-motion: reduce) { .eafx-snow { display: none; } }
</style>
"""


def snow_html(count=45):
    rnd = random.Random(7)
    flakes = []
    for _ in range(count):
        left = rnd.uniform(0, 100)
        size = rnd.uniform(0.7, 1.5)
        fall = rnd.uniform(10, 22)
        sway = rnd.uniform(2.5, 5)
        delay = -rnd.uniform(0, 22)
        op = rnd.uniform(0.35, 0.9)
        flakes.append(
            f'<span class="f" style="left:{left:.1f}vw;animation-duration:{fall:.1f}s;'
            f'animation-delay:{delay:.1f}s;opacity:{op:.2f}">'
            f'<i style="font-size:{size:.2f}rem;animation-duration:{sway:.1f}s">❄</i></span>'
        )
    return SNOW_CSS + '<div class="eafx-snow">' + "".join(flakes) + "</div>"


_CAP_TOP = (
    "M0 15Q6 7 13 12Q18 2 27 10Q33 6 40 13Q47 3 56 10Q62 5 70 13Q77 2 87 10"
    "Q93 6 100 13Q108 4 116 11Q122 6 130 13Q138 3 147 10Q153 5 160 15"
)
_CAP_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="22" viewBox="0 0 160 22">'
    f'<path d="{_CAP_TOP}V22H0Z" fill="#ffffff"/>'
    f'<path d="{_CAP_TOP}" fill="none" stroke="#bcd3f5" stroke-width="1.3" stroke-linecap="round"/>'
    '</svg>'
)


PLAY_HTML = """
<script>
const w = window.parent, d = w.document;
function cleanup() { d.querySelectorAll('.eafx-play').forEach(e => e.remove()); }
cleanup();
w.eafxSnow = w.eafxSnow || 0;
const WHITE = 'background:radial-gradient(circle at 35% 30%,#fff 55%,#dbe8ff);box-shadow:0 0 10px #7fa8f0;';

function make(tag, css, text) {
  const e = d.createElement(tag);
  e.className = 'eafx-play';
  e.style.cssText = 'position:fixed;z-index:999999;' + css;
  if (text) e.textContent = text;
  d.body.appendChild(e);
  return e;
}

const box = make('div', 'right:12px;top:70px;background:#eef5ff;color:#234;border:1px solid #bcd3f5;border-radius:14px;padding:8px;font:14px sans-serif;text-align:center;');
const label = d.createElement('div');
box.appendChild(label);
function button(text, action) {
  const b = d.createElement('button');
  b.textContent = text;
  b.style.cssText = 'display:block;margin-top:6px;width:100%;border:none;border-radius:8px;padding:5px 8px;background:#fff;color:#234;cursor:pointer;';
  b.onclick = action;
  box.appendChild(b);
}
button('🎯 Qor otish (3)', aim);
button('⛄ Qorbobo (10)', snowman);
function update() { label.textContent = '❄️ Zaxira: ' + w.eafxSnow; }

const size = n => Math.min(220, 24 + Math.sqrt(n - 1) * 24);
const chat = () => d.querySelector('[data-testid="stChatInput"]');
function floor() { return chat() ? chat().getBoundingClientRect().top : w.innerHeight - 10; }

function grabbable(el, n) {
  el.classList.add('eafx-snowpiece');
  el.dataset.n = n;
  el.style.cursor = 'grab';
  el.style.touchAction = 'none';
  el.onpointerdown = function (ev) {
    ev.preventDefault();
    el.remove();
    drag(ev, n);
  };
}

function drag(ev, n) {
  const ball = make('div', 'border-radius:50%;pointer-events:none;' + WHITE);
  let x = ev.clientX, y = ev.clientY;
  function draw() {
    const s = size(n);
    ball.style.width = ball.style.height = s + 'px';
    ball.style.left = (x - s / 2) + 'px';
    ball.style.top = (y - s / 2) + 'px';
  }
  function move(e) {
    e.preventDefault();
    x = e.clientX; y = e.clientY;
    d.querySelectorAll('.eafx-snowpiece').forEach(function (p) {
      const r = p.getBoundingClientRect();
      if (Math.hypot(r.left + r.width / 2 - x, r.top + r.height / 2 - y) < (size(n) + r.width) / 2) {
        n += Number(p.dataset.n);
        p.remove();
      }
    });
    draw();
  }
  function up() {
    d.removeEventListener('pointermove', move);
    d.removeEventListener('pointerup', up);
    d.removeEventListener('pointercancel', up);
    const b = box.getBoundingClientRect();
    if (x > b.left && x < b.right && y > b.top && y < b.bottom) {
      w.eafxSnow += n; ball.remove(); update(); return;
    }
    const s = size(n);
    const r = chat() && chat().getBoundingClientRect();
    if (r && (x < r.left || x > r.right)) {
      ball.animate([{ transform: 'translateY(0)', opacity: 1 }, { transform: 'translateY(' + w.innerHeight + 'px)', opacity: 0 }],
        { duration: 700, easing: 'ease-in', fill: 'forwards' }).onfinish = () => ball.remove();
      return;
    }
    const fall = ball.animate([{ transform: 'translateY(0)' }, { transform: 'translateY(' + (floor() - s - (y - s / 2)) + 'px)' }],
      { duration: 450, easing: 'ease-in', fill: 'forwards' });
    fall.onfinish = function () { ball.remove(); pile(x, n); };
  }
  d.addEventListener('pointermove', move);
  d.addEventListener('pointerup', up);
  d.addEventListener('pointercancel', up);
  draw();
}

function pile(x, n) {
  const s = size(n), width = s * 1.8, height = s * 0.55;
  const p = make('div', 'width:' + width + 'px;height:' + height + 'px;left:' + (x - width / 2) + 'px;top:' + (floor() - height) + 'px;border-radius:50% 50% 8px 8px / 100% 100% 8px 8px;' + WHITE);
  grabbable(p, n);
  p.animate([{ transform: 'scale(.7,1.4)' }, { transform: 'scale(1,1)' }], { duration: 250 });
}

function drop() {
  if (!chat() || d.querySelectorAll('.eafx-clump').length >= 10) return;
  const r = chat().getBoundingClientRect();
  const c = make('div', 'width:24px;height:20px;border-radius:50%;left:' + (r.left + 20 + Math.random() * (r.width - 60)) + 'px;top:' + (r.top - 22) + 'px;' + WHITE);
  c.classList.add('eafx-clump');
  grabbable(c, 1);
}

function aim() {
  if (w.eafxSnow < 3) return;
  const layer = make('div', 'inset:0;cursor:crosshair;');
  layer.onpointerdown = function (ev) {
    layer.remove();
    w.eafxSnow -= 3; update();
    const hit = make('div', 'left:' + (ev.clientX - 40) + 'px;top:' + (ev.clientY - 40) + 'px;font-size:70px;pointer-events:none;', '💥');
    setTimeout(() => hit.remove(), 700);
  };
}

function snowman() {
  if (w.eafxSnow < 10) return;
  w.eafxSnow -= 10; update();
  make('div', 'left:' + (10 + Math.random() * 75) + 'vw;bottom:110px;font-size:64px;pointer-events:none;', '⛄');
}

update();
setInterval(drop, 1200);
window.addEventListener('pagehide', cleanup);
</script>
"""


def input_snow_css():
    """Yozish oynasi ustiga qor uyumi qo'yadi va qor o'yinini yoqadi."""
    components.html(PLAY_HTML, height=0)
    b64 = base64.b64encode(_CAP_SVG.encode()).decode()
    return f"""
<style>
[data-testid="stChatInput"] {{
    position: relative;
    box-shadow: 0 -2px 8px -2px rgba(130, 170, 240, 0.55);
}}
[data-testid="stChatInput"]::before {{
    content: "";
    position: absolute;
    left: 22px;
    right: 22px;
    top: -21px;
    height: 22px;
    background: url("data:image/svg+xml;base64,{b64}") repeat-x left bottom / 160px 22px;
    -webkit-mask-image: linear-gradient(90deg, transparent, #000 46px, #000 calc(100% - 46px), transparent);
    mask-image: linear-gradient(90deg, transparent, #000 46px, #000 calc(100% - 46px), transparent);
    pointer-events: none;
    z-index: 2;
}}
</style>
"""


GAME_HTML = """
<style>
  body { margin: 0; font-family: system-ui, sans-serif; color: #333; text-align: center; }
  @media (prefers-color-scheme: dark) { body { color: #ddd; } }
  canvas { width: 100%; max-width: 420px; border-radius: 14px; touch-action: none; cursor: pointer;
           background: linear-gradient(#0b1d3a, #2b5c8f); }
</style>
<canvas id="c" width="420" height="560"></canvas>
<div>🎁 = +1, ⭐ = +3, 🪨 dan qoching! Sichqoncha yoki barmoq bilan yuring.</div>
<script>
const cv = document.getElementById('c'), ctx = cv.getContext('2d');
const W = cv.width, H = cv.height;
let state = 'ready', score = 0, lives = 3, items = [], px = W / 2, spawnT = 0, best = 0, last = 0;
try { best = Number(localStorage.getItem('eafx_best')) || 0; } catch (e) {}

function start() { score = 0; lives = 3; items = []; spawnT = 0.4; state = 'play'; }
function move(e) {
  const r = cv.getBoundingClientRect();
  px = Math.max(36, Math.min(W - 36, (e.clientX - r.left) / r.width * W));
}
cv.onpointerdown = e => { if (state !== 'play') start(); move(e); };
cv.onpointermove = e => { if (state === 'play') move(e); };

function text(str, y, size) {
  ctx.font = size + 'px system-ui, sans-serif';
  ctx.fillStyle = '#fff';
  ctx.fillText(str, W / 2, y);
}

function loop(ts) {
  const dt = Math.min(0.033, (ts - last) / 1000 || 0);
  last = ts;
  ctx.clearRect(0, 0, W, H);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  if (state === 'play') {
    spawnT -= dt;
    if (spawnT <= 0) {
      const r = Math.random();
      const e = r < 0.1 ? '⭐' : r < 0.3 ? '🪨' : '🎁';
      items.push({ x: 30 + Math.random() * (W - 60), y: -30, v: 100 + Math.random() * 55 + score * 3, e: e });
      spawnT = Math.max(0.33, 0.9 - score * 0.01);
    }
    items = items.filter(it => {
      it.y += it.v * dt;
      if (it.y > H - 80 && it.y < H - 30 && Math.abs(it.x - px) < 40) {
        if (it.e === '🪨') lives -= 1; else score += it.e === '⭐' ? 3 : 1;
        return false;
      }
      return it.y < H + 30;
    });
    if (lives <= 0) {
      state = 'over';
      best = Math.max(best, score);
      try { localStorage.setItem('eafx_best', String(best)); } catch (e) {}
    }
  }
  ctx.font = '34px sans-serif';
  items.forEach(it => ctx.fillText(it.e, it.x, it.y));
  ctx.font = '46px sans-serif';
  ctx.fillText('🎅', px, H - 50);
  text('Ball: ' + score + '   Rekord: ' + best + '   ' + '❤️'.repeat(Math.max(0, lives)), 24, 17);
  if (state !== 'play') text(state === 'ready' ? 'Boshlash uchun bosing' : "O'yin tugadi, yana bosing", H / 2, 24);
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
</script>
"""


def game_page(logo_b64):
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:center;gap:12px;margin:10px 0 10px 0;">
            <img src="data:image/svg+xml;base64,{logo_b64}" width="38" height="38">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:2rem;font-weight:500;">Mini o'yin</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    components.html(GAME_HTML, height=620)
    if st.button("←  Chatga qaytish", key="game_back"):
        st.session_state.view = "chat"
        st.rerun()
