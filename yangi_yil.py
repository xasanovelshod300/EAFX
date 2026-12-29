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
  return b;
}
const throwBtn = button('🎯 Qor otish (3)', aim);
const manBtn = button('⛄ Qorbobo (10)', snowman);
function update() {
  label.textContent = '❄️ Yig‘ilgan qor: ' + w.eafxSnow;
  throwBtn.style.opacity = w.eafxSnow >= 3 ? 1 : 0.4;
  manBtn.style.opacity = w.eafxSnow >= 10 ? 1 : 0.4;
}

function drop() {
  const input = d.querySelector('[data-testid="stChatInput"]');
  if (!input || d.querySelectorAll('.eafx-clump').length >= 8) return;
  const r = input.getBoundingClientRect();
  const x = r.left + 20 + Math.random() * (r.width - 60);
  const c = make('div', 'width:22px;height:18px;border-radius:50%;background:#fff;box-shadow:0 0 8px #7fa8f0;cursor:pointer;touch-action:none;left:' + x + 'px;top:' + (r.top - 24) + 'px;');
  c.classList.add('eafx-clump');
  c.onpointerenter = c.onpointerdown = function () { c.remove(); w.eafxSnow += 1; update(); };
}

function aim() {
  if (w.eafxSnow < 3) return;
  const layer = make('div', 'inset:0;cursor:crosshair;');
  layer.onpointerdown = function (ev) {
    layer.remove();
    w.eafxSnow -= 3;
    update();
    const ball = make('div', 'left:0;top:0;width:34px;height:34px;border-radius:50%;background:#fff;box-shadow:0 0 10px #7fa8f0;pointer-events:none;');
    const x = ev.clientX, y = ev.clientY;
    ball.animate([
      { transform: 'translate(' + (w.innerWidth - 80) + 'px,90px) scale(1.4)' },
      { transform: 'translate(' + (x - 17) + 'px,' + (y - 17) + 'px) scale(.8)' }
    ], { duration: 450, easing: 'ease-in', fill: 'forwards' }).onfinish = function () {
      ball.remove();
      const hit = make('div', 'left:' + (x - 40) + 'px;top:' + (y - 40) + 'px;font-size:70px;pointer-events:none;', '💥');
      setTimeout(() => hit.remove(), 700);
    };
  };
}

function snowman() {
  if (w.eafxSnow < 10) return;
  w.eafxSnow -= 10;
  update();
  const x = 10 + Math.random() * 75;
  make('div', 'left:' + x + 'vw;bottom:110px;font-size:64px;pointer-events:none;', '⛄');
}

update();
setInterval(drop, 1200);
window.addEventListener('pagehide', cleanup);
</script>
"""


def input_snow_css():
    """Yozish oynasi ustiga qor uyumi qo'yadi va qor yig'ish o'yinini yoqadi."""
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
    filter: drop-shadow(0 -1px 1px rgba(120, 160, 230, 0.35));
    pointer-events: none;
    z-index: 2;
}}
</style>
"""


GAME_HTML = """
<style>
  body { margin: 0; font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; color: #333; }
  @media (prefers-color-scheme: dark) { body { color: #ddd; } }
  #wrap { max-width: 420px; margin: 0 auto; }
  #hud { display: flex; justify-content: space-between; font-size: 15px; margin: 4px 2px 8px; }
  canvas { width: 100%; border-radius: 14px; display: block; touch-action: none; cursor: pointer;
           background: linear-gradient(#0b1d3a, #1c3b6b 60%, #2b5c8f); }
  #help { font-size: 12px; opacity: .7; margin-top: 8px; text-align: center; line-height: 1.5; }
</style>
<div id="wrap">
  <div id="hud">
    <span>🎁 Ball: <b id="sc">0</b></span>
    <span>🏆 Rekord: <b id="bs">0</b></span>
    <span id="lv">❤️❤️❤️</span>
  </div>
  <canvas id="c" width="420" height="560"></canvas>
  <div id="help">Sichqoncha yoki barmoq bilan yuring, yoki ← → tugmalaridan foydalaning.<br>
  🎁 = +1, ⭐ = +3, 🪨 dan qoching! (Avval o'yin oynasini bosing)</div>
</div>
<script>
const cv = document.getElementById('c');
const ctx = cv.getContext('2d');
const W = cv.width, H = cv.height;
const EMOJI_FONT = '"Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif';
let state = 'ready', score = 0, lives = 3, items = [], px = W / 2, spawnT = 0, best = 0, flash = 0;
const KEYS = {};
const snow = Array.from({ length: 40 }, () => ({
  x: Math.random() * W, y: Math.random() * H, r: 1 + Math.random() * 2, v: 15 + Math.random() * 25
}));

try { best = parseInt(localStorage.getItem('eafx_best') || '0', 10) || 0; } catch (e) {}
document.getElementById('bs').textContent = best;

function hud() {
  document.getElementById('sc').textContent = score;
  document.getElementById('bs').textContent = best;
  document.getElementById('lv').textContent = '❤️'.repeat(Math.max(0, lives)) + '🖤'.repeat(Math.max(0, 3 - lives));
}

function start() {
  score = 0; lives = 3; items = []; px = W / 2; spawnT = 0.4; flash = 0; state = 'play';
  hud();
}

function end() {
  state = 'over';
  if (score > best) {
    best = score;
    try { localStorage.setItem('eafx_best', String(best)); } catch (e) {}
  }
  hud();
}

function posX(ev) {
  const r = cv.getBoundingClientRect();
  const cx = ev.touches && ev.touches.length ? ev.touches[0].clientX : ev.clientX;
  return (cx - r.left) / r.width * W;
}

addEventListener('keydown', function (e) {
  KEYS[e.key] = true;
  if (e.key === ' ' || e.key === 'ArrowLeft' || e.key === 'ArrowRight') e.preventDefault();
  if ((e.key === ' ' || e.key === 'Enter') && state !== 'play') start();
});
addEventListener('keyup', function (e) { KEYS[e.key] = false; });
cv.addEventListener('mousemove', function (e) { if (state === 'play') px = posX(e); });
cv.addEventListener('click', function () { if (state !== 'play') start(); });
cv.addEventListener('touchstart', function (e) {
  if (state !== 'play') start(); else px = posX(e);
  e.preventDefault();
}, { passive: false });
cv.addEventListener('touchmove', function (e) {
  if (state === 'play') px = posX(e);
  e.preventDefault();
}, { passive: false });

function spawn() {
  const r = Math.random();
  const coalP = Math.min(0.35, 0.15 + score * 0.004);
  let type = 'gift', e = '🎁', pts = 1;
  if (r < 0.1) { type = 'star'; e = '⭐'; pts = 3; }
  else if (r < 0.1 + coalP) { type = 'coal'; e = '🪨'; pts = 0; }
  items.push({ x: 30 + Math.random() * (W - 60), y: -30, v: 95 + Math.random() * 55 + score * 3, e: e, type: type, pts: pts });
}

function update(dt) {
  for (const s of snow) {
    s.y += s.v * dt;
    if (s.y > H) { s.y = -5; s.x = Math.random() * W; }
  }
  if (flash > 0) flash -= 1;
  if (state !== 'play') return;
  const sp = 380;
  if (KEYS['ArrowLeft'] || KEYS['a'] || KEYS['A']) px -= sp * dt;
  if (KEYS['ArrowRight'] || KEYS['d'] || KEYS['D']) px += sp * dt;
  px = Math.max(36, Math.min(W - 36, px));
  spawnT -= dt;
  if (spawnT <= 0) { spawn(); spawnT = Math.max(0.33, 0.9 - score * 0.01); }
  const by = H - 62;
  items = items.filter(function (it) {
    it.y += it.v * dt;
    if (it.y > by - 18 && it.y < by + 30 && Math.abs(it.x - px) < 40) {
      if (it.type === 'coal') { lives -= 1; flash = 8; } else { score += it.pts; }
      return false;
    }
    return it.y < H + 30;
  });
  hud();
  if (lives <= 0) end();
}

function text(str, x, y, size, color) {
  ctx.font = 'bold ' + size + 'px system-ui, sans-serif';
  ctx.fillStyle = color || '#fff';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(str, x, y);
}

function draw() {
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = 'rgba(255,255,255,0.8)';
  for (const s of snow) { ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2); ctx.fill(); }
  ctx.fillStyle = '#e8f1ff';
  ctx.fillRect(0, H - 28, W, 28);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = '34px ' + EMOJI_FONT;
  for (const it of items) ctx.fillText(it.e, it.x, it.y);
  ctx.font = '46px ' + EMOJI_FONT;
  ctx.fillText('🎅', px, H - 56);
  if (flash > 0) { ctx.fillStyle = 'rgba(255,60,60,' + (flash / 20) + ')'; ctx.fillRect(0, 0, W, H); }
  if (state !== 'play') {
    ctx.fillStyle = 'rgba(5,15,40,0.62)';
    ctx.fillRect(0, 0, W, H);
    if (state === 'ready') {
      text("🎄 Sovg'alarni tut!", W / 2, H / 2 - 40, 30);
      text('Boshlash uchun bosing', W / 2, H / 2 + 5, 18, '#cfe3ff');
    } else {
      text("🎁 O'yin tugadi", W / 2, H / 2 - 50, 30);
      text('Ball: ' + score + '   Rekord: ' + best, W / 2, H / 2 - 8, 20, '#ffe08a');
      text('Qayta o\\'ynash uchun bosing', W / 2, H / 2 + 34, 18, '#cfe3ff');
    }
  }
}

let last = 0;
function loop(ts) {
  const dt = Math.min(0.033, (ts - last) / 1000 || 0);
  last = ts;
  update(dt);
  draw();
  requestAnimationFrame(loop);
}
hud();
requestAnimationFrame(loop);
</script>
"""


def game_page(logo_b64):
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:center;gap:12px;margin:10px 0 4px 0;">
            <img src="data:image/svg+xml;base64,{logo_b64}" width="38" height="38">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:2rem;font-weight:500;">Mini o'yin</span>
        </div>
        <p style="text-align:center;color:gray;margin-bottom:10px;">Sovg'alarni tutib, rekord o'rnating 🎅</p>
        """,
        unsafe_allow_html=True,
    )
    components.html(GAME_HTML, height=700)
    if st.button("←  Chatga qaytish", key="game_back"):
        st.session_state.view = "chat"
        st.rerun()


# ---------- Yangi qor o'yini: sudrab katta shar yasash ----------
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
function floor() {
  const input = d.querySelector('[data-testid="stChatInput"]');
  return input ? input.getBoundingClientRect().top : w.innerHeight - 10;
}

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
    const s = size(n), end = floor() - s;
    const fall = ball.animate([{ transform: 'translateY(0)' }, { transform: 'translateY(' + (end - (y - s / 2)) + 'px)' }],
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
  const input = d.querySelector('[data-testid="stChatInput"]');
  if (!input || d.querySelectorAll('.eafx-clump').length >= 10) return;
  const r = input.getBoundingClientRect();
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
