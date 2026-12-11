/* ============================================================
   AEGIS UI/UX — Authentication & RBAC Layer (auth.js)
   Preserves 100% of original AEGIS JWT cookie session flow:
   - Login with rate limit / lockout feedback
   - Mandatory password change on first login
   - Session refresh via HTTP-only cookies
   - Role-based UI gating (Admin rail, Viewer actions)
   - Clean logout
   ============================================================ */
'use strict';

const AUTH = {
  user: null,
  role: null
};

/**
 * Display the login screen overlay.
 * @param {string} [errMsg]
 */
function showLogin(errMsg) {
  const ls = $('#loginScreen');
  const ap = $('#app');
  const gt = $('#gate');
  if (ls) ls.classList.remove('gone');
  if (ap) ap.classList.remove('on');
  if (gt) gt.style.display = 'none';

  const le = $('#loginErr');
  if (le) le.textContent = errMsg || '';
  const lu = $('#loginUser');
  if (lu) lu.focus();
}

/**
 * Finish login sequence, reveal UI shell, and initialize data.
 */
function completeLogin() {
  const ls = $('#loginScreen');
  if (ls) ls.classList.add('gone');
  updateUserUI();

  const gt = $('#gate');
  const ap = $('#app');

  // If a case has already been picked, remain in app shell; else show gate
  if (S && S.case && ap && ap.classList.contains('on')) {
    if (gt) gt.style.display = 'none';
  } else {
    if (gt) {
      gt.style.display = '';
      gt.classList.remove('gone');
    }
    if (ap) ap.classList.remove('on');
  }

  // Trigger boot sequence to load real corpora and system state
  if (typeof window.boot === 'function') {
    window.boot().catch(err => console.error('Boot error after login:', err));
  }
}

/**
 * Update user avatar, role badge, and role-gated buttons in shell.
 */
function updateUserUI() {
  if (!AUTH.user) return;
  const name = AUTH.user.full_name || AUTH.user.username || 'AN';
  const initials = name.split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase();

  const av = $('#userAvatar');
  if (av) {
    av.textContent = initials;
    av.title = `${name} (${AUTH.role})`;
  }

  const badge = $('#userRoleBadge');
  if (badge) {
    badge.textContent = (AUTH.role || 'VIEWER').toUpperCase();
    badge.className = 'role-badge ' + (AUTH.role || 'viewer');
  }

  const adminBtn = $('#adminRailBtn');
  if (adminBtn) {
    adminBtn.style.display = (AUTH.role === 'admin') ? '' : 'none';
  }
}

/**
 * Execute login against /api/auth/login.
 */
async function doLogin() {
  const userEl = $('#loginUser');
  const passEl = $('#loginPass');
  const username = (userEl ? userEl.value : '').trim();
  const password = passEl ? passEl.value : '';

  const errEl = $('#loginErr');
  if (!username || !password) {
    if (errEl) errEl.textContent = 'Please enter username and password.';
    return;
  }

  const btn = $('#loginBtn');
  if (btn) {
    btn.disabled = true;
    btn.textContent = 'AUTHENTICATING…';
  }
  if (errEl) errEl.textContent = '';

  try {
    const res = await DataAdapter.login(username, password);
    if (!res || res.error || res.status === 'error') {
      if (errEl) errEl.textContent = (res && (res.detail || res.error)) || 'Authentication failed.';
      return;
    }

    AUTH.user = res.user;
    AUTH.role = res.user.role;

    if (res.user.must_change_password) {
      showPasswordChangeOverlay(password);
    } else {
      completeLogin();
    }
  } catch (err) {
    if (errEl) errEl.textContent = 'Network error connecting to AEGIS server.';
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = 'SIGN IN';
    }
  }
}

/**
 * Show password change required modal.
 * @param {string} [oldPw]
 */
function showPasswordChangeOverlay(oldPw) {
  const ls = $('#loginScreen');
  const ov = $('#pwChangeOverlay');
  if (ls) ls.classList.add('gone');
  if (ov) ov.style.display = 'flex';
  const po = $('#pwOld');
  if (po && oldPw) po.value = oldPw;
}

/**
 * Submit password change request.
 */
async function submitPasswordChange() {
  const oldPw = ($('#pwOld') ? $('#pwOld').value : '') || '';
  const newPw = ($('#pwNew') ? $('#pwNew').value : '') || '';
  const confirm = ($('#pwConfirm') ? $('#pwConfirm').value : '') || '';
  const err = $('#pwChangeErr');

  if (newPw !== confirm) {
    if (err) err.textContent = 'Passwords do not match.';
    return;
  }
  if (newPw.length < 6) {
    if (err) err.textContent = 'Password must be at least 6 characters.';
    return;
  }
  if (err) err.textContent = '';

  const btn = $('#pwChangeBtn');
  if (btn) btn.disabled = true;

  try {
    const res = await DataAdapter.changePassword(oldPw, newPw);
    if (!res || res.error || res.status === 'error') {
      if (err) err.textContent = (res && (res.detail || res.error)) || 'Password change failed.';
      return;
    }
    if (AUTH.user) AUTH.user.must_change_password = false;
    const ov = $('#pwChangeOverlay');
    if (ov) ov.style.display = 'none';
    completeLogin();
    toast('Password changed successfully.');
  } catch (e) {
    if (err) err.textContent = 'Network error during password change.';
  } finally {
    if (btn) btn.disabled = false;
  }
}

/**
 * Execute logout.
 */
async function doLogout() {
  try {
    await DataAdapter.logout();
  } catch (e) {}
  AUTH.user = null;
  AUTH.role = null;
  showLogin('You have been signed out.');
}

/**
 * Initial boot check for active session cookie.
 */
async function authBoot() {
  const gt = $('#gate');
  if (gt) gt.style.display = 'none';

  try {
    const user = await DataAdapter.getMe();
    if (user && !user.error && user.id) {
      AUTH.user = user;
      AUTH.role = user.role;
      updateUserUI();
      const ls = $('#loginScreen');
      if (ls) ls.classList.add('gone');
      if (gt) {
        gt.style.display = '';
        gt.classList.remove('gone');
      }
      if (typeof window.boot === 'function') {
        window.boot().catch(err => console.error('Boot error:', err));
      }
    } else {
      showLogin();
    }
  } catch (e) {
    showLogin();
  }
}

// Global exports & initialization
if (typeof window !== 'undefined') {
  window.AUTH = AUTH;
  window.showLogin = showLogin;
  window.completeLogin = completeLogin;
  window.updateUserUI = updateUserUI;
  window.doLogin = doLogin;
  window.doLogout = doLogout;
  window.showPasswordChangeOverlay = showPasswordChangeOverlay;
  window.submitPasswordChange = submitPasswordChange;
  window.authBoot = authBoot;
}

document.addEventListener('DOMContentLoaded', () => {
  const loginBtn = $('#loginBtn');
  if (loginBtn) loginBtn.addEventListener('click', doLogin);

  const loginPass = $('#loginPass');
  if (loginPass) {
    loginPass.addEventListener('keydown', e => {
      if (e.key === 'Enter') doLogin();
    });
  }

  const loginUser = $('#loginUser');
  if (loginUser) {
    loginUser.addEventListener('keydown', e => {
      if (e.key === 'Enter') {
        const p = $('#loginPass');
        if (p) p.focus();
      }
    });
  }

  const logoutBtn = $('#logoutBtn');
  if (logoutBtn) logoutBtn.addEventListener('click', doLogout);

  const pwChangeBtn = $('#pwChangeBtn');
  if (pwChangeBtn) pwChangeBtn.addEventListener('click', submitPasswordChange);

  // Run session check
  authBoot();
});
