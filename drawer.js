/* ============================================================
   AEGIS UI/UX — Slide-Out Raw Record Drawer Component
   ============================================================ */
'use strict';

function closeDrawer() {
  const d = $('#drawer');
  if (d) d.classList.remove('open');
}

/**
 * Open the raw record drawer and fetch evidence bundle for an entity or record.
 * @param {string} id - Identifier to inspect
 * @param {string} [label] - Optional header label
 */
async function openEvidence(id, label) {
  const title = $('#drawerTitle');
  const body = $('#drawerBody');
  const drawer = $('#drawer');
  const seal = $('#drawerSeal');

  if (title) title.textContent = String(id).replace(/^SYN-/, '');
  if (body) {
    body.innerHTML = `<div class="sk" style="height:14px;margin:8px 0"></div>
      <div class="sk" style="height:14px;margin:8px 0;width:80%"></div>
      <div class="sk" style="height:14px;margin:8px 0;width:60%"></div>`;
  }
  if (drawer) drawer.classList.add('open');

  const ec = await DataAdapter.getEntityEvidence(S.case, id);
  let html = '';

  if (!ec || ec.error) {
    html = `<div class="kv"><span class="k">record_id</span><span class="v">${esc(id)}</span></div>
      <div class="kv"><span class="k">status</span><span class="v faint">not indexed as an entity card</span></div>
      <p class="dim" style="margin-top:14px;font-size:12.5px">This identifier appears in the case timeline
      and relationship evidence. It is not the root of a person-level evidence bundle.</p>`;
    if (seal) {
      seal.className = 'pill warn';
      seal.innerHTML = '<span class="dot"></span>NOT INDEXED';
    }
  } else {
    if (seal) {
      seal.className = 'pill ok';
      seal.innerHTML = '<span class="dot"></span>VERIFIED';
    }
    const kv = (k, v) => `<div class="kv"><span class="k">${esc(k)}</span><span class="v">${esc(v == null ? '—' : v)}</span></div>`;
    html = kv('entity_id', ec.person_id || id)
      + kv('name', ec.name || '—')
      + kv('aliases', (ec.aliases || []).join(', ') || 'none')
      + kv('in_documents', ec.appears_in_documents ? 'yes' : 'no')
      + kv('call_records', (ec.communication || {}).count || 0)
      + kv('transactions', (ec.financial || {}).count || 0)
      + kv('documents', (ec.documents || {}).count || 0)
      + kv('movement_events', (ec.movement || {}).count || 0);

    const docs = ((ec.documents || {}).records || []).slice(0, 3);
    if (docs.length) {
      html += `<div class="h mono" style="margin-top:16px;font-size:9.5px;
        letter-spacing:.18em;text-transform:uppercase;color:var(--ink-3)">DOCUMENT MENTIONS</div>` +
        docs.map(d => `<div class="kv"><span class="k">${esc(d.type || 'doc')}</span>
          <span class="v">${esc(String(d.snippet || d.title || '').slice(0, 110))}</span></div>`).join('');
    }
    html += `<details class="det"><summary>RAW RECORD (JSON)</summary><pre>${esc(JSON.stringify(ec, null, 1))}</pre></details>`;
  }
  if (body) body.innerHTML = html;
}

if (typeof window !== 'undefined') {
  window.closeDrawer = closeDrawer;
  window.openEvidence = openEvidence;
}
