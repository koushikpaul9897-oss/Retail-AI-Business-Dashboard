(function () {
  const STORAGE_KEY = "meridian_bi_theme";

  function applyTheme(theme) {
    const resolved = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", resolved);
    localStorage.setItem(STORAGE_KEY, resolved);
    const label = document.getElementById("themeLabel");
    if (label) {
      label.textContent = resolved === "dark" ? "Light Mode" : "Dark Mode";
    }
    window.dispatchEvent(new CustomEvent("themechange", { detail: { theme: resolved } }));
  }

  function initTheme() {
    const saved = localStorage.getItem(STORAGE_KEY) || "light";
    applyTheme(saved);
    const btn = document.getElementById("themeToggle");
    if (btn) {
      btn.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-theme");
        applyTheme(current === "dark" ? "light" : "dark");
      });
    }
  }

  function getChartColors() {
    const dark = document.documentElement.getAttribute("data-theme") === "dark";
    return {
      primary: dark ? "#818cf8" : "#4f46e5",
      secondary: dark ? "#38bdf8" : "#0ea5e9",
      tertiary: dark ? "#34d399" : "#10b981",
      danger: dark ? "#fb7185" : "#e11d48",
      muted: dark ? "rgba(129, 140, 248, 0.22)" : "rgba(79, 70, 229, 0.14)",
      grid: dark ? "rgba(148, 163, 184, 0.12)" : "rgba(15, 23, 42, 0.07)",
      text: dark ? "#94a3b8" : "#475569",
      palette: dark
        ? ["#818cf8", "#38bdf8", "#34d399", "#fbbf24", "#c084fc", "#fb7185"]
        : ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#8b5cf6", "#e11d48"],
    };
  }

  window.ThemeManager = { initTheme, applyTheme, getChartColors };
})();
