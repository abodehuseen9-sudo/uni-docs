/**
 * theme.js — Dark / light mode toggle with localStorage persistence.
 */
(function () {
  'use strict';

  const THEME_KEY = 'uni-doc-theme';
  const root = document.documentElement;

  /** Apply a theme ('dark' or 'light') to the document. */
  function applyTheme(theme) {
    root.setAttribute('data-theme', theme);
    localStorage.setItem(THEME_KEY, theme);
    // Update toggle button icon if present
    const btn = document.getElementById('theme-toggle');
    if (btn) {
      btn.innerHTML = theme === 'dark'
        ? '<i class="bi bi-sun-fill"></i>'
        : '<i class="bi bi-moon-fill"></i>';
      btn.setAttribute('title', theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
    }
    // Notify charts and other components to repaint for the new theme
    window.dispatchEvent(new CustomEvent('themechange', { detail: { theme } }));
  }

  /** Toggle between dark and light. */
  function toggleTheme() {
    const current = root.getAttribute('data-theme') || 'light';
    applyTheme(current === 'dark' ? 'light' : 'dark');
  }

  // On load: restore saved preference or default to dark
  const saved = localStorage.getItem(THEME_KEY);
  applyTheme(saved === 'light' ? 'light' : 'dark');

  // Expose globally so the toggle button onclick can call it
  window.toggleTheme = toggleTheme;
})();
