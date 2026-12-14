const themeQuery = matchMedia('(prefers-color-scheme: dark)');
const themeKey = 'ui-design-demo-theme';
const themeButtons = document.querySelectorAll('.theme-switch button');
const themes = ['light', 'dark', 'system'];
let theme = 'light';

try {
  const saved = localStorage.getItem(themeKey);
  if (themes.includes(saved)) theme = saved;
} catch {}

function applyTheme() {
  const resolved = theme === 'system' ? (themeQuery.matches ? 'dark' : 'light') : theme;
  document.documentElement.dataset.theme = resolved;
  for (const button of themeButtons) {
    button.setAttribute('aria-pressed', String(button.dataset.t === theme));
  }
}

for (const button of themeButtons) {
  button.addEventListener('click', () => {
    theme = button.dataset.t;
    try { localStorage.setItem(themeKey, theme); } catch {}
    applyTheme();
  });
}

themeQuery.addEventListener('change', applyTheme);
applyTheme();
