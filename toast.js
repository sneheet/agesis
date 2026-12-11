/* ============================================================
   AEGIS UI/UX — Toast Notification Component
   ============================================================ */
'use strict';

/**
 * Display a temporary status toast in the lower center screen.
 * @param {string} msg - Message to display
 */
function toast(msg) {
  const t = $('#toast');
  if (!t) return;
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toast._h);
  toast._h = setTimeout(() => t.classList.remove('show'), 2400);
}

if (typeof window !== 'undefined') {
  window.toast = toast;
}
