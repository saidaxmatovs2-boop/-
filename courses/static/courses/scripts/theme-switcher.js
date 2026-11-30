function preferredTheme() {
  try { return localStorage.getItem('workshopTheme'); } catch { return null; }
}
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  document.querySelector('[data-theme-switch]')?.setAttribute('aria-pressed', String(theme === 'dark'));
}
setTheme(preferredTheme() || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
document.addEventListener('DOMContentLoaded', () => setTheme(document.documentElement.dataset.theme));
document.addEventListener('click', event => {
  if (!event.target.closest('[data-theme-switch]')) return;
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  setTheme(theme);
  try { localStorage.setItem('workshopTheme', theme); } catch {}
});
