/* ============================================================
   AEGIS UI/UX — Core Utilities, Formatting & State Store
   ============================================================ */
'use strict';

const $ = s => document.querySelector(s);
const $$ = s => Array.from(document.querySelectorAll(s));
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtINR = n => !+n ? '—' : '₹' + (+n).toLocaleString('en-IN');
const fmtN = n => (n == null || isNaN(+n)) ? '—' : (+n).toLocaleString('en-IN');
const pct = v => (v == null || isNaN(+v)) ? '—' : Math.round((+v) * 100) + '%';
const short = id => String(id || '').replace(/^SYN-/, '');

// Core application state
const S = {
  case: 'jhalawar',
  layer: 'overview',
  llm: false,
  records: 0,
  focus: null,
  ctx: 'graph',
  integrity: null,
  _nav: 0
};

// Active case definitions populated at boot
let CASES = [];
const byKey = k => CASES.find(c => c.key === k) || CASES[0] || { key: k, name: k, scope: '', division: '' };

/**
 * Generate shimmering skeleton loader HTML placeholders.
 * @param {number} lines
 * @returns {string}
 */
function skel(lines = 5) {
  let h = '<div class="pad">';
  for (let i = 0; i < lines; i++) {
    h += `<div class="sk" style="height:12px;margin:10px 0;width:${[97, 90, 94, 82, 72, 88][i % 6]}%"></div>`;
  }
  return h + '</div>';
}

// Global exports
if (typeof window !== 'undefined') {
  window.$ = $;
  window.$$ = $$;
  window.esc = esc;
  window.fmtINR = fmtINR;
  window.fmtN = fmtN;
  window.pct = pct;
  window.short = short;
  window.S = S;
  window.CASES = CASES;
  window.byKey = byKey;
  window.skel = skel;
}
