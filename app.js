/* ============================================================
   AEGIS UI/UX — Main Application Controller & Boot Coordinator
   ============================================================ */
'use strict';

const LAYERS = {
  overview: vOverview,
  network: vNetwork,
  timeline: vTimeline,
  map: vMap,
  evidence: vEvidence,
  flash: vFlash,
  deep: vDeep,
  admin: (typeof vAdmin === 'function' ? vAdmin : () => {})
};

/**
 * Route navigation to active layer.
 */
function enter() {
  $$('#rail .rbtn').forEach(b => b.classList.toggle('on', b.dataset.l === S.layer));
  const w = $('#work');
  if (!w) return;
  w.innerHTML = skel(6);

  const stamp = ++S._nav;
  const fn = LAYERS[S.layer] || vOverview;
  Promise.resolve(fn(w)).catch(err => {
    if (S._nav !== stamp) return;
    const cur = $('#work') || w;
    cur.innerHTML = `<div class="pad"><div class="panel"><div class="pb">
      <div class="pill alert"><span class="dot"></span>LAYER ERROR</div>
      <p style="margin-top:10px;color:var(--ink-2);font-size:13px">${esc(String(err)).slice(0, 300)}</p>
    </div></div></div>`;
  });
}

/**
 * Initialize application shell, data provider, and case selection gate.
 */
async function boot() {
  initCaseSwitcher();

  const drawerClose = $('#drawerClose');
  if (drawerClose) {
    drawerClose.addEventListener('click', closeDrawer);
  }

  $$('#rail .rbtn').forEach(b => b.addEventListener('click', () => {
    S.layer = b.dataset.l;
    enter();
  }));

  // Query health and corpora via DataAdapter
  const h = await DataAdapter.getHealth();
  S.llm = (h.llm || '').includes('configured');
  S.records = h.records || 31832;

  const corps = await DataAdapter.getCorpora();
  if (Array.isArray(corps) && corps.length) {
    CASES = corps;
    window.CASES = CASES;
  }

  // Populate Gate Case Picker
  const cp = $('#casePick');
  if (cp) {
    cp.innerHTML = CASES.map(c => `
      <button class="casecard" data-case="${c.key}" aria-label="Open ${esc(c.name)}">
        <div class="cid">${esc(c.scope)}</div>
        <div class="cname">${esc(c.name)}</div>
        <div class="cdesc">${esc(c.desc)}</div>
        <div class="cmeta">
          <div><div class="n">${fmtN(c.total_records || 0)}</div><div class="l">Records</div></div>
          <div><div class="n">${S.llm ? 'AI + DET' : 'DETERMINISTIC'}</div><div class="l">Engine</div></div>
          <div><div class="n">${esc(c.division)}</div><div class="l">Unit</div></div>
        </div>
        <div class="go">OPEN INVESTIGATION →</div>
      </button>`).join('');

    $$('#casePick .casecard').forEach(b => b.addEventListener('click', () => {
      S.case = b.dataset.case;
      $('#gate').classList.add('gone');
      $('#app').classList.add('on');
      paintCaseBar();
      buildCaseMenu();
      enter();
    }));
  }

  // Top header status badges
  const ssRec = $('#ssRec');
  if (ssRec) ssRec.textContent = fmtN(S.records) + ' RECORDS';
  const ssLLM = $('#ssLLM');
  if (ssLLM) ssLLM.style.display = S.llm ? '' : 'none';
  const ssDet = $('#ssDet');
  if (ssDet) ssDet.style.display = S.llm ? 'none' : '';
}

if (typeof window !== 'undefined') {
  window.LAYERS = LAYERS;
  window.enter = enter;
  window.boot = boot;
}

// Lifecycle boot
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}
