/* ============================================================
   AEGIS UI/UX — Live Backend Data Adapter (aegis-adapter.js)
   Connects the UI to the real AEGIS FastAPI backend,
   preserving JWT cookie auth, RBAC, Neo4j, deterministic
   pipeline, and admin ledger endpoints.
   ============================================================ */
'use strict';

const AegisAdapter = (function() {
  const API_BASE = (typeof location !== 'undefined' && location.protocol.startsWith('http'))
    ? location.origin + '/api'
    : 'http://127.0.0.1:8123/api';

  // ------------------------------------------------------------------ Core Fetch
  async function authFetch(path, opts = {}) {
    const url = path.startsWith('http') ? path : (API_BASE + (path.startsWith('/') ? path : '/' + path));
    const ctrl = new AbortController();
    const timeoutMs = opts.timeout || 65000;
    const tid = setTimeout(() => ctrl.abort(), timeoutMs);

    const mergedOpts = Object.assign({
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      signal: ctrl.signal
    }, opts);

    try {
      let r = await fetch(url, mergedOpts);
      clearTimeout(tid);

      // Handle 401 Unauthorized -> Attempt transparent token refresh
      if (r.status === 401 && !path.includes('/auth/login') && !path.includes('/auth/refresh')) {
        try {
          const refreshRes = await fetch(API_BASE + '/auth/refresh', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' }
          });
          if (refreshRes.ok) {
            // Retry the original request with refreshed session cookie
            const retryCtrl = new AbortController();
            const retryTid = setTimeout(() => retryCtrl.abort(), timeoutMs);
            mergedOpts.signal = retryCtrl.signal;
            r = await fetch(url, mergedOpts);
            clearTimeout(retryTid);
          } else {
            if (typeof window !== 'undefined' && typeof window.showLogin === 'function') {
              window.showLogin('Session expired. Please sign in again.');
            }
          }
        } catch (refreshErr) {
          console.warn('Token refresh failed:', refreshErr);
        }
      }

      if (!r.ok) {
        let errDetail = '';
        try {
          const errJson = await r.json();
          errDetail = errJson.detail || errJson.error || JSON.stringify(errJson);
        } catch (e) {
          errDetail = await r.text().catch(() => '');
        }
        return { error: 'HTTP ' + r.status, status: r.status, detail: errDetail };
      }

      return await r.json();
    } catch (e) {
      clearTimeout(tid);
      const m = String(e);
      if (/abort/i.test(m)) {
        return { error: 'REQUEST_TIMED_OUT', detail: 'Backend request timed out after 65s.' };
      }
      return { error: 'NETWORK_UNREACHABLE', detail: 'AEGIS server unreachable at ' + API_BASE + '. ' + m };
    }
  }

  const authPost = (path, body) => authFetch(path, { method: 'POST', body: JSON.stringify(body || {}) });
  const authDelete = (path) => authFetch(path, { method: 'DELETE' });

  // ------------------------------------------------------------------ Known Corpus Metadata Map
  const CORPUS_REGISTRY = {
    jhalawar: {
      key: 'jhalawar',
      name: 'Jhalawar Interstate Human Trafficking',
      scope: 'CASE_A · CASE_B',
      division: 'Women Safety Division',
      desc: 'Origin-side recruitment and interstate transport network. Women Safety Division probe across two registered cases.'
    },
    redfort: {
      key: 'redfort',
      name: 'Red Fort / Terror Network',
      scope: 'CASE_P · CASE_T',
      division: 'Federal Agency Liaison',
      desc: 'Federal terror conspiracy — financial consolidation, foreign-training travel and communication analysis.'
    }
  };

  return {
    API_BASE,
    authFetch,
    authPost,
    authDelete,

    // Health
    async getHealth() {
      const h = await authFetch('/health');
      if (h && Array.isArray(h.corpora)) {
        h.corpora = h.corpora.filter(k => k !== 'bench');
      }
      return h;
    },

    // Corpora
    async getCorpora() {
      const res = await authFetch('/corpora');
      if (Array.isArray(res)) {
        return res
          .filter(c => c.key !== 'bench')
          .map(c => {
            const meta = CORPUS_REGISTRY[c.key] || {
              key: c.key,
              name: c.title || c.label || c.key.toUpperCase(),
              scope: c.label || c.key,
              division: 'Investigative Intelligence Division',
              desc: `Investigative case corpus with ${c.total_records || 0} records across ${Object.keys(c.tables || {}).length} tables.`
            };
            return Object.assign({}, meta, {
              total_records: c.total_records || 0,
              tables: c.tables || {}
            });
          });
      }
      return Object.values(CORPUS_REGISTRY);
    },

    // Graph
    async getCaseGraph(caseKey) {
      const res = await authFetch(`/${caseKey}/graph`);
      if (res && res.error) return res;
      return {
        metrics: res.metrics || {},
        nodes: res.nodes || [],
        edges: res.edges || []
      };
    },

    // Financial
    async getCaseFinancial(caseKey) {
      return await authFetch(`/${caseKey}/financial`);
    },

    // Timeline
    async getCaseTimeline(caseKey, limit = 200) {
      return await authFetch(`/${caseKey}/timeline?limit=${limit}`);
    },

    // Geo
    async getCaseGeo(caseKey) {
      return await authFetch(`/${caseKey}/geo`);
    },

    // Evidence
    async getEntityEvidence(caseKey, entityId) {
      return await authFetch(`/${caseKey}/evidence/${encodeURIComponent(entityId)}`);
    },

    // AI Investigator Query
    async submitQuery(caseKey, question, focusEntityId) {
      return await authPost('/query', {
        corpus: caseKey,
        question: question,
        focus: focusEntityId || null
      });
    },

    // Deep Analysis
    async runDeepAnalysis(caseKey, question) {
      return await authPost(`/${caseKey}/deep-analysis`, {
        question: question || ''
      });
    },

    // Neo4j Endpoints
    async getNeo4jSchema() {
      return await authFetch('/neo4j/schema');
    },

    async getNeo4jOverview() {
      return await authFetch('/neo4j/overview');
    },

    async queryNeo4j(query, mode = 'nl', corpus = 'jhalawar') {
      return await authPost('/neo4j/query', {
        query: query,
        mode: mode,
        corpus: corpus
      });
    },

    async getNeighborhood(caseKey, personId, depth = 1) {
      return await authFetch(`/${caseKey}/neighborhood/${encodeURIComponent(personId)}?depth=${depth}`);
    },

    // Authentication Endpoints
    async login(username, password) {
      return await authPost('/auth/login', { username, password });
    },

    async logout() {
      return await authPost('/auth/logout', {});
    },

    async getMe() {
      return await authFetch('/auth/me');
    },

    async refreshToken() {
      return await authPost('/auth/refresh', {});
    },

    async changePassword(oldPassword, newPassword) {
      return await authPost('/auth/change-password', {
        old_password: oldPassword,
        new_password: newPassword
      });
    },

    // Admin Endpoints
    async getAdminHealth() {
      return await authFetch('/admin/health');
    },

    async getAdminUsers() {
      return await authFetch('/admin/users');
    },

    async createAdminUser(userData) {
      return await authPost('/admin/users', userData);
    },

    async deactivateAdminUser(userId) {
      return await authDelete(`/admin/users/${encodeURIComponent(userId)}/deactivate`);
    },

    async getAdminAudit(offset = 0, limit = 50, filters = {}) {
      const params = new URLSearchParams(Object.assign({ offset, limit }, filters));
      return await authFetch(`/admin/audit?${params.toString()}`);
    },

    async getAdminSignals() {
      return await authFetch('/admin/security-signals');
    },

    async getAdminBlockchain() {
      return await authFetch('/admin/blockchain');
    },

    async verifyAdminBlock(blockId) {
      return await authPost(`/admin/blockchain/verify/${encodeURIComponent(blockId)}`, {});
    },

    async commitAdminBlock() {
      return await authPost('/admin/audit/commit-block', {});
    },

    async getAdminSessions() {
      return await authFetch('/admin/sessions');
    },

    async terminateAdminSession(sessionId) {
      return await authDelete(`/admin/sessions/${encodeURIComponent(sessionId)}`);
    }
  };
})();

// Automatically register as active provider
if (typeof DataAdapter !== 'undefined') {
  DataAdapter.setProvider(AegisAdapter);
}
if (typeof window !== 'undefined') {
  window.AegisAdapter = AegisAdapter;
  window.authFetch = AegisAdapter.authFetch;
  window.authPost = AegisAdapter.authPost;
  window.authDelete = AegisAdapter.authDelete;
  window.api = (path, opts) => AegisAdapter.authFetch(path, opts);
  window.apiPost = (path, body) => AegisAdapter.authPost(path, body);
}
if (typeof globalThis !== 'undefined') {
  globalThis.AegisAdapter = AegisAdapter;
}
