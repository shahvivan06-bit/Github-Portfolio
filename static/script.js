(() => {
  const root = document.documentElement;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Scroll progress bar
  const bar = document.querySelector(".progress");
  const onScroll = () => {
    const max = root.scrollHeight - window.innerHeight;
    if (bar) bar.style.transform = `scaleX(${max > 0 ? window.scrollY / max : 0})`;
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Count-up numbers
  const countUp = (el) => {
    const to = parseInt(el.dataset.to, 10);
    if (reduced || !to) return;
    const start = performance.now(), dur = 1400;
    const step = (now) => {
      const t = Math.min((now - start) / dur, 1);
      el.textContent = Math.round(to * (1 - Math.pow(1 - t, 3)));
      if (t < 1) requestAnimationFrame(step);
    };
    el.textContent = "0";
    requestAnimationFrame(step);
  };

  if ("IntersectionObserver" in window) {
    // Reveal on scroll (staggered within a batch)
    const io = new IntersectionObserver((entries) => {
      entries.filter((en) => en.isIntersecting).forEach((en, i) => {
        en.target.style.transitionDelay = `${i * 80}ms`;
        en.target.classList.add("visible");
        en.target.querySelectorAll(".count").forEach(countUp);
        io.unobserve(en.target);
      });
    }, { threshold: 0.12 });
    document.querySelectorAll(".reveal").forEach((el) => io.observe(el));

    // Active nav link
    const links = [...document.querySelectorAll(".nav nav a")];
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) links.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id));
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    links.forEach((a) => { const s = document.querySelector(a.getAttribute("href")); if (s) spy.observe(s); });
  } else {
    root.classList.add("no-io");
  }

  // Subtle 3D tilt on the portrait
  const visual = document.querySelector(".hero-visual");
  const portrait = document.querySelector(".portrait");
  if (visual && portrait && !reduced && window.matchMedia("(hover: hover)").matches) {
    visual.addEventListener("pointermove", (ev) => {
      const r = visual.getBoundingClientRect();
      const x = (ev.clientX - r.left) / r.width - 0.5, y = (ev.clientY - r.top) / r.height - 0.5;
      portrait.style.transform = `perspective(800px) rotateY(${x * 10}deg) rotateX(${-y * 10}deg)`;
    });
    visual.addEventListener("pointerleave", () => { portrait.style.transform = ""; });
    portrait.style.transition = "transform .3s ease-out";
  }

  // Typing effect for roles
  const typed = document.querySelector(".typed");
  const out = typed?.querySelector(".typed-text");
  let roles = [];
  try { roles = JSON.parse(typed?.dataset.roles || "[]"); } catch (_) {}
  if (!out || roles.length < 2 || reduced) return;

  let i = 0, len = roles[0].length, deleting = true;
  const tick = () => {
    if (deleting) {
      len--;
      if (len <= 0) { deleting = false; i = (i + 1) % roles.length; }
    } else {
      len++;
    }
    out.textContent = roles[i].slice(0, Math.max(len, 0));
    let delay = deleting ? 30 : 65;
    if (!deleting && len === roles[i].length) { deleting = true; delay = 2000; }
    if (!deleting && len === 0) delay = 300;
    setTimeout(tick, delay);
  };
  setTimeout(tick, 2400);
})();
