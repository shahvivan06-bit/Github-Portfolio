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
})();
