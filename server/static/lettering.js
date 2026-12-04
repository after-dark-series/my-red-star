'use strict';
// Lettering is a screen overlay; toggling it never changes XML or render passes.
for (const workspace of document.querySelectorAll('[data-workspace]')) {
  const toggle = workspace.querySelector('[data-lettering-toggle]');
  const overlay = workspace.querySelector('[data-window-lettering]');
  if (!toggle || !overlay) continue;
  let visible = true;
  try { visible = sessionStorage.getItem('window-lettering-visible') !== 'false'; } catch {}
  function show() {
    overlay.setAttribute('visibility', visible ? 'visible' : 'hidden');
    toggle.setAttribute('aria-pressed', String(visible));
  }
  toggle.addEventListener('click', () => {
    visible = !visible;
    try { sessionStorage.setItem('window-lettering-visible', String(visible)); } catch {}
    show();
  });
  show();
}
