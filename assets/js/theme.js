(() => {
  const root = document.documentElement;
  const media = window.matchMedia("(prefers-color-scheme: dark)");

  const systemTheme = () => (media.matches ? "dark" : "light");
  let currentTheme = systemTheme();
  let transitionTimer;

  const themeColors = {
    light: document.documentElement.dataset.layout === "notebook" ? "#faf9f6" : "#ffffff",
    dark: document.documentElement.dataset.layout === "notebook" ? "#272727" : "#0f1115",
  };

  const updateThemeColor = (theme) => {
    const color = themeColors[theme] || themeColors.light;
    root.style.backgroundColor = "var(--color-bg)";
    if (document.body) document.body.style.backgroundColor = "var(--color-bg)";

    document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => {
      meta.content = color;
    });

    let managedMeta = document.querySelector('meta[name="theme-color"][data-theme-managed]');
    if (managedMeta) managedMeta.remove();
    managedMeta = document.createElement("meta");
    managedMeta.name = "theme-color";
    managedMeta.content = color;
    managedMeta.dataset.themeManaged = "";
    document.head.append(managedMeta);
  };

  const applyTheme = (theme) => {
    if (root.dataset.theme && currentTheme !== theme) {
      clearTimeout(transitionTimer);
      root.dataset.themeTransition = "";
      transitionTimer = setTimeout(() => delete root.dataset.themeTransition, 450);
    }
    currentTheme = theme;
    root.dataset.theme = theme;
    const active = currentTheme;
    root.dataset.themeActive = active;
    updateThemeColor(active);

    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      const nextTheme = active === "dark" ? "light" : "dark";
      button.setAttribute("aria-pressed", active === "dark" ? "true" : "false");
      button.setAttribute("aria-label", `Switch to ${nextTheme} mode`);
    });
  };

  applyTheme(systemTheme());

  const createThemeToggle = () => {
    const button = document.createElement("button");
    button.className = "theme-toggle";
    button.type = "button";
    button.dataset.themeToggle = "";
    button.dataset.slot = "button";
    button.dataset.variant = "ghost";
    button.dataset.size = "icon-sm";
    button.setAttribute("aria-label", "Switch color mode");
    button.setAttribute("aria-pressed", "false");
    button.innerHTML = `
      <span class="theme-toggle__option theme-toggle__light">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false">
          <circle cx="12" cy="12" r="4"></circle>
          <path d="M12 2v2"></path>
          <path d="M12 20v2"></path>
          <path d="M4.93 4.93l1.41 1.41"></path>
          <path d="M17.66 17.66l1.41 1.41"></path>
          <path d="M2 12h2"></path>
          <path d="M20 12h2"></path>
          <path d="M4.93 19.07l1.41-1.41"></path>
          <path d="M17.66 6.34l1.41-1.41"></path>
        </svg>
      </span>
      <span class="theme-toggle__option theme-toggle__dark">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false">
          <path d="M21 12.79A9 9 0 1 1 11.21 3A7 7 0 0 0 21 12.79Z"></path>
        </svg>
      </span>
    `;
    const slot = document.querySelector("[data-theme-toggle-slot]");
    if (slot) {
      slot.replaceWith(button);
    } else {
      button.classList.add("theme-toggle--fixed");
      document.body.prepend(button);
    }
    return button;
  };

  const init = () => {
    if (!document.querySelector("[data-theme-toggle]")) {
      createThemeToggle();
    }

    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      button.addEventListener("click", () => {
        applyTheme(currentTheme === "dark" ? "light" : "dark");
        if (currentTheme === "dark" && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
          import("./sun.js").then(({ animateSun }) => animateSun(button)).catch(() => {
            // The inline icon also works offline if the optional player is unavailable.
          });
        }
      });
    });
    applyTheme(systemTheme());
    const header = document.querySelector('.site-header, .subpage-topbar');
    if (header) {
      const measureHeader = () => {
        const height = Math.ceil(header.getBoundingClientRect().height);
        root.style.setProperty('--fixed-header-height', `${height}px`);
        root.style.scrollPaddingTop = `${height + 24}px`;
      };
      measureHeader();
      if ('ResizeObserver' in window) new ResizeObserver(measureHeader).observe(header);
      window.addEventListener('resize', measureHeader, { passive: true });
    }
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }

  if (media.addEventListener) {
    media.addEventListener("change", () => {
      applyTheme(systemTheme());
    });
  }
})();
