/* ============================================================
   AEGIS UI/UX — Case Switcher & Dropdown Component
   ============================================================ */
'use strict';

/**
 * Update the case name displayed in the top shell bar.
 */
function paintCaseBar() {
  const c = byKey(S.case);
  const cb = $('#caseBtnVal');
  if (cb) cb.textContent = c.name;
}

/**
 * Re-render the dropdown menu items based on available corpora.
 */
function buildCaseMenu() {
  const menu = $('#caseMenu');
  if (!menu) return;
  menu.innerHTML = CASES.map(c => `
    <button role="menuitem" data-case="${c.key}" class="${c.key === S.case ? 'on' : ''}">
      <div class="m-name">${esc(c.name)}</div>
      <div class="m-sub">${esc(c.scope)} · ${esc(c.division)}</div>
    </button>`).join('');

  $$('#caseMenu button').forEach(b => b.addEventListener('click', () => {
    if (b.dataset.case === S.case) {
      $('#caseMenu').classList.remove('open');
      return;
    }
    S.case = b.dataset.case;
    S.focus = null;
    S.integrity = null;
    if (typeof EV !== 'undefined') EV.rows = []; // Clear evidence cache on switch
    $('#caseMenu').classList.remove('open');
    const caseBtn = $('#caseBtn');
    if (caseBtn) caseBtn.setAttribute('aria-expanded', 'false');
    paintCaseBar();
    buildCaseMenu();
    enter();
    toast('Switched case — all layers refreshed');
  }));
}

/**
 * Initialize event listeners for the case selector.
 */
function initCaseSwitcher() {
  const caseBtn = $('#caseBtn');
  if (caseBtn) {
    caseBtn.addEventListener('click', e => {
      e.stopPropagation();
      const m = $('#caseMenu');
      if (!m) return;
      const open = m.classList.toggle('open');
      caseBtn.setAttribute('aria-expanded', String(open));
    });
  }

  document.addEventListener('click', e => {
    if (!e.target.closest('#caseMenu') && !e.target.closest('#caseBtn')) {
      const m = $('#caseMenu');
      if (m) m.classList.remove('open');
      const caseBtn = $('#caseBtn');
      if (caseBtn) caseBtn.setAttribute('aria-expanded', 'false');
    }
  });

  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      const m = $('#caseMenu');
      if (m) m.classList.remove('open');
      const caseBtn = $('#caseBtn');
      if (caseBtn) caseBtn.setAttribute('aria-expanded', 'false');
      closeDrawer();
    }
  });
}

if (typeof window !== 'undefined') {
  window.paintCaseBar = paintCaseBar;
  window.buildCaseMenu = buildCaseMenu;
  window.initCaseSwitcher = initCaseSwitcher;
}
