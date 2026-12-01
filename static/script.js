(() => {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Live Houston clock
  const clock = document.getElementById("clock");
  if (clock) {
    const fmt = new Intl.DateTimeFormat("en-US", { timeZone: "America/Chicago", hour: "2-digit", minute: "2-digit", hour12: false });
    const tick = () => { clock.textContent = fmt.format(new Date()); };
    tick();
    setInterval(tick, 15000);
  }

  // Active section in nav
  const links = [...document.querySelectorAll(".bar nav a")];
  if ("IntersectionObserver" in window) {
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) links.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id));
      });
    }, { rootMargin: "-40% 0px -55% 0px" });
    links.forEach((a) => { const s = document.querySelector(a.getAttribute("href")); if (s) spy.observe(s); });

    // Gentle reveal for content blocks
    if (!reduced) {
      const targets = document.querySelectorAll(".figures, .big, .two, .ledger-head, .row, .case, .sk, .lists, .mega, .contact-row");
      const io = new IntersectionObserver((entries) => {
        entries.filter((en) => en.isIntersecting).forEach((en, i) => {
          en.target.style.transitionDelay = `${i * 60}ms`;
          en.target.classList.add("in");
          io.unobserve(en.target);
        });
      }, { threshold: 0.1 });
      targets.forEach((el) => { el.classList.add("rv"); io.observe(el); });
    }
  }

  // Pitch deck viewers: arrows, swipe, thumbnails, keyboard, full screen
  document.querySelectorAll(".deck").forEach((deck) => {
    const track = deck.querySelector(".deck-track");
    const n = deck.querySelectorAll(".deck-slide").length;
    const thumbs = [...deck.querySelectorAll(".deck-thumb")];
    const prev = deck.querySelector(".deck-prev"), next = deck.querySelector(".deck-next"), full = deck.querySelector(".deck-full");
    const countB = deck.querySelector(".deck-count b"), titleEl = deck.querySelector(".deck-title"), bar = deck.querySelector(".deck-progress i");
    let titles = [];
    try { titles = JSON.parse(deck.dataset.titles || "[]"); } catch (_) {}
    let cur = -1;

    const go = (i) => {
      i = Math.max(0, Math.min(n - 1, i));
      track.scrollTo({ left: i * track.clientWidth, behavior: reduced ? "auto" : "smooth" });
    };
    const update = (i) => {
      if (i === cur) return;
      cur = i;
      countB.textContent = String(i + 1).padStart(2, "0");
      if (titleEl) titleEl.textContent = titles[i] || "";
      if (bar) bar.style.width = `${((i + 1) / n) * 100}%`;
      prev.disabled = i === 0;
      next.disabled = i === n - 1;
      thumbs.forEach((t, k) => t.classList.toggle("on", k === i));
      const t = thumbs[i], box = t && t.parentElement;
      if (t && (t.offsetLeft < box.scrollLeft || t.offsetLeft + t.offsetWidth > box.scrollLeft + box.clientWidth)) {
        box.scrollTo({ left: t.offsetLeft - box.clientWidth / 2 + t.offsetWidth / 2, behavior: "smooth" });
      }
    };

    track.addEventListener("scroll", () => update(Math.round(track.scrollLeft / track.clientWidth)), { passive: true });
    prev.addEventListener("click", () => go(cur - 1));
    next.addEventListener("click", () => go(cur + 1));
    thumbs.forEach((t) => t.addEventListener("click", () => go(Number(t.dataset.i))));
    deck.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowRight") { go(cur + 1); ev.preventDefault(); }
      else if (ev.key === "ArrowLeft") { go(cur - 1); ev.preventDefault(); }
    });

    const canFull = document.fullscreenEnabled || document.webkitFullscreenEnabled;
    if (!canFull) full.hidden = true;
    else full.addEventListener("click", () => {
      if (document.fullscreenElement || document.webkitFullscreenElement) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
      else (deck.requestFullscreen || deck.webkitRequestFullscreen).call(deck);
    });
    const realign = () => track.scrollTo({ left: cur * track.clientWidth, behavior: "auto" });
    window.addEventListener("resize", realign);
    deck.closest("details")?.addEventListener("toggle", realign);
    ["fullscreenchange", "webkitfullscreenchange"].forEach((evt) => document.addEventListener(evt, () => { realign(); deck.focus({ preventScroll: true }); }));

    update(0);
  });
})();

// ============ Live market-style chart behind the hero ============
(() => {
  const hero = document.querySelector(".hero");
  const canvas = hero && hero.querySelector(".hero-canvas");
  const ctx = canvas && canvas.getContext && canvas.getContext("2d");
  if (!ctx) return;

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const INK = "236,231,219", SIG = "255,90,31", BG = "#0e0e0c";
  const MONO = '500 11px "IBM Plex Mono", ui-monospace, monospace';
  const STEP = 7;          // px between data points
  const TICK = 150;        // ms per new data point
  const PAD_R = 96;        // room for the price tag on the right

  let W = 0, H = 0, need = 0;
  let pts = [], v = 100, vel = 0, pending = 100;
  let lo = 95, hi = 105;   // smoothed y-scale
  let acc = 0, last = 0, running = false, onScreen = true;
  let mouse = null;

  // Random walk with gentle mean reversion, so it looks like a live price.
  const next = () => {
    vel = vel * 0.82 + (Math.random() - 0.5) * 0.95 + (100 - v) * 0.012;
    v += vel;
    return v;
  };

  const resize = () => {
    const r = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = r.width; H = r.height;
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    measureBand();
    need = Math.ceil((W - PAD_R) / STEP) + 3;
    if (!pts.length) { for (let i = 0; i < need; i++) pts.push(next()); pending = next(); }
    while (pts.length < need) pts.unshift(pts[0]);
    if (pts.length > need) pts = pts.slice(-need);
    if (!running) draw(0, performance.now());
  };

  // The chart lives between the middle of the name and the divider below it.
  let bandTop = 0, bandBot = 0;
  const measureBand = () => {
    const c = canvas.getBoundingClientRect();
    const nameEl = hero.querySelector(".name"), gridEl = hero.querySelector(".hero-grid");
    if (nameEl && gridEl) {
      const nr = nameEl.getBoundingClientRect(), gr = gridEl.getBoundingClientRect();
      bandTop = nr.top - c.top + nr.height * 0.3;
      bandBot = gr.top - c.top - 12;
    }
    if (!(bandBot - bandTop > 40)) { bandTop = H * 0.3; bandBot = H * 0.9; }
  };
  const band = () => ({ top: bandTop, bot: bandBot });
  const yOf = (val) => { const b = band(); return b.bot - ((val - lo) / (hi - lo || 1)) * (b.bot - b.top); };
  const valOf = (y) => { const b = band(); return lo + ((b.bot - y) / (b.bot - b.top)) * (hi - lo); };
  const fmtTime = (ms) => new Date(ms).toLocaleTimeString("en-US", { hour12: false });

  const tag = (text, x, y, fill, color, align) => {
    ctx.font = MONO;
    const w = ctx.measureText(text).width + 12, h = 18;
    const bx = align === "right" ? x - w : align === "center" ? x - w / 2 : x;
    ctx.fillStyle = fill; ctx.fillRect(bx, y - h / 2, w, h);
    ctx.fillStyle = color; ctx.textBaseline = "middle"; ctx.fillText(text, bx + 6, y + 0.5);
  };

  function draw(p, now) {
    ctx.clearRect(0, 0, W, H);
    const n = pts.length, headX = W - PAD_R;
    const xOf = (i) => headX - (n - 1 - i) * STEP - p * STEP;
    const headV = pts[n - 1] + (pending - pts[n - 1]) * p;

    // Ease the y-scale toward the visible range so it never jumps.
    let mn = Infinity, mx = -Infinity;
    for (const val of pts) { if (val < mn) mn = val; if (val > mx) mx = val; }
    const padV = (mx - mn) * 0.25 + 0.5;
    lo += (mn - padV - lo) * 0.05; hi += (mx + padV - hi) * 0.05;

    // Faint grid; vertical lines scroll with the data.
    ctx.lineWidth = 1;
    ctx.strokeStyle = `rgba(${INK},0.035)`;
    ctx.beginPath();
    const shift = ((performance.now() / TICK) * STEP) % 96;
    for (let x = W - shift; x > 0; x -= 96) { ctx.moveTo(Math.round(x) + 0.5, 0); ctx.lineTo(Math.round(x) + 0.5, H); }
    for (let y = 64; y < H; y += 64) { ctx.moveTo(0, y + 0.5); ctx.lineTo(W, y + 0.5); }
    ctx.stroke();

    // Area under the line.
    const grad = ctx.createLinearGradient(0, band().top, 0, Math.min(H, band().bot + 60));
    grad.addColorStop(0, `rgba(${SIG},0.07)`); grad.addColorStop(1, `rgba(${SIG},0)`);
    ctx.beginPath();
    ctx.moveTo(xOf(0), yOf(pts[0]));
    for (let i = 1; i < n; i++) ctx.lineTo(xOf(i), yOf(pts[i]));
    ctx.lineTo(headX, yOf(headV));
    const floor = Math.min(H, band().bot + 60);
    ctx.lineTo(headX, floor); ctx.lineTo(xOf(0), floor); ctx.closePath();
    ctx.fillStyle = grad; ctx.fill();

    // The price line.
    ctx.beginPath();
    ctx.moveTo(xOf(0), yOf(pts[0]));
    for (let i = 1; i < n; i++) ctx.lineTo(xOf(i), yOf(pts[i]));
    ctx.lineTo(headX, yOf(headV));
    ctx.strokeStyle = `rgba(${INK},0.26)`; ctx.lineWidth = 1.5; ctx.lineJoin = "round"; ctx.stroke();

    // Live head: dashed level line, pulsing dot, price tag.
    const hy = yOf(headV);
    ctx.setLineDash([3, 4]);
    ctx.strokeStyle = `rgba(${SIG},0.35)`; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(headX, hy); ctx.lineTo(W, hy); ctx.stroke();
    ctx.setLineDash([]);
    const pulse = (now % 1600) / 1600;
    ctx.beginPath(); ctx.arc(headX, hy, 3 + pulse * 12, 0, Math.PI * 2);
    ctx.strokeStyle = `rgba(${SIG},${0.5 * (1 - pulse)})`; ctx.stroke();
    ctx.beginPath(); ctx.arc(headX, hy, 3, 0, Math.PI * 2);
    ctx.fillStyle = `rgb(${SIG})`; ctx.fill();
    const chg = ((headV - pts[0]) / pts[0]) * 100;
    tag(`${headV.toFixed(2)} ${chg >= 0 ? "▲" : "▼"}${Math.abs(chg).toFixed(2)}%`, W - 4, hy, `rgba(${SIG},0.92)`, BG, "right");

    // Trading-style crosshair that follows the mouse.
    if (mouse) {
      const { x, y } = mouse;
      ctx.setLineDash([2, 4]); ctx.strokeStyle = `rgba(${INK},0.22)`; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x + 0.5, 0); ctx.lineTo(x + 0.5, H); ctx.moveTo(0, y + 0.5); ctx.lineTo(W, y + 0.5); ctx.stroke();
      ctx.setLineDash([]);
      // Snap to the nearest data point under the cursor.
      const i = Math.round(n - 1 - (headX - p * STEP - x) / STEP);
      if (i >= 0 && i < n) {
        const px = xOf(i), py = yOf(pts[i]);
        ctx.beginPath(); ctx.arc(px, py, 3.5, 0, Math.PI * 2);
        ctx.fillStyle = `rgb(${SIG})`; ctx.fill();
        tag(pts[i].toFixed(2), px + 10, py - 14, `rgba(${INK},0.9)`, BG, "left");
      }
      const t = now - ((headX - x) / STEP) * TICK;
      tag(fmtTime(Math.min(t, Date.now())), x, H - 14, "rgba(20,20,18,0.95)", `rgb(${INK})`, "center");
      tag(valOf(y).toFixed(2), W - 4, y, "rgba(20,20,18,0.95)", `rgb(${INK})`, "right");
    }
  }

  function frame(now) {
    if (!running) return;
    const dt = Math.min(now - last, 100);
    last = now; acc += dt;
    while (acc >= TICK) {
      acc -= TICK;
      pts.push(pending); pending = next();
      if (pts.length > need) pts.shift();
    }
    draw(acc / TICK, now);
    requestAnimationFrame(frame);
  }
  const start = () => {
    if (running || reduced || !onScreen || document.hidden) return;
    running = true; last = performance.now(); requestAnimationFrame(frame);
  };
  const stop = () => { running = false; };

  // Crosshair on mouse only (touch scrolling stays untouched).
  hero.addEventListener("pointermove", (ev) => {
    if (ev.pointerType !== "mouse") return;
    const r = canvas.getBoundingClientRect();
    mouse = { x: ev.clientX - r.left, y: ev.clientY - r.top };
    if (!running) draw(acc / TICK, performance.now());
  });
  hero.addEventListener("pointerleave", () => { mouse = null; if (!running) draw(acc / TICK, performance.now()); });

  // Only animate while the hero is visible and the tab is active.
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([en]) => { onScreen = en.isIntersecting; onScreen ? start() : stop(); }).observe(hero);
  }
  document.addEventListener("visibilitychange", () => (document.hidden ? stop() : start()));
  window.addEventListener("resize", resize);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(resize);
  resize();
  start();
})();

// ============ Terminal-style "decode" text effect ============
(() => {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&/+";
  const textNodes = (el) => {
    const out = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) if (w.currentNode.nodeValue.trim()) out.push(w.currentNode);
    return out;
  };
  const scramble = (el, dur = 650) => {
    if (el.dataset.scr === "1") return;
    el.dataset.scr = "1";
    const nodes = textNodes(el), orig = nodes.map((n) => n.nodeValue), t0 = performance.now();
    const step = (now) => {
      const t = Math.min((now - t0) / dur, 1);
      nodes.forEach((n, i) => {
        const o = orig[i], shown = Math.floor(t * o.length);
        let s = "";
        for (let k = 0; k < o.length; k++) {
          const ch = o[k];
          s += k < shown || /[\s·()\/,.&-]/.test(ch) ? ch : CHARS[(Math.random() * CHARS.length) | 0];
        }
        n.nodeValue = s;
      });
      if (t < 1) requestAnimationFrame(step);
      else { nodes.forEach((n, i) => (n.nodeValue = orig[i])); el.dataset.scr = ""; }
    };
    requestAnimationFrame(step);
  };

  // Menu links decode on hover.
  document.querySelectorAll(".bar nav a").forEach((a) =>
    a.addEventListener("mouseenter", () => scramble(a, 450)));

  // Section labels, project badges and hero meta decode as they scroll into view.
  const targets = document.querySelectorAll(".hero-meta > span, .sec-side .label, .case .badge, .contact .label, .certs > .k");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => { if (en.isIntersecting) { scramble(en.target); io.unobserve(en.target); } });
    }, { threshold: 0.6 });
    targets.forEach((el) => io.observe(el));
  }
})();
