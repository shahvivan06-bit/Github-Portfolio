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
