(() => {
  const root = document.documentElement;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Theme toggle (remembered per browser)
  document.querySelector(".theme-toggle")?.addEventListener("click", () => {
    const next = root.dataset.theme === "light" ? "dark" : "light";
    root.dataset.theme = next;
    try { localStorage.setItem("theme", next); } catch (_) {}
  });

  // Nav border on scroll + active section highlight
  const nav = document.querySelector(".nav");
  const onScroll = () => nav.classList.toggle("scrolled", window.scrollY > 10);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  const links = [...document.querySelectorAll(".nav nav a")];
  const sections = links.map((a) => document.querySelector(a.getAttribute("href"))).filter(Boolean);
  if ("IntersectionObserver" in window) {
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) {
          links.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id));
        }
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    sections.forEach((s) => spy.observe(s));

    // Reveal on scroll
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) { en.target.classList.add("visible"); io.unobserve(en.target); }
      });
    }, { threshold: 0.12 });
    document.querySelectorAll(".reveal").forEach((el) => io.observe(el));
  } else {
    root.classList.add("no-js");
  }

  // Spotlight follow on project cards
  document.querySelectorAll(".project").forEach((card) => {
    card.addEventListener("pointermove", (ev) => {
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${ev.clientX - r.left}px`);
      card.style.setProperty("--my", `${ev.clientY - r.top}px`);
    });
  });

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
    let delay = deleting ? 35 : 70;
    if (!deleting && len === roles[i].length) { deleting = true; delay = 2000; }
    if (!deleting && len === 0) delay = 300;
    setTimeout(tick, delay);
  };
  setTimeout(tick, 2200);
})();
