document.addEventListener("DOMContentLoaded", () => {
  window.ThemeManager.initTheme();

  // 1. Frosted navbar border on scroll
  const navWrap = document.getElementById("landingNavWrap");
  const onScroll = () => {
    if (navWrap) navWrap.classList.toggle("scrolled", window.scrollY > 12);
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // 2. Smooth scroll-reveal via IntersectionObserver
  const reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.14 }
    );
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("visible"));
  }

  // 3. Animated preview bar growth
  function animateBars() {
    const bars = document.querySelectorAll("#previewBars .bar-mock");
    bars.forEach((bar) => bar.classList.remove("ready"));
    requestAnimationFrame(() => {
      bars.forEach((bar, i) => {
        setTimeout(() => bar.classList.add("ready"), 60 + i * 55);
      });
    });
  }
  setTimeout(animateBars, 320);

  // 4. Interactive hover readout on preview bars
  const readout = document.getElementById("barReadout");
  document.querySelectorAll("#previewBars .bar-mock").forEach((bar) => {
    const show = () => {
      if (readout) readout.textContent = `${bar.dataset.label} · ${bar.dataset.value}`;
    };
    bar.addEventListener("mouseenter", show);
    bar.addEventListener("focus", show);
  });
  const barGroup = document.getElementById("previewBars");
  if (barGroup && readout) {
    barGroup.addEventListener("mouseleave", () => {
      readout.textContent = "Hover a bar to inspect";
    });
  }

  // 5. Subtle count-up on preview metrics
  function animateCounts() {
    document.querySelectorAll(".preview-metric-val").forEach((el) => {
      const target = parseFloat(el.dataset.count || "0");
      const suffix = el.dataset.suffix || "";
      const decimals = el.dataset.decimals !== undefined ? parseInt(el.dataset.decimals, 10) : 1;
      const duration = 850;
      const start = performance.now();

      function tick(now) {
        const t = Math.min(1, (now - start) / duration);
        const eased = 1 - Math.pow(1 - t, 3);
        el.textContent = `${(target * eased).toFixed(decimals)}${suffix}`;
        if (t < 1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    });
  }
  setTimeout(animateCounts, 340);

  // 6. Interactive preview tab switcher
  const tabs = document.querySelectorAll(".preview-tab");
  const panels = document.querySelectorAll(".preview-panel");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const target = tab.dataset.preview;
      tabs.forEach((t) => {
        const active = t === tab;
        t.classList.toggle("active", active);
        t.setAttribute("aria-selected", String(active));
      });
      panels.forEach((p) => p.classList.toggle("active", p.id === `panel-${target}`));
      if (target === "overview") {
        animateBars();
        animateCounts();
      }
    });
  });

  // 7. Subtle cursor spotlight on feature cards
  document.querySelectorAll(".feature-card").forEach((card) => {
    card.addEventListener("mousemove", (e) => {
      const rect = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${e.clientX - rect.left}px`);
      card.style.setProperty("--my", `${e.clientY - rect.top}px`);
    });
  });
});
