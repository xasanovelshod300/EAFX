import json

import streamlit.components.v1 as components

SB_SCRIPT = '<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.js"></script>'

HTML = r"""
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; color: #223; }
  @media (prefers-color-scheme: dark) { body { color: #dde; } }
  #stage { position: relative; max-width: 800px; margin: 0 auto; }
  canvas { width: 100%; display: block; border-radius: 14px; background: #e6f0ff; outline: none; cursor: crosshair; }
  .ov { position: absolute; inset: 0; border-radius: 14px; display: flex; flex-direction: column; align-items: center;
        justify-content: center; gap: 10px; background: rgba(8, 24, 56, .84); color: #fff; text-align: center; padding: 14px; }
  .hidden { display: none !important; }
  .ov h2 { margin: 0 0 4px; font-size: 28px; }
  .ov input { padding: 9px 12px; border-radius: 10px; border: 1px solid #7aa7ff; font-size: 15px; width: 190px;
              text-align: center; background: #fff; color: #123; }
  .ov button { padding: 10px 18px; border-radius: 10px; border: none; font-size: 15px; cursor: pointer;
               background: #3b82f6; color: #fff; min-width: 190px; }
  .ov button:hover { background: #2563eb; }
  .ov button.alt { background: #64748b; }
  .row { display: flex; gap: 8px; align-items: center; justify-content: center; flex-wrap: wrap; }
  .row input { width: 110px; text-transform: uppercase; letter-spacing: 3px; font-weight: bold; }
  .row button { min-width: 110px; }
  #st { min-height: 20px; color: #ffd27a; font-size: 14px; }
  #conn { font-size: 12px; opacity: .8; }
  #big { font-size: 40px; letter-spacing: 8px; font-weight: bold; color: #ffe08a; }
  #help { font-size: 12.5px; opacity: .8; margin: 8px auto 0; max-width: 800px; line-height: 1.6; text-align: center; }
  kbd { background: rgba(120,140,180,.25); border-radius: 4px; padding: 0 5px; font-size: 12px; }
</style>
__SB_SCRIPT__
<div id="stage">
  <canvas id="c" width="800" height="500" tabindex="0"></canvas>

  <div id="menu" class="ov">
    <h2>❄️ Qor bo'ron</h2>
    <input id="name" maxlength="12" placeholder="Ismingiz" value="">
    <button id="bBot">🤖 Botga qarshi</button>
    <button id="bCreate">🏠 Xona yaratish</button>
    <div class="row"><input id="code" maxlength="4" placeholder="KOD"><button id="bJoin">🔑 Kirish</button></div>
    <div id="st"></div>
    <div id="conn"></div>
  </div>

  <div id="lobby" class="ov hidden">
    <h2>Xona kodi</h2>
    <div id="big">----</div>
    <div>Do'stingizga shu kodni ayting. Raqib kutilmoqda...</div>
    <button id="bCancel" class="alt">Bekor qilish</button>
  </div>

  <div id="over" class="ov hidden">
    <h2 id="overT"></h2>
    <div id="overS"></div>
    <button id="bAgain">🔁 Qayta o'ynash</button>
    <button id="bMenu" class="alt">🏠 Menyu</button>
  </div>
</div>
<div id="help">
  <kbd>W A S D</kbd> yurish · sichqoncha nishon · <kbd>E</kbd> qor olish (ushlab turing) ·
  <kbd>Chap tugma</kbd> yoki <kbd>Space</kbd> qor to'p (1 qor, 1 xp) ·
  <kbd>Q</kbd> devor qurish (10 qor, 5 xp) ·
  <kbd>O'ng tugma</kbd> yoki <kbd>F</kbd> havo to'pi: devordan oshib tushadi (2 qor, 1 xp).<br>
  Har 30 soniyada 🌨️ bo'ron bo'ladi: u vaqt o'z-o'zidan qor yig'iladi. Avval o'yin oynasini bosing.
</div>
<script>
(function () {
  const SB_URL = __SB_URL__, SB_KEY = __SB_KEY__;
  const W = 800, H = 500;
  const MAXHP = 30, WALLHP = 5, MAXSNOW = 20, WALL_COST = 10, LOB_COST = 2, MAXWALLS = 6;
  const PR = 16, WALL = 44, SPEED = 170;
  const cv = document.getElementById('c'), ctx = cv.getContext('2d');
  const $ = function (id) { return document.getElementById(id); };
  const rid = function () { return Math.random().toString(36).slice(2, 8); };
  const clamp = function (v, a, b) { return Math.max(a, Math.min(b, v)); };
  const ME = { id: rid(), name: "O'yinchi" };

  let G = null, net = null, lobby = null, wantWall = false, wantShoot = false, wantLob = false, last = 0;
  const keys = {};
  const mouse = { x: W / 2, y: H / 2, down: [false, false, false] };

  try { $('name').value = localStorage.getItem('eafx_nick') || ''; } catch (e) {}

  const hasSb = !!(SB_URL && SB_KEY);
  const sbOk = hasSb && window.supabase && window.supabase.createClient;
  $('conn').textContent = sbOk ? '🌐 Online rejim (Supabase)' :
    (hasSb ? '⚠️ Supabase yuklanmadi. Mahalliy rejim (faqat shu brauzerdagi oynalar)' :
             "💻 Mahalliy rejim: do'st bilan o'ynash uchun Supabase kerak");

  function show(id, on) { $(id).classList.toggle('hidden', !on); }
  function setStatus(t) { $('st').textContent = t || ''; }

  // ---------- Aloqa ----------
  function makeNet(code, onmsg, onstatus) {
    const name = 'qor-' + code;
    if (sbOk) {
      const client = window.supabase.createClient(SB_URL, SB_KEY);
      const ch = client.channel(name, { config: { broadcast: { self: false } } });
      ch.on('broadcast', { event: 'm' }, function (e) { onmsg(e.payload); });
      ch.subscribe(function (s) { onstatus(s); });
      return {
        send: function (p) { try { ch.send({ type: 'broadcast', event: 'm', payload: p }); } catch (e) {} },
        close: function () { try { client.removeChannel(ch); } catch (e) {} }
      };
    }
    const bc = new BroadcastChannel(name);
    bc.onmessage = function (e) { onmsg(e.data); };
    setTimeout(function () { onstatus('SUBSCRIBED'); }, 0);
    return { send: function (p) { bc.postMessage(p); }, close: function () { bc.close(); } };
  }
  function sendRaw(p) { if (net) { p.id = ME.id; net.send(p); } }
  function send(p) { if (net && G && !G.bot) sendRaw(p); }

  function leave() {
    if (lobby && lobby.timer) clearInterval(lobby.timer);
    if (net) { net.close(); net = null; }
    lobby = null; G = null;
    show('lobby', false); show('over', false); show('menu', true);
  }

  function connect(code, side) {
    leave();
    lobby = { code: code, side: side, opp: null, tries: 0, timer: null };
    setStatus('Ulanmoqda...');
    net = makeNet(code, onMsg, function (s) {
      if (s === 'SUBSCRIBED') onSubscribed();
      else if (s === 'CHANNEL_ERROR' || s === 'TIMED_OUT' || s === 'CLOSED') fail('Aloqa xatosi: ' + s);
    });
  }
  function fail(t) { leave(); setStatus(t); }

  function onSubscribed() {
    if (!lobby) return;
    if (lobby.side === 'L') {
      $('big').textContent = lobby.code; show('menu', false); show('lobby', true);
    } else {
      setStatus('Xona qidirilmoqda...');
      const ping = function () {
        if (!lobby || G) return;
        lobby.tries++;
        if (lobby.tries > 12) { fail('Bunday xona topilmadi'); return; }
        sendRaw({ type: 'join', name: ME.name });
      };
      ping();
      lobby.timer = setInterval(ping, 1000);
    }
  }

  function onMsg(m) {
    if (!m || m.id === ME.id) return;
    if (m.to && m.to !== ME.id) return;
    if (m.type === 'join' && lobby && lobby.side === 'L') {
      if (G && m.id === G.opp.id) { sendRaw({ type: 'welcome', to: m.id, name: ME.name }); return; }
      if (!lobby.opp && !G) {
        lobby.opp = { id: m.id, name: m.name || 'Raqib' };
        sendRaw({ type: 'welcome', to: m.id, name: ME.name });
        startMatch('L', lobby.opp, false);
      } else { sendRaw({ type: 'full', to: m.id }); }
      return;
    }
    if (m.type === 'welcome' && lobby && lobby.side === 'R' && !G) {
      if (lobby.timer) clearInterval(lobby.timer);
      startMatch('R', { id: m.id, name: m.name || 'Raqib' }, false);
      return;
    }
    if (m.type === 'full') { fail("Xona to'lgan"); return; }
    if (!G || G.bot || m.id !== G.opp.id) return;
    const o = G.opp;
    G.lastOpp = performance.now();
    if (m.type === 'state') {
      o.tx = m.x; o.ty = m.y; o.hp = m.hp; o.snow = m.snow; o.ang = m.ang;
    } else if (m.type === 'shoot') {
      if (m.k === 'b') G.balls.push({ id: m.bid, owner: o.id, k: 'b', x: m.x, y: m.y, vx: m.vx, vy: m.vy, life: m.life });
      else G.balls.push({ id: m.bid, owner: o.id, k: 'l', sx: m.sx, sy: m.sy, tx: m.tx, ty: m.ty, x: m.sx, y: m.sy, t: 0, dur: m.dur });
    } else if (m.type === 'wall') {
      G.walls.push({ id: m.wid, owner: o.id, x: m.x, y: m.y, w: WALL, h: WALL, hp: m.hp });
    } else if (m.type === 'wallhp') {
      const w = G.walls.find(function (q) { return q.id === m.wid; });
      if (w) { w.hp = m.hp; if (w.hp <= 0) w.dead = true; }
    } else if (m.type === 'dead') {
      endGame(true, 'Raqib yengildi');
    } else if (m.type === 'rematch') {
      G.oppReady = true;
      if (G.myReady) rematch();
    } else if (m.type === 'bye') {
      endGame(true, 'Raqib chiqib ketdi');
    }
  }

  // ---------- O'yin ----------
  function mkPlayer(id, name, x, y, color, ang) {
    return { id: id, name: name, x: x, y: y, tx: x, ty: y, hp: MAXHP, snow: 0, ang: ang, color: color,
             scoopCd: 0, shootCd: 0, lobCd: 0 };
  }
  function startMatch(side, opp, bot) {
    const L = side === 'L';
    const me = mkPlayer(ME.id, ME.name, L ? 90 : W - 90, H / 2, '#3b82f6', L ? 0 : Math.PI);
    const o = mkPlayer(opp.id, opp.name, L ? W - 90 : 90, H / 2, '#ef4444', L ? Math.PI : 0);
    G = { side: side, bot: bot, t: 0, me: me, opp: o, balls: [], walls: [], fx: [], over: false,
          sendT: 0, lastOpp: performance.now(), myReady: false, oppReady: false, bliz: 0, obliz: 0,
          bdir: 1, bT: { move: 0, lob: 3, wallPlan: 12 }, wallPlan: false };
    wantWall = false; wantShoot = false; wantLob = false;
    show('menu', false); show('lobby', false); show('over', false);
    setStatus('');
    cv.focus();
  }
  function rematch() { startMatch(G.side, { id: G.opp.id, name: G.opp.name }, false); }

  function blizzard(t) { return t >= 25 && ((t - 25) % 30) < 8; }
  function nextBlizzard(t) { return t < 25 ? 25 - t : (blizzard(t) ? 0 : 30 - ((t - 25) % 30)); }

  function fx(x, y, text, color) { G.fx.push({ x: x, y: y, text: text, color: color, t: 0 }); }
  function puff(x, y) { G.fx.push({ x: x, y: y, text: '', puff: true, t: 0 }); }

  function pushOut(p) {
    for (let i = 0; i < G.walls.length; i++) {
      const w = G.walls[i];
      const nx = clamp(p.x, w.x - w.w / 2, w.x + w.w / 2), ny = clamp(p.y, w.y - w.h / 2, w.y + w.h / 2);
      const dx = p.x - nx, dy = p.y - ny;
      const d2 = dx * dx + dy * dy;
      if (d2 >= PR * PR) continue;
      if (d2 === 0) {
        const ox = (w.w / 2 + PR) - Math.abs(p.x - w.x), oy = (w.h / 2 + PR) - Math.abs(p.y - w.y);
        if (ox < oy) p.x += p.x >= w.x ? ox : -ox; else p.y += p.y >= w.y ? oy : -oy;
      } else {
        const d = Math.sqrt(d2), pen = PR - d; p.x += dx / d * pen; p.y += dy / d * pen;
      }
    }
    p.x = clamp(p.x, PR, W - PR); p.y = clamp(p.y, PR, H - PR);
  }

  function fireBall(owner, x, y, ang, announce) {
    const b = { id: rid(), owner: owner, k: 'b', x: x + Math.cos(ang) * 22, y: y + Math.sin(ang) * 22,
                vx: Math.cos(ang) * 440, vy: Math.sin(ang) * 440, life: 2.2 };
    G.balls.push(b);
    if (announce) send({ type: 'shoot', k: 'b', bid: b.id, x: b.x, y: b.y, vx: b.vx, vy: b.vy, life: b.life });
  }
  function fireLob(owner, x, y, tx, ty, announce) {
    const dist = Math.hypot(tx - x, ty - y), dur = 0.55 + dist / 520;
    const b = { id: rid(), owner: owner, k: 'l', sx: x, sy: y, tx: tx, ty: ty, x: x, y: y, t: 0, dur: dur };
    G.balls.push(b);
    if (announce) send({ type: 'shoot', k: 'l', bid: b.id, sx: x, sy: y, tx: tx, ty: ty, dur: dur });
  }
  function countWalls(owner) { return G.walls.filter(function (w) { return w.owner === owner; }).length; }
  function buildWall(owner, x, y, ang, announce) {
    const w = { id: rid(), owner: owner, w: WALL, h: WALL, hp: WALLHP,
                x: clamp(x + Math.cos(ang) * 56, WALL / 2, W - WALL / 2),
                y: clamp(y + Math.sin(ang) * 56, WALL / 2, H - WALL / 2) };
    G.walls.push(w);
    if (announce) send({ type: 'wall', wid: w.id, x: w.x, y: w.y, hp: w.hp });
  }
  function damage(p, n) {
    p.hp = Math.max(0, p.hp - n);
    fx(p.x, p.y - 24, '-' + n, '#ef4444');
    if (p === G.me) G.flash = 0.25;
  }
  function hitWall(w) {
    if (G.bot || w.owner === ME.id) {
      w.hp -= 1; if (w.hp <= 0) w.dead = true;
      send({ type: 'wallhp', wid: w.id, hp: w.hp });
    }
    puff(w.x, w.y);
  }

  function handleMe(dt) {
    const me = G.me;
    let dx = 0, dy = 0;
    if (keys.w || keys.arrowup) dy -= 1;
    if (keys.s || keys.arrowdown) dy += 1;
    if (keys.a || keys.arrowleft) dx -= 1;
    if (keys.d || keys.arrowright) dx += 1;
    if (dx || dy) { const l = Math.hypot(dx, dy); me.x += dx / l * SPEED * dt; me.y += dy / l * SPEED * dt; }
    pushOut(me);
    me.ang = Math.atan2(mouse.y - me.y, mouse.x - me.x);
    me.scoopCd -= dt; me.shootCd -= dt; me.lobCd -= dt;
    if (keys.e && me.scoopCd <= 0 && me.snow < MAXSNOW) {
      me.snow++; me.scoopCd = 0.3; fx(me.x, me.y - 26, '+1 ❄', '#2563eb');
    }
    const ws = wantShoot, wl = wantLob;
    wantShoot = false; wantLob = false;
    if ((mouse.down[0] || keys[' '] || ws) && me.snow >= 1 && me.shootCd <= 0) {
      me.snow--; me.shootCd = 0.4; fireBall(me.id, me.x, me.y, me.ang, true);
    }
    if ((mouse.down[2] || keys.f || wl) && me.snow >= LOB_COST && me.lobCd <= 0) {
      let tx = mouse.x, ty = mouse.y;
      const d = Math.hypot(tx - me.x, ty - me.y);
      if (d > 380) { tx = me.x + (tx - me.x) / d * 380; ty = me.y + (ty - me.y) / d * 380; }
      me.snow -= LOB_COST; me.lobCd = 1.2; fireLob(me.id, me.x, me.y, tx, ty, true);
    }
    if (wantWall) {
      wantWall = false;
      if (me.snow >= WALL_COST && countWalls(me.id) < MAXWALLS) {
        me.snow -= WALL_COST; buildWall(me.id, me.x, me.y, me.ang, true);
      } else if (me.snow < WALL_COST) { fx(me.x, me.y - 30, '10 qor kerak', '#64748b'); }
    }
    if (blizzard(G.t)) {
      G.bliz += dt;
      if (G.bliz >= 1) { G.bliz -= 1; if (me.snow < MAXSNOW) { me.snow++; fx(me.x, me.y - 26, '+1 🌨️', '#2563eb'); } }
    }
  }

  function botAI(dt) {
    const b = G.opp, me = G.me, T = G.bT;
    b.shootCd -= dt; b.lobCd -= dt; b.scoopCd -= dt; T.move -= dt; T.lob -= dt; T.wallPlan -= dt;
    if (T.move <= 0) { T.move = 0.7 + Math.random() * 1.3; G.bdir = Math.random() < 0.5 ? -1 : 1; }
    const wantX = clamp(me.x + (G.side === 'L' ? 300 : -300), 50, W - 50);
    const vx = Math.abs(wantX - b.x) > 24 ? Math.sign(wantX - b.x) * 110 : 0;
    b.x += vx * dt; b.y += G.bdir * 115 * dt;
    if (b.y < 50) { b.y = 50; G.bdir = 1; }
    if (b.y > H - 50) { b.y = H - 50; G.bdir = -1; }
    pushOut(b);
    b.ang = Math.atan2(me.y - b.y, me.x - b.x);
    if (T.wallPlan <= 0 && countWalls(b.id) < 2) { G.wallPlan = true; T.wallPlan = 18; }
    const goal = G.wallPlan ? WALL_COST : 4;
    if (b.snow < goal && b.scoopCd <= 0) { b.snow++; b.scoopCd = 0.4; }
    if (G.wallPlan && b.snow >= WALL_COST) { b.snow -= WALL_COST; buildWall(b.id, b.x, b.y, b.ang, false); G.wallPlan = false; }
    if (b.snow >= 1 && b.shootCd <= 0 && !G.wallPlan) {
      b.snow--; b.shootCd = 0.95 + Math.random() * 0.45;
      fireBall(b.id, b.x, b.y, b.ang + (Math.random() - 0.5) * 0.24, false);
    }
    if (b.snow >= 3 && b.lobCd <= 0 && T.lob <= 0) {
      b.snow -= LOB_COST; b.lobCd = 2; T.lob = 3 + Math.random() * 3;
      fireLob(b.id, b.x, b.y, me.x + (Math.random() - 0.5) * 70, me.y + (Math.random() - 0.5) * 70, false);
    }
    if (blizzard(G.t)) { G.obliz += dt; if (G.obliz >= 1) { G.obliz -= 1; if (b.snow < MAXSNOW) b.snow++; } }
  }

  function updateBalls(dt) {
    for (let i = 0; i < G.balls.length; i++) {
      const b = G.balls[i];
      if (b.k === 'b') {
        b.x += b.vx * dt; b.y += b.vy * dt; b.life -= dt;
        if (b.life <= 0 || b.x < 0 || b.x > W || b.y < 0 || b.y > H) { b.dead = true; continue; }
        for (let j = 0; j < G.walls.length; j++) {
          const w = G.walls[j];
          if (w.owner === b.owner) continue;
          if (Math.abs(b.x - w.x) <= w.w / 2 + 4 && Math.abs(b.y - w.y) <= w.h / 2 + 4) { b.dead = true; hitWall(w); break; }
        }
        if (b.dead) continue;
        const ps = [G.me, G.opp];
        for (let j = 0; j < ps.length; j++) {
          const p = ps[j];
          if (p.id === b.owner) continue;
          if (Math.hypot(b.x - p.x, b.y - p.y) < PR + 5) {
            b.dead = true;
            if (p === G.me || G.bot) damage(p, 1); else puff(p.x, p.y);
            break;
          }
        }
      } else {
        b.t += dt;
        const p = Math.min(1, b.t / b.dur);
        b.x = b.sx + (b.tx - b.sx) * p; b.y = b.sy + (b.ty - b.sy) * p;
        if (b.t >= b.dur) {
          b.dead = true; puff(b.tx, b.ty);
          const ps = [G.me, G.opp];
          for (let j = 0; j < ps.length; j++) {
            const q = ps[j];
            if (q.id === b.owner) continue;
            if (Math.hypot(b.tx - q.x, b.ty - q.y) < 34 && (q === G.me || G.bot)) damage(q, 1);
          }
        }
      }
    }
    G.balls = G.balls.filter(function (b) { return !b.dead; });
    G.walls = G.walls.filter(function (w) { return !w.dead; });
  }

  function endGame(win, why) {
    if (!G || G.over) return;
    G.over = true;
    if (!win && !G.bot) send({ type: 'dead' });
    $('overT').textContent = win ? "🏆 G'alaba!" : "💥 Mag'lubiyat";
    $('overS').textContent = why || (win ? 'Raqibni yengdingiz' : 'Jon tugadi');
    $('bAgain').textContent = "🔁 Qayta o'ynash";
    $('bAgain').disabled = false;
    show('over', true);
  }

  function update(dt) {
    if (!G) return;
    G.t += dt;
    if (G.flash > 0) G.flash -= dt;
    if (!G.over) {
      handleMe(dt);
      if (G.bot) botAI(dt);
    }
    if (!G.bot) {
      const o = G.opp, k = Math.min(1, dt * 12);
      o.x += (o.tx - o.x) * k; o.y += (o.ty - o.y) * k;
      if (!G.over) {
        G.sendT -= dt;
        if (G.sendT <= 0) {
          G.sendT = 0.1;
          const m = G.me, L = G.lastSent;
          const changed = !L || Math.abs(m.x - L.x) > 0.5 || Math.abs(m.y - L.y) > 0.5 || m.hp !== L.hp ||
                          m.snow !== L.snow || Math.abs(m.ang - L.ang) > 0.06;
          if (changed || G.t - (G.lastSentT || 0) > 1) {
            G.lastSent = { x: m.x, y: m.y, hp: m.hp, snow: m.snow, ang: m.ang }; G.lastSentT = G.t;
            send({ type: 'state', x: m.x, y: m.y, hp: m.hp, snow: m.snow, ang: m.ang });
          }
        }
        if (performance.now() - G.lastOpp > 8000) endGame(true, 'Raqib bilan aloqa uzildi');
      }
    }
    updateBalls(dt);
    for (let i = 0; i < G.fx.length; i++) G.fx[i].t += dt;
    G.fx = G.fx.filter(function (f) { return f.t < 0.9; });
    if (!G.over) {
      if (G.me.hp <= 0) endGame(false);
      else if (G.bot && G.opp.hp <= 0) endGame(true);
    }
  }

  // ---------- Chizish ----------
  const bg = document.createElement('canvas'); bg.width = W; bg.height = H;
  (function () {
    const b = bg.getContext('2d');
    const gr = b.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, '#f2f8ff'); gr.addColorStop(1, '#d8e8ff');
    b.fillStyle = gr; b.fillRect(0, 0, W, H);
    let s = 7;
    function rnd() { s = (s * 1664525 + 1013904223) % 4294967296; return s / 4294967296; }
    for (let i = 0; i < 90; i++) {
      b.fillStyle = 'rgba(160,190,235,' + (0.12 + rnd() * 0.15) + ')';
      b.beginPath(); b.ellipse(rnd() * W, rnd() * H, 12 + rnd() * 34, 5 + rnd() * 12, 0, 0, Math.PI * 2); b.fill();
    }
    b.strokeStyle = 'rgba(120,150,210,.6)'; b.lineWidth = 3; b.strokeRect(1.5, 1.5, W - 3, H - 3);
    b.setLineDash([10, 12]); b.strokeStyle = 'rgba(120,150,210,.35)'; b.lineWidth = 2;
    b.beginPath(); b.moveTo(W / 2, 0); b.lineTo(W / 2, H); b.stroke();
  })();

  function rr(x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function bar(x, y, w, h, v, max, color, back) {
    ctx.fillStyle = back || 'rgba(0,0,0,.25)'; rr(x, y, w, h, h / 2); ctx.fill();
    if (v > 0) { ctx.fillStyle = color; rr(x, y, Math.max(h, w * v / max), h, h / 2); ctx.fill(); }
  }
  function drawPlayer(p, isMe) {
    ctx.save(); ctx.translate(p.x, p.y);
    ctx.fillStyle = 'rgba(0,0,0,.15)'; ctx.beginPath(); ctx.ellipse(0, 12, 16, 7, 0, 0, Math.PI * 2); ctx.fill();
    ctx.rotate(p.ang);
    ctx.fillStyle = '#f4d3b0'; ctx.fillRect(10, -4, 16, 8);
    ctx.fillStyle = p.color; ctx.beginPath(); ctx.arc(0, 0, PR, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.stroke();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(2, 0, 7, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#d32f2f'; ctx.beginPath(); ctx.arc(-4, 0, 7, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    ctx.font = 'bold 12px system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = '#1e3a8a'; ctx.fillText(p.name + (isMe ? ' (siz)' : ''), p.x, p.y - 36);
    bar(p.x - 22, p.y - 32, 44, 6, p.hp, MAXHP, '#22c55e');
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);
    ctx.drawImage(bg, 0, 0);
    if (!G) return;
    for (let i = 0; i < G.walls.length; i++) {
      const w = G.walls[i];
      ctx.fillStyle = '#bfe0ff'; rr(w.x - w.w / 2, w.y - w.h / 2, w.w, w.h, 7); ctx.fill();
      ctx.strokeStyle = w.owner === ME.id ? '#3b82f6' : '#ef4444'; ctx.lineWidth = 3; ctx.stroke();
      ctx.fillStyle = 'rgba(255,255,255,.7)'; ctx.fillRect(w.x - w.w / 2 + 6, w.y - w.h / 2 + 6, w.w - 12, 7);
      bar(w.x - 18, w.y + 4, 36, 6, w.hp, WALLHP, '#0ea5e9');
    }
    for (let i = 0; i < G.balls.length; i++) {
      const b = G.balls[i];
      if (b.k === 'l') {
        ctx.strokeStyle = 'rgba(239,68,68,.6)'; ctx.lineWidth = 2; ctx.setLineDash([5, 5]);
        ctx.beginPath(); ctx.arc(b.tx, b.ty, 30, 0, Math.PI * 2); ctx.stroke(); ctx.setLineDash([]);
      }
    }
    drawPlayer(G.opp, false);
    drawPlayer(G.me, true);
    for (let i = 0; i < G.balls.length; i++) {
      const b = G.balls[i];
      let by = b.y, r = 5;
      if (b.k === 'l') { const p = Math.min(1, b.t / b.dur); by = b.y - Math.sin(p * Math.PI) * 70; r = 7; }
      ctx.fillStyle = '#fff'; ctx.strokeStyle = '#6aa0ff'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(b.x, by, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    }
    ctx.textAlign = 'center';
    for (let i = 0; i < G.fx.length; i++) {
      const f = G.fx[i], p = f.t / 0.9;
      if (f.puff) {
        ctx.fillStyle = 'rgba(255,255,255,' + (0.8 * (1 - p)) + ')';
        ctx.beginPath(); ctx.arc(f.x, f.y, 8 + 22 * p, 0, Math.PI * 2); ctx.fill();
      } else {
        ctx.globalAlpha = 1 - p; ctx.fillStyle = f.color; ctx.font = 'bold 15px system-ui, sans-serif';
        ctx.fillText(f.text, f.x, f.y - 26 * p); ctx.globalAlpha = 1;
      }
    }
    if (blizzard(G.t)) {
      ctx.fillStyle = 'rgba(235,245,255,.22)'; ctx.fillRect(0, 0, W, H);
      ctx.strokeStyle = 'rgba(255,255,255,.85)'; ctx.lineWidth = 2;
      for (let i = 0; i < 70; i++) {
        const x = (i * 97 + G.t * 520) % (W + 60) - 30, y = (i * 53 + G.t * 330) % (H + 40) - 20;
        ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 16, y + 7); ctx.stroke();
      }
      ctx.fillStyle = '#1d4ed8'; ctx.font = 'bold 16px system-ui, sans-serif'; ctx.textAlign = 'center';
      ctx.fillText("🌨️ BO'RON! Qor o'zi yig'ilyapti (+1 qor/s)", W / 2, 54);
    }
    ctx.fillStyle = 'rgba(255,255,255,.85)'; rr(8, 8, 220, 52, 10); ctx.fill();
    ctx.textAlign = 'left'; ctx.font = 'bold 13px system-ui, sans-serif'; ctx.fillStyle = '#1e3a8a';
    ctx.fillText('❤️ ' + G.me.hp + '/' + MAXHP, 16, 26);
    bar(76, 17, 140, 10, G.me.hp, MAXHP, '#22c55e', 'rgba(0,0,0,.2)');
    ctx.fillText('❄️ ' + G.me.snow + '/' + MAXSNOW, 16, 48);
    bar(76, 40, 140, 10, G.me.snow, MAXSNOW, '#38bdf8', 'rgba(0,0,0,.2)');
    ctx.fillStyle = 'rgba(255,255,255,.85)'; rr(W - 188, 8, 180, 34, 10); ctx.fill();
    ctx.fillStyle = '#7f1d1d'; ctx.font = 'bold 13px system-ui, sans-serif'; ctx.textAlign = 'left';
    ctx.fillText(G.opp.name + ': ' + G.opp.hp + '/' + MAXHP, W - 180, 22);
    bar(W - 180, 28, 164, 8, G.opp.hp, MAXHP, '#ef4444', 'rgba(0,0,0,.2)');
    if (!blizzard(G.t)) {
      ctx.fillStyle = 'rgba(30,58,138,.75)'; ctx.font = '12px system-ui, sans-serif'; ctx.textAlign = 'center';
      ctx.fillText("Keyingi bo'ron: " + Math.ceil(nextBlizzard(G.t)) + ' s', W / 2, 20);
    }
    if (G.flash > 0) { ctx.fillStyle = 'rgba(239,68,68,' + (G.flash * 1.2) + ')'; ctx.fillRect(0, 0, W, H); }
    if (!G.over) {
      ctx.strokeStyle = 'rgba(30,58,138,.8)'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(mouse.x, mouse.y, 9, 0, Math.PI * 2); ctx.moveTo(mouse.x - 14, mouse.y);
      ctx.lineTo(mouse.x + 14, mouse.y); ctx.moveTo(mouse.x, mouse.y - 14); ctx.lineTo(mouse.x, mouse.y + 14); ctx.stroke();
    }
  }

  function loop(ts) {
    const dt = Math.min(0.05, (ts - last) / 1000 || 0);
    last = ts;
    update(dt); draw();
    requestAnimationFrame(loop);
  }

  // ---------- Boshqaruv ----------
  function mpos(e) {
    const r = cv.getBoundingClientRect();
    mouse.x = (e.clientX - r.left) / r.width * W; mouse.y = (e.clientY - r.top) / r.height * H;
  }
  cv.addEventListener('mousemove', mpos);
  cv.addEventListener('mousedown', function (e) {
    mpos(e); mouse.down[e.button] = true; cv.focus(); e.preventDefault();
    if (e.button === 0) wantShoot = true;
    if (e.button === 2) wantLob = true;
  });
  window.addEventListener('mouseup', function (e) { mouse.down[e.button] = false; });
  cv.addEventListener('contextmenu', function (e) { e.preventDefault(); });
  window.addEventListener('keydown', function (e) {
    if (document.activeElement && document.activeElement.tagName === 'INPUT') return;
    const k = e.key.toLowerCase();
    keys[k] = true;
    if (k === 'q' && !e.repeat) wantWall = true;
    if (k === ' ' && !e.repeat) wantShoot = true;
    if (k === 'f' && !e.repeat) wantLob = true;
    if (k === ' ' || k.indexOf('arrow') === 0) e.preventDefault();
  });
  window.addEventListener('keyup', function (e) { keys[e.key.toLowerCase()] = false; });
  window.addEventListener('blur', function () { for (const k in keys) keys[k] = false; mouse.down = [false, false, false]; });

  function nick() {
    const v = ($('name').value || '').trim().slice(0, 12) || "O'yinchi";
    ME.name = v;
    try { localStorage.setItem('eafx_nick', v); } catch (e) {}
  }
  const CH = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  $('bBot').onclick = function () { nick(); startMatch('L', { id: 'bot', name: 'Bot 🤖' }, true); };
  $('bCreate').onclick = function () {
    nick(); let c = '';
    for (let i = 0; i < 4; i++) c += CH[Math.floor(Math.random() * CH.length)];
    connect(c, 'L');
  };
  $('bJoin').onclick = function () {
    nick();
    const c = ($('code').value || '').trim().toUpperCase();
    if (c.length !== 4) { setStatus('4 belgili kodni kiriting'); return; }
    connect(c, 'R');
  };
  $('bCancel').onclick = function () { leave(); };
  $('bMenu').onclick = function () { if (G && !G.bot) sendRaw({ type: 'bye' }); leave(); };
  $('bAgain').onclick = function () {
    if (!G) return;
    if (G.bot) { startMatch('L', { id: 'bot', name: 'Bot 🤖' }, true); return; }
    G.myReady = true; sendRaw({ type: 'rematch' });
    $('bAgain').textContent = 'Raqib kutilmoqda...'; $('bAgain').disabled = true;
    if (G.oppReady) rematch();
  };

  window.__test = { get G() { return G; }, keys: keys, mouse: mouse, get net() { return net; } };
  requestAnimationFrame(loop);
})();
</script>
"""


def page(sb_url="", sb_key=""):
    html = (
        HTML.replace("__SB_SCRIPT__", SB_SCRIPT if (sb_url and sb_key) else "")
        .replace("__SB_URL__", json.dumps(sb_url or ""))
        .replace("__SB_KEY__", json.dumps(sb_key or ""))
    )
    components.html(html, height=800)
