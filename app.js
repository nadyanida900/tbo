/* =====================================================
   app.js — MotoPulse SPA (Full Auth + Admin Version)
   ===================================================== */
"use strict";

// ── GLOBAL STATE ──────────────────────────────────────
const APP = {
  currentUser: null,   // { name, phone, email, role: 'admin'|'user' }
  activeView: 'home',
  activeBookingId: null,
  chatOpen: false,
  chatState: 'idle',
  chatContext: {},
  notifBadge: 1,
  userBookings: [],
  adminBookings: [],
  services: [],
};

// ── SEED DATA ─────────────────────────────────────────
let SERVICES_LIST = [
  { id: 'ganti_oli',   name: 'Ganti Oli',       desc: 'Oli mesin premium multi-grade', price: 85000,  duration: '30 menit' },
  { id: 'tune_up',     name: 'Tune Up Lengkap',  desc: 'Busi, filter udara, karburator', price: 250000, duration: '90 menit', popular: true },
  { id: 'rem',         name: 'Service Rem',      desc: 'Kampas rem, cek kabel & hidrolik', price: 150000, duration: '45 menit' },
  { id: 'ban',         name: 'Ganti Ban',        desc: 'Tambal, ganti ban luar/dalam', price: 120000, duration: '30 menit' },
  { id: 'kelistrikan', name: 'Kelistrikan',      desc: 'Aki, kabel, starter & lampu', price: 200000, duration: '60 menit' },
  { id: 'rantai',      name: 'Rantai & Gear',    desc: 'Kencangkan / ganti rantai & gear', price: 75000,  duration: '30 menit' },
];

const TIME_SLOTS = ['08:00','09:00','10:00','11:00','13:00','14:00','15:00','16:00'];

const MECHANICS = [
  { name: 'Budi Santoso',  spec: 'Engine Specialist',     rating: 4.9 },
  { name: 'Ahmad Rizky',   spec: 'Electrical Specialist',  rating: 4.8 },
  { name: 'Sari Dewi',     spec: 'General Mechanic',       rating: 4.7 },
  { name: 'Dedi Cahyono',  spec: 'Brake & Suspension',     rating: 4.6 },
];

const STATUS_STEPS = ['Pending','Dikonfirmasi','Dalam Antrian','Proses Servis','Selesai'];

// ── STORAGE HELPERS ───────────────────────────────────
const Store = {
  getBookings: () => JSON.parse(localStorage.getItem('mp_bookings') || '[]'),
  saveBookings: (b) => localStorage.setItem('mp_bookings', JSON.stringify(b)),
  getSession: () => JSON.parse(localStorage.getItem('mp_session') || 'null'),
  saveSession: (s) => localStorage.setItem('mp_session', JSON.stringify(s)),
  clearSession: () => localStorage.removeItem('mp_session'),
};

// ── UTILITY ───────────────────────────────────────────
const uuid = () => 'MP-' + Math.random().toString(36).substring(2,8).toUpperCase();
const fmtPrice = (n) => 'Rp ' + n.toLocaleString('id-ID');
const fmtDate = (d) => new Date(d).toLocaleDateString('id-ID',{weekday:'long',day:'2-digit',month:'long',year:'numeric'});
const now = () => new Date().toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'});
const qs = (s, p = document) => p.querySelector(s);
const qsa = (s, p = document) => [...p.querySelectorAll(s)];
const showEl = (el, d = 'flex') => { if(el) el.style.display = d; };
const hideEl = (el) => { if(el) el.style.display = 'none'; };

const apiRequest = async (path, options = {}) => {
  const response = await fetch(path, {
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  return response.json();
};

const syncServices = async () => {
  try {
    const res = await apiRequest('/api/services', { method: 'GET' });
    if (res.ok && Array.isArray(res.services)) {
      SERVICES_LIST = res.services.map(s => ({
        id: s.id,
        name: s.name,
        desc: s.description,
        price: s.price,
        duration: s.duration,
        popular: Boolean(s.popular),
      }));
      APP.services = SERVICES_LIST;
      if (APP.activeView === 'booking') buildServiceSelectionList();
    }
  } catch (err) {
    console.warn('Gagal memuat layanan:', err);
  }
};

async function fetchUserBookings() {
  if (!APP.currentUser) return Store.getBookings();
  try {
    const res = await apiRequest('/api/bookings', { method: 'GET' });
    if (res.ok && Array.isArray(res.bookings)) return res.bookings;
  } catch (err) {
    console.warn('Gagal memuat booking user:', err);
  }
  return Store.getBookings();
}

async function fetchAdminBookings() {
  if (!APP.currentUser) return Store.getBookings();
  try {
    const res = await apiRequest('/api/admin/bookings', { method: 'GET' });
    if (res.ok && Array.isArray(res.bookings)) return res.bookings;
  } catch (err) {
    console.warn('Gagal memuat booking admin:', err);
  }
  return Store.getBookings();
}

async function fetchAdminStats() {
  try {
    const res = await apiRequest('/api/admin/stats', { method: 'GET' });
    if (res.ok && res.stats) return res.stats;
  } catch (err) {
    console.warn('Gagal memuat statistik admin:', err);
  }
  return null;
}

// ── AUTH HELPERS ──────────────────────────────────────
function seedAdminAccount() {
  // No local admin seed needed on frontend. Backend will handle admin creation.
}

async function loginUser(email, password) {
  const res = await apiRequest('/api/auth/login', {
    method: 'POST',
    body: { email, password }
  });
  if (!res.ok) return { ok: false, msg: res.msg || 'Email atau password salah.' };
  if (res.user) {
    APP.currentUser = res.user;
    Store.saveSession(res.user);
    updateHeaderAuth();
    return { ok: true, user: res.user };
  }
  return { ok: false, msg: res.msg || 'Login gagal.' };
}

async function registerUser(name, phone, email, password) {
  const res = await apiRequest('/api/auth/register', {
    method: 'POST',
    body: { name, phone, email, password }
  });
  if (!res.ok) return { ok: false, msg: res.msg || 'Registrasi gagal.' };
  if (res.user) {
    APP.currentUser = res.user;
    Store.saveSession(res.user);
    updateHeaderAuth();
    return { ok: true, user: res.user };
  }
  return { ok: false, msg: res.msg || 'Registrasi gagal.' };
}

function setSession(user) {
  APP.currentUser = user;
  Store.saveSession(user);
  updateHeaderAuth();
}

async function logoutUser() {
  await apiRequest('/api/auth/logout', { method: 'POST' });
  APP.currentUser = null;
  Store.clearSession();
  updateHeaderAuth();
  navigateTo('home');
}

async function restoreSession() {
  try {
    const res = await apiRequest('/api/auth/profile', { method: 'GET' });
    if (res.ok && res.user) {
      APP.currentUser = res.user;
      Store.saveSession(res.user);
      updateHeaderAuth();
    } else {
      APP.currentUser = null;
      Store.clearSession();
      updateHeaderAuth();
    }
  } catch (err) {
    APP.currentUser = null;
    Store.clearSession();
    updateHeaderAuth();
  }
}

// ── HEADER AUTH UI UPDATE ─────────────────────────────
function updateHeaderAuth() {
  const authLoggedGroup = qs('#authLoggedGroup');
  const authGuestGroup  = qs('#authGuestGroup');
  const userNameDisplay = qs('#userNameDisplay');
  const navBookingLink  = qs('#navBookingLink');
  const navTrackerLink  = qs('#navTrackerLink');
  const navAdminLink    = qs('#navAdminLink');

  if (APP.currentUser) {
    hideEl(authGuestGroup);
    showEl(authLoggedGroup);
    if (userNameDisplay) userNameDisplay.textContent = APP.currentUser.name;
    if (navBookingLink) navBookingLink.style.display = APP.currentUser.role === 'admin' ? 'none' : '';
    if (navTrackerLink) navTrackerLink.style.display = APP.currentUser.role === 'user' ? '' : 'none';
    if (navAdminLink)   navAdminLink.style.display   = APP.currentUser.role === 'admin' ? '' : 'none';
  } else {
    showEl(authGuestGroup, 'flex');
    hideEl(authLoggedGroup);
    if (navBookingLink) navBookingLink.style.display = '';
    if (navTrackerLink) navTrackerLink.style.display = 'none';
    if (navAdminLink)   navAdminLink.style.display   = 'none';
  }
}

// ── NAVIGATION ────────────────────────────────────────
function navigateTo(view) {
  // Auth guard
  if ((view === 'booking' || view === 'tracker') && !APP.currentUser) {
    APP._pendingNav = view;
    showAuthModal('login');
    return;
  }
  if (view === 'admin') {
    if (!APP.currentUser) {
      APP._pendingNav = view;
      showAuthModal('login');
      return;
    }
    if (APP.currentUser.role !== 'admin') {
      showToast('🔒 Akses admin hanya untuk akun admin.', true);
      return;
    }
  }

  document.querySelectorAll('.view-section').forEach(s => s.classList.remove('active'));
  const target = qs(`#view-${view}`);
  if (target) {
    target.classList.add('active');
    APP.activeView = view;
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  qsa('.nav-link').forEach(l => {
    l.classList.toggle('active', l.dataset.view === view);
  });

  // On-enter logic
  if (view === 'booking')  initBookingWizard();
  if (view === 'tracker')  renderTrackerSidebar();
  if (view === 'admin')    renderAdminDashboard();
}

// ── AUTH MODAL ────────────────────────────────────────
function showAuthModal(tab = 'login') {
  let overlay = qs('#authModalOverlay');
  if (!overlay) {
    overlay = buildAuthModal();
    document.body.appendChild(overlay);
  }
  overlay.style.display = 'flex';
  setTimeout(() => overlay.style.opacity = '1', 10);
  switchAuthTab(tab, overlay);
}

function buildAuthModal() {
  const overlay = document.createElement('div');
  overlay.id = 'authModalOverlay';
  overlay.className = 'auth-modal-overlay';
  overlay.style.opacity = '0';
  overlay.style.transition = 'opacity 0.25s ease';

  overlay.innerHTML = `
    <div class="auth-modal-card card">
      <button class="btn-close-modal" id="closeAuthModal">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6L6 18M6 6l12 12"/></svg>
      </button>
      <div style="text-align:center;margin-bottom:24px;">
        <div class="logo" style="justify-content:center;margin-bottom:8px;">
          <svg class="logo-icon" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="16" cy="16" r="14" stroke="currentColor" stroke-width="2"/>
            <path d="M8 20l4-8 4 4 4-8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
          <span>Moto<span>Pulse</span></span>
        </div>
        <p style="color:var(--text-muted);font-size:.9rem;">Selamat datang! Silakan masuk atau daftar.</p>
      </div>

      <div class="auth-tabs">
        <button class="auth-tab-btn active" id="tabLoginBtn" data-tab="login">Masuk</button>
        <button class="auth-tab-btn" id="tabRegisterBtn" data-tab="register">Daftar</button>
      </div>

      <!-- Login Form -->
      <div id="formLogin">
        <div id="loginError" style="display:none;"></div>
        <div class="form-group">
          <label for="loginEmail">Email</label>
          <input type="email" id="loginEmail" class="form-control" placeholder="email@contoh.com" autocomplete="email"/>
        </div>
        <div class="form-group">
          <label for="loginPassword">Password</label>
          <input type="password" id="loginPassword" class="form-control" placeholder="••••••••" autocomplete="current-password"/>
        </div>
        <button class="btn btn-primary btn-block btn-lg" id="btnDoLogin" style="margin-top:8px;">Masuk Sekarang</button>
        <div class="auth-modal-footer">
          Belum punya akun? <span class="auth-toggle-link" id="toRegisterLink">Daftar sekarang</span>
        </div>
        <div style="margin-top:16px;padding:12px;background:rgba(0,188,212,0.05);border:1px solid rgba(0,188,212,0.15);border-radius:8px;font-size:0.8rem;color:var(--text-muted);">
          🔑 <strong>Admin:</strong> admin@motopulse.id / admin123
        </div>
      </div>

      <!-- Register Form -->
      <div id="formRegister" style="display:none;">
        <div id="registerError" style="display:none;"></div>
        <div class="form-group">
          <label for="regName">Nama Lengkap</label>
          <input type="text" id="regName" class="form-control" placeholder="Nama kamu" autocomplete="name"/>
        </div>
        <div class="form-group">
          <label for="regPhone">No. HP</label>
          <input type="tel" id="regPhone" class="form-control" placeholder="08xxxxxxxxxx"/>
        </div>
        <div class="form-group">
          <label for="regEmail">Email</label>
          <input type="email" id="regEmail" class="form-control" placeholder="email@contoh.com" autocomplete="email"/>
        </div>
        <div class="form-group">
          <label for="regPassword">Password</label>
          <input type="password" id="regPassword" class="form-control" placeholder="Min. 6 karakter" autocomplete="new-password"/>
        </div>
        <button class="btn btn-primary btn-block btn-lg" id="btnDoRegister">Buat Akun</button>
        <div class="auth-modal-footer">
          Sudah punya akun? <span class="auth-toggle-link" id="toLoginLink">Masuk di sini</span>
        </div>
      </div>
    </div>`;

  // Events
  qs('#closeAuthModal', overlay).onclick = () => closeAuthModal(overlay);
  overlay.addEventListener('click', (e) => { if (e.target === overlay) closeAuthModal(overlay); });

  qs('#tabLoginBtn', overlay).onclick = () => switchAuthTab('login', overlay);
  qs('#tabRegisterBtn', overlay).onclick = () => switchAuthTab('register', overlay);
  qs('#toRegisterLink', overlay).onclick = () => switchAuthTab('register', overlay);
  qs('#toLoginLink', overlay).onclick = () => switchAuthTab('login', overlay);

  qs('#btnDoLogin', overlay).onclick = () => handleLogin(overlay);
  qs('#btnDoRegister', overlay).onclick = () => handleRegister(overlay);

  qs('#loginPassword', overlay).onkeydown = (e) => { if (e.key === 'Enter') handleLogin(overlay); };
  qs('#regPassword', overlay).onkeydown = (e) => { if (e.key === 'Enter') handleRegister(overlay); };

  return overlay;
}

function switchAuthTab(tab, overlay) {
  const loginForm  = qs('#formLogin', overlay);
  const regForm    = qs('#formRegister', overlay);
  const loginBtn   = qs('#tabLoginBtn', overlay);
  const regBtn     = qs('#tabRegisterBtn', overlay);

  if (tab === 'login') {
    loginForm.style.display = 'block';
    regForm.style.display = 'none';
    loginBtn.classList.add('active');
    regBtn.classList.remove('active');
  } else {
    loginForm.style.display = 'none';
    regForm.style.display = 'block';
    loginBtn.classList.remove('active');
    regBtn.classList.add('active');
  }
}

function closeAuthModal(overlay) {
  overlay.style.opacity = '0';
  setTimeout(() => { overlay.style.display = 'none'; }, 250);
}

async function handleLogin(overlay) {
  const email    = qs('#loginEmail', overlay).value.trim();
  const password = qs('#loginPassword', overlay).value;
  const errorEl  = qs('#loginError', overlay);

  if (!email || !password) {
    showAuthError(errorEl, 'Email dan password wajib diisi.');
    return;
  }
  const result = await loginUser(email, password);
  if (!result.ok) {
    showAuthError(errorEl, result.msg || 'Email atau password salah. Coba lagi.');
    return;
  }
  hideEl(errorEl);
  setSession(result.user);
  closeAuthModal(overlay);
  if (result.user.role === 'admin') {
    APP._pendingNav = null;
    navigateTo('admin');
  } else if (APP._pendingNav) {
    const pendingView = APP._pendingNav;
    APP._pendingNav = null;
    navigateTo(pendingView);
  } else {
    navigateTo('home');
  }
}

async function handleRegister(overlay) {
  const name     = qs('#regName', overlay).value.trim();
  const phone    = qs('#regPhone', overlay).value.trim();
  const email    = qs('#regEmail', overlay).value.trim();
  const password = qs('#regPassword', overlay).value;
  const errorEl  = qs('#registerError', overlay);

  if (!name || !phone || !email || !password) {
    showAuthError(errorEl, 'Semua field wajib diisi.');
    return;
  }
  if (password.length < 6) {
    showAuthError(errorEl, 'Password minimal 6 karakter.');
    return;
  }
  const result = await registerUser(name, phone, email, password);
  if (!result.ok) {
    showAuthError(errorEl, result.msg);
    return;
  }
  hideEl(errorEl);
  setSession(result.user);
  closeAuthModal(overlay);
  navigateTo('home');
}

function showAuthError(el, msg) {
  el.className = 'auth-error-msg';
  el.textContent = msg;
  el.style.display = 'block';
}

// ── ADMIN DASHBOARD ───────────────────────────────────
async function renderAdminDashboard() {
  const stats = await fetchAdminStats();
  const bookings = await fetchAdminBookings();
  APP.adminBookings = Array.isArray(bookings) ? bookings : [];

  const el = (id) => qs('#' + id);
  if (stats) {
    if (el('adminTotalBookings'))  el('adminTotalBookings').textContent  = stats.total_bookings || 0;
    if (el('adminPendingBookings')) el('adminPendingBookings').textContent = stats.status_breakdown?.Pending || 0;
    if (el('adminProgressBookings')) el('adminProgressBookings').textContent = (stats.status_breakdown?.['Dalam Antrian'] || 0) + (stats.status_breakdown?.['Proses Servis'] || 0);
    if (el('adminDoneBookings'))    el('adminDoneBookings').textContent   = stats.status_breakdown?.Selesai || 0;
  } else {
    if (el('adminTotalBookings'))  el('adminTotalBookings').textContent  = bookings.length;
    if (el('adminPendingBookings')) el('adminPendingBookings').textContent = bookings.filter(b => b.statusIdx === 0).length;
    if (el('adminProgressBookings')) el('adminProgressBookings').textContent = bookings.filter(b => b.statusIdx >= 2 && b.statusIdx <= 3).length;
    if (el('adminDoneBookings'))    el('adminDoneBookings').textContent   = bookings.filter(b => b.statusIdx === 4).length;
  }

  renderAdminTable(bookings);
}

function renderAdminTable(bookings, filter = 'all') {
  const tbody = qs('#adminTableBody');
  if (!tbody) return;

  const filtered = filter === 'all' ? bookings : bookings.filter(b => {
    const s = STATUS_STEPS[b.statusIdx] || '';
    if (filter === 'pending')   return b.statusIdx === 0;
    if (filter === 'progress')  return b.statusIdx >= 2 && b.statusIdx <= 3;
    if (filter === 'done')      return b.statusIdx === 4;
    return true;
  });

  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:var(--text-muted);padding:32px;">Tidak ada data</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map(b => {
    const sLabel = STATUS_STEPS[b.statusIdx] || 'Pending';
    const sClass = ['status-pending','status-confirmed','status-progress','status-progress','status-completed'][b.statusIdx] || 'status-pending';
    const customerName = b.customer?.name || b.user_name || 'Pelanggan';
    const customerPhone = b.customer?.phone || b.user_phone || '-';
    const motorName = [b.motor?.brand, b.motor?.model].filter(Boolean).join(' ') || '-';
    const totalPrice = Array.isArray(b.services) ? b.services.reduce((a,c) => a + (c.price || 0), 0) : 0;
    return `
    <tr>
      <td><span class="td-id">${b.id}</span></td>
      <td class="td-customer"><strong>${customerName}</strong><span>${customerPhone}</span></td>
      <td class="td-motor"><strong>${motorName}</strong><span>${b.motor?.plate || '-'}</span></td>
      <td class="td-schedule"><strong>${b.date || '-'}</strong><span>${b.timeSlot || '-'}</span></td>
      <td><span class="mini-status ${sClass}">${sLabel}</span></td>
      <td class="td-price">${fmtPrice(totalPrice)}</td>
      <td class="td-mechanic">${b.mechanic || '-'}</td>
      <td><button class="btn-admin-edit" onclick="openStatusModal('${b.id}')">✅ Konfirmasi</button></td>
    </tr>`;
  }).join('');
}

async function openStatusModal(bookingId) {
  const b = APP.adminBookings.find(x => x.id === bookingId);
  if (!b) return;

  let overlay = qs('#editBookingOverlay');
  if (overlay) overlay.remove();

  overlay = document.createElement('div');
  overlay.id = 'editBookingOverlay';
  overlay.className = 'admin-modal-overlay';

  const currentStatus = b.statusIdx;
  const statusOptions = STATUS_STEPS.map((s,i) =>
    `<option value="${s}" ${i===currentStatus?'selected':''}>${s}</option>`).join('');

  overlay.innerHTML = `
    <div class="admin-modal-card card">
      <button class="btn-close-modal" onclick="this.closest('.admin-modal-overlay').remove()">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6L6 18M6 6l12 12"/></svg>
      </button>
      <h3>Konfirmasi Status</h3>
      <p class="admin-modal-subtitle">${b.id} — ${b.customer?.name || b.user_name || 'Pelanggan'}</p>
      <div class="form-group">
        <label>Status Booking</label>
        <select class="form-control" id="editStatusSel">${statusOptions}</select>
      </div>
      <div style="display:flex;gap:12px;margin-top:24px;">
        <button class="btn btn-primary" style="flex:1" onclick="saveBookingStatus('${b.id}')">Simpan Status</button>
        <button class="btn btn-secondary" onclick="this.closest('.admin-modal-overlay').remove()">Batal</button>
      </div>
    </div>`;

  document.body.appendChild(overlay);
}

async function saveBookingStatus(bookingId) {
  const status = qs('#editStatusSel').value;
  const res = await apiRequest(`/api/admin/bookings/${bookingId}/status`, {
    method: 'PUT',
    body: { status }
  });
  if (!res.ok) {
    showToast(res.msg || 'Gagal mengubah status.', true);
    return;
  }
  qs('#editBookingOverlay').remove();
  await renderAdminDashboard();
  showToast('✅ Status booking berhasil diperbarui.');
}

// Admin table filter
function initAdminFilters() {
  const filterSel = qs('#adminStatusFilter');
  const searchInp = qs('#adminSearch');
  if (filterSel) filterSel.onchange = () => renderAdminTable(APP.adminBookings || [], filterSel.value);
  if (searchInp) searchInp.oninput  = () => {
    const q = searchInp.value.toLowerCase();
    const filtered = (APP.adminBookings || []).filter(b => {
      const customerName = (b.customer?.name || b.user_name || '').toLowerCase();
      const plate = (b.motor?.plate || '').toLowerCase();
      const id = (b.id || '').toLowerCase();
      return customerName.includes(q) || id.includes(q) || plate.includes(q);
    });
    renderAdminTable(filtered, 'all');
  };
}

// ── BOOKING WIZARD ────────────────────────────────────
let bookingData = {};

function initBookingWizard() {
  bookingData = { services: [], customer: {}, motor: {}, booking_date: '', date: '', timeSlot: '', totalPrice: 0, payment: { method: 'Cash', status: 'Due at Service', reference: '', amountDue: 0 } };
  goToStep(1);
  buildServiceSelectionList();
  buildTimeSlotGrid();
  buildSummaryConfirm();
}

function goToStep(n) {
  qsa('.form-step').forEach(s => s.classList.remove('active'));
  qsa('.step-indicator').forEach((ind, i) => {
    ind.classList.toggle('active', i + 1 === n);
    ind.classList.toggle('completed', i + 1 < n);
  });
  const step = qs(`#step${n}`);
  if (step) step.classList.add('active');
}

function buildServiceSelectionList() {
  const wrap = qs('#servicesSelectionList');
  if (!wrap) return;
  wrap.innerHTML = SERVICES_LIST.map(s => `
    <label class="service-select-item" for="svc_${s.id}">
      <input type="checkbox" id="svc_${s.id}" value="${s.id}" class="svc-checkbox" onchange="updateServiceSelection()"/>
      <span class="checkbox-custom"></span>
      <span class="service-select-info">
        <span class="service-select-name">${s.name} ${s.popular ? '<small style="color:var(--secondary)">(Populer)</small>' : ''}</span>
        <span class="service-select-desc">${s.desc} • ${s.duration}</span>
      </span>
      <span class="service-select-price">${fmtPrice(s.price)}</span>
    </label>`).join('');
}

function updateServiceSelection() {
  const checked = qsa('.svc-checkbox:checked');
  bookingData.services = checked.map(c => SERVICES_LIST.find(s => s.id === c.value)).filter(Boolean);
  bookingData.totalPrice = bookingData.services.reduce((a, s) => a + s.price, 0);
  bookingData.payment.amountDue = bookingData.totalPrice;

  const totalEl = qs('#selectedTotal');
  const paymentTotal = qs('#paymentTotal');
  const countEl = qs('#selectedCount');
  if (totalEl) totalEl.textContent = fmtPrice(bookingData.totalPrice);
  if (paymentTotal) paymentTotal.textContent = fmtPrice(bookingData.payment.amountDue);
  if (countEl) countEl.textContent = `${bookingData.services.length} layanan dipilih`;

  // Mark parent label
  qsa('.service-select-item').forEach(lbl => {
    const inp = lbl.querySelector('input[type="checkbox"]');
    lbl.classList.toggle('checked-item', inp && inp.checked);
  });
}

function buildTimeSlotGrid() {
  const wrap = qs('#timeSlotsGrid');
  if (!wrap) return;
  const bookedSlots = ['09:00','11:00'];
  wrap.innerHTML = TIME_SLOTS.map((t,i) => {
    const isBooked = bookedSlots.includes(t);
    return `
    <label class="time-slot ${isBooked ? 'slot-disabled' : ''}">
      <input type="radio" name="timeSlot" value="${t}" id="ts_${i}" ${isBooked ? 'disabled' : ''} onchange="bookingData.timeSlot = this.value"/>
      <span class="slot-text">${t}</span>
    </label>`;
  }).join('');
}

function updatePaymentMethod(method) {
  bookingData.payment.method = method;
  bookingData.payment.amountDue = bookingData.totalPrice;
  bookingData.payment.status = method === 'Cash' ? 'Due at Service' : 'Awaiting Payment';
  bookingData.payment.reference = '';

  const paymentTotal = qs('#paymentTotal');
  const paymentNote = qs('#paymentMethodNote');
  if (paymentTotal) paymentTotal.textContent = fmtPrice(bookingData.payment.amountDue);
  if (paymentNote) {
    paymentNote.textContent = method === 'Cash'
      ? 'Bayar di bengkel setelah servis selesai.'
      : 'Bayar sekarang lewat bank atau e-wallet untuk konfirmasi lebih cepat.';
  }
}

function buildSummaryConfirm() {
  const wrap = qs('#summaryContent');
  if (!wrap) return;

  const c = bookingData.customer;
  const m = bookingData.motor;
  const p = bookingData.payment;
  const svcList = bookingData.services.map(s => `<li><span>${s.name}</span><span>${fmtPrice(s.price)}</span></li>`).join('');

  wrap.innerHTML = `
    <div class="summary-card">
      <div class="summary-section">
        <h4>Informasi Pelanggan</h4>
        <div class="summary-grid">
          <div class="summary-item"><span class="sum-label">Nama</span><br/><span class="sum-value">${c.name||'-'}</span></div>
          <div class="summary-item"><span class="sum-label">No. HP</span><br/><span class="sum-value">${c.phone||'-'}</span></div>
          <div class="summary-item"><span class="sum-label">Email</span><br/><span class="sum-value">${c.email||'-'}</span></div>
        </div>
      </div>
      <div class="summary-section">
        <h4>Informasi Motor</h4>
        <div class="summary-grid">
          <div class="summary-item"><span class="sum-label">Merek</span><br/><span class="sum-value">${m.brand||'-'} ${m.model||''}</span></div>
          <div class="summary-item"><span class="sum-label">Plat</span><br/><span class="sum-value">${m.plate||'-'}</span></div>
          <div class="summary-item"><span class="sum-label">Tahun</span><br/><span class="sum-value">${m.year||'-'}</span></div>
          <div class="summary-item"><span class="sum-label">Warna</span><br/><span class="sum-value">${m.color||'-'}</span></div>
        </div>
      </div>
      <div class="summary-section">
        <h4>Jadwal</h4>
        <div class="summary-grid">
          <div class="summary-item"><span class="sum-label">Tanggal</span><br/><span class="sum-value">${bookingData.date||'-'}</span></div>
          <div class="summary-item"><span class="sum-label">Jam</span><br/><span class="sum-value">${bookingData.timeSlot||'-'}</span></div>
        </div>
      </div>
      <div class="summary-section">
        <h4>Layanan Dipilih</h4>
        <ul class="summary-list">${svcList || '<li>Tidak ada layanan dipilih</li>'}</ul>
      </div>
      <div class="summary-section">
        <h4>Pembayaran</h4>
        <div class="summary-grid">
          <div class="summary-item"><span class="sum-label">Metode</span><br/><span class="sum-value">${p.method}</span></div>
          <div class="summary-item"><span class="sum-label">Status</span><br/><span class="sum-value">${p.status}</span></div>
          <div class="summary-item"><span class="sum-label">Jumlah</span><br/><span class="sum-value">${fmtPrice(p.amountDue)}</span></div>
          <div class="summary-item"><span class="sum-label">Referensi</span><br/><span class="sum-value">${p.reference || '-'}</span></div>
        </div>
      </div>
      <div class="summary-total-footer">
        <span>Total Estimasi</span>
        <span class="total-value">${fmtPrice(bookingData.totalPrice)}</span>
      </div>
    </div>`;
}

function nextStep(n) {
  if (n === 2) {
    if (!bookingData.services.length) { showToast('⚠️ Pilih minimal 1 layanan.', true); return; }
    // Auto-fill from logged-in user
    if (APP.currentUser) {
      bookingData.customer = { name: APP.currentUser.name, phone: APP.currentUser.phone, email: APP.currentUser.email };
      const nameInput  = qs('#custName');
      const phoneInput = qs('#custPhone');
      const emailInput = qs('#custEmail');
      if (nameInput)  nameInput.value  = APP.currentUser.name;
      if (phoneInput) phoneInput.value = APP.currentUser.phone || '';
      if (emailInput) emailInput.value = APP.currentUser.email;
    }
  }
  if (n === 3) {
    const name  = qs('#custName')?.value.trim();
    const phone = qs('#custPhone')?.value.trim();
    const email = qs('#custEmail')?.value.trim();
    if (!name || !phone) { showToast('⚠️ Nama dan nomor HP wajib diisi.', true); return; }
    bookingData.customer = { name, phone, email: email || '' };

    const brand = qs('#motorBrand')?.value.trim();
    const model = qs('#motorModel')?.value.trim();
    const plate = qs('#motorPlate')?.value.trim();
    const year  = qs('#motorYear')?.value.trim();
    const color = qs('#motorColor')?.value.trim();
    if (!brand || !model || !plate) { showToast('⚠️ Merek, model, dan plat motor wajib diisi.', true); return; }
    bookingData.motor = { brand, model, plate, year, color };
  }
  if (n === 4) {
    const date = qs('#bookingDate')?.value;
    if (!date)                    { showToast('⚠️ Pilih tanggal.', true); return; }
    if (!bookingData.timeSlot)    { showToast('⚠️ Pilih jam servis.', true); return; }
    bookingData.booking_date = date;
    bookingData.date = new Date(date).toLocaleDateString('id-ID',{weekday:'long',day:'2-digit',month:'long',year:'numeric'});
    bookingData.payment.method = 'Cash';
    bookingData.payment.status = 'Due at Service';
    bookingData.payment.amountDue = bookingData.totalPrice;
    bookingData.payment.reference = '';
    buildSummaryConfirm();
    const paymentAlert = qs('#paymentAlertText');
    if (paymentAlert) {
      paymentAlert.textContent = 'Pembayaran dilakukan langsung di lokasi saat servis. Silakan datang sesuai jadwal.';
    }
  }
  goToStep(n);
}

function prevStep(n) { goToStep(n); }

async function submitBooking() {
  if (!APP.currentUser) {
    showToast('🔒 Silakan masuk atau daftar untuk membuat booking.', true);
    showAuthModal('login');
    return;
  }

  bookingData.payment.method = 'Cash';
  bookingData.payment.amountDue = bookingData.totalPrice;
  bookingData.payment.status = 'Due at Service';
  bookingData.payment.reference = '';

  const payload = {
    service_ids: bookingData.services.map(s => s.id),
    booking_date: bookingData.booking_date || bookingData.bookingDate || bookingData.date,
    time_slot: bookingData.timeSlot,
    motor: bookingData.motor,
  };

  const result = await apiRequest('/api/bookings', {
    method: 'POST',
    body: payload,
  });

  if (!result.ok) {
    showToast(result.msg || 'Gagal membuat booking. Coba lagi.', true);
    return;
  }

  showToast(`🎉 Booking ${result.booking_id} berhasil dibuat! Bayar di lokasi saat servis.`);
  setTimeout(() => navigateTo('tracker'), 600);
}

// ── TRACKER ───────────────────────────────────────────
async function renderTrackerSidebar() {
  const wrap = qs('#bookingCardsList');
  if (!wrap) return;

  let bookings = await fetchUserBookings();

  if (!bookings || !bookings.length) {
    wrap.innerHTML = `
      <div class="empty-state">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/></svg>
        <p>Belum ada booking.</p>
        <button class="btn btn-primary btn-sm" onclick="navigateTo('booking')">Buat Booking</button>
      </div>`;
    return;
  }

  APP.currentBookings = bookings;
  wrap.innerHTML = bookings.map(b => {
    const sClass = ['status-pending','status-confirmed','status-progress','status-progress','status-completed'][b.statusIdx] || 'status-pending';
    return `
      <div class="mini-booking-card ${APP.activeBookingId === b.id ? 'active-card' : ''}" onclick="viewBookingDetail('${b.id}')">
        <div class="mini-header"><span class="mini-id">${b.id}</span><span class="mini-status ${sClass}">${STATUS_STEPS[b.statusIdx]||'Pending'}</span></div>
        <div class="mini-motor">${b.motor.brand} ${b.motor.model}</div>
        <div class="mini-time">${b.date} · ${b.timeSlot}</div>
      </div>`;
  }).join('');

  if (!APP.activeBookingId && bookings.length) {
    viewBookingDetail(bookings[bookings.length - 1].id);
  } else if (APP.activeBookingId) {
    viewBookingDetail(APP.activeBookingId);
  }
}

function viewBookingDetail(id) {
  APP.activeBookingId = id;
  const bookings = APP.currentBookings || Store.getBookings();
  const b = bookings.find(x => x.id === id);
  if (!b) return;

  qsa('.mini-booking-card').forEach(c => c.classList.toggle('active-card', c.onclick?.toString().includes(id)));

  const main = qs('#trackerMainPanel');
  if (!main) return;

  const sClass = ['status-pending','status-confirmed','status-progress','status-progress','status-completed'][b.statusIdx] || 'status-pending';
  const fillPct = [0,25,50,75,100][b.statusIdx] || 0;
  const svcItems = b.services.map(s => `<li>${s.name}</li>`).join('');

  const paymentStatus = b.payment?.status || b.payment_status || 'Due at Service';
  const paymentMethod = b.payment?.method || b.payment_method || 'Cash';
  const paymentAmount = fmtPrice(b.payment?.amountDue || b.amount_due || b.services.reduce((a,s)=>a+s.price,0));
  const paymentReference = b.payment?.reference || b.payment_reference || '-';

  main.innerHTML = `
    <div class="tracker-main-header">
      <div>
        <div class="booking-id-tag">${b.id}</div>
        <h3>${b.motor.brand} ${b.motor.model}</h3>
      </div>
      <span class="status-badge ${sClass}">${STATUS_STEPS[b.statusIdx]}</span>
    </div>

    <div class="status-stepper">
      <div class="step-progress-bar"><div class="step-progress-fill" id="progressFill" style="width:0%"></div></div>
      ${STATUS_STEPS.map((s,i) => `
        <div class="stepper-node ${i < b.statusIdx ? 'completed' : (i === b.statusIdx ? 'active' : '')}">
          <div class="node-circle">
            ${i < b.statusIdx ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>` : i === b.statusIdx ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4" fill="currentColor"/></svg>' : ''}
          </div>
          <span class="node-label">${s}</span>
        </div>`).join('')}
    </div>

    <div class="mechanic-card">
      <div class="mechanic-avatar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/></svg></div>
      <div class="mechanic-info">
        <span class="mechanic-label">Mekanik Bertugas</span>
        <div class="mechanic-name">${b.mechanic || 'Menunggu penugasan...'}</div>
        ${b.estimate ? `<div class="mechanic-spec">Estimasi selesai: ${b.estimate}</div>` : ''}
        ${b.notes ? `<div class="mechanic-spec" style="color:#ffe082">📝 ${b.notes}</div>` : ''}
      </div>
    </div>

    <div class="track-details-grid">
      <div class="track-details-col">
        <h4>Jadwal Servis</h4>
        <p><strong>Tanggal:</strong> ${b.date}</p>
        <p><strong>Jam:</strong> ${b.timeSlot}</p>
        <p><strong>Estimasi Biaya:</strong> ${fmtPrice(b.services.reduce((a,s)=>a+s.price,0))}</p>
      </div>
      <div class="track-details-col">
        <h4>Layanan</h4>
        <ul class="track-services-list">${svcItems}</ul>
      </div>
    </div>

    <div class="track-details-grid">
      <div class="track-details-col">
        <h4>Pembayaran</h4>
        <p><strong>Metode:</strong> ${paymentMethod}</p>
        <p><strong>Status:</strong> ${paymentStatus}</p>
        <p><strong>Jumlah:</strong> ${paymentAmount}</p>
        <p><strong>Referensi:</strong> ${paymentReference}</p>
      </div>
      <div class="track-details-col">
        ${paymentStatus === 'Awaiting Payment' ? `<button class="btn btn-primary" onclick="confirmPayment('${b.id}')">Konfirmasi Pembayaran</button>` : ''}
      </div>
    </div>`;

  setTimeout(() => {
    const fill = qs('#progressFill', main);
    if (fill) fill.style.width = fillPct + '%';
  }, 100);
}

function confirmPayment(bookingId) {
  const bookings = Store.getBookings();
  const idx = bookings.findIndex(x => x.id === bookingId);
  if (idx === -1) return;

  const booking = bookings[idx];
  booking.payment = booking.payment || { method: 'Cash', status: 'Due at Service', reference: '', amountDue: booking.services.reduce((a,s)=>a+s.price,0) };

  if (booking.payment.status === 'Paid') {
    showToast('✅ Pembayaran sudah terkonfirmasi.');
    return;
  }

  if (booking.payment.status === 'Due at Service') {
    showToast('Pembayaran cash dilakukan saat kedatangan di bengkel. Silakan datang sesuai jadwal.');
    return;
  }

  booking.payment.status = 'Paid';
  booking.statusIdx = 1;
  Store.saveBookings(bookings);
  showToast('✅ Pembayaran berhasil dikonfirmasi. Status booking terupdate.');
  viewBookingDetail(bookingId);
}

// ── CHATBOT ───────────────────────────────────────────
const BOT = {
  responses: {
    idle: {
      greet: ['Halo! 👋 Saya MotoBot, asisten virtual MotoPulse. Ada yang bisa saya bantu?'],
    },
    keywords: {
      'booking|jadwal|servis|service|pesan': (msg) =>
        APP.currentUser
          ? `Halo ${APP.currentUser.name}! Klik tombol **Booking Sekarang** di menu atau <a href="#" onclick="navigateTo('booking');return false;" style="color:var(--secondary)">klik di sini</a> untuk mulai booking. 😊`
          : `Untuk booking servis, Anda perlu <strong>masuk/daftar akun</strong> terlebih dahulu. <a href="#" onclick="showAuthModal('login');return false;" style="color:var(--secondary)">Klik di sini untuk masuk</a>. 🔐`,
      'harga|biaya|tarif|price|bayar': () =>
        `Berikut estimasi harga kami:<br/>
        🔧 Ganti Oli: Rp 85.000<br/>
        ⚙️ Tune Up: Rp 250.000<br/>
        🛑 Service Rem: Rp 150.000<br/>
        🏍️ Ganti Ban: Rp 120.000<br/>
        ⚡ Kelistrikan: Rp 200.000<br/>
        🔗 Rantai & Gear: Rp 75.000`,
      'jam|buka|operasional|waktu': () =>
        `Jam operasional kami:<br/>📅 Senin–Sabtu: 08.00–17.00<br/>📅 Minggu: 08.00–14.00`,
      'telepon|hubungi|kontak|contact': () =>
        `Bisa hubungi kami di:<br/>📞 (021) 555-0100<br/>📧 info@motopulse.id<br/>📍 Jl. Raya Moto No.1, Jakarta`,
      'lokasi|alamat|dimana|maps': () =>
        `📍 Kami berlokasi di:<br/><strong>Jl. Raya Moto No. 1, Jakarta Selatan</strong><br/>Mudah dijangkau dari tol TB Simatupang.`,
      'lama|durasi|berapa lama': () =>
        `Estimasi durasi servis:<br/>• Ganti Oli: ~30 menit<br/>• Tune Up Lengkap: ~90 menit<br/>• Service Rem: ~45 menit<br/>• Kelistrikan: ~60 menit`,
      'mekanik|teknisi': () =>
        `Tim mekanik kami berpengalaman:<br/>👨‍🔧 Budi Santoso (Engine)<br/>👨‍🔧 Ahmad Rizky (Kelistrikan)<br/>👩‍🔧 Sari Dewi (General)<br/>👨‍🔧 Dedi Cahyono (Rem & Suspensi)`,
      'status|cek|track': () =>
        APP.currentUser
          ? `<a href="#" onclick="navigateTo('tracker');return false;" style="color:var(--secondary)">Klik di sini</a> untuk cek status booking Anda.`
          : `Masuk dulu untuk cek status booking. <a href="#" onclick="showAuthModal('login');return false;" style="color:var(--secondary)">Login</a>`,
    },
    fallback: [
      'Maaf, saya belum paham pertanyaan itu. Coba tanya soal: booking, harga, jam buka, lokasi, atau mekanik. 😊',
      'Hmm, bisa lebih spesifik? Saya siap bantu soal jadwal servis, biaya, atau info bengkel.',
      'Pertanyaan itu di luar jangkauan saya saat ini. Coba hubungi langsung di (021) 555-0100.',
    ],
  },

  reply(msg) {
    const lower = msg.toLowerCase();
    for (const [pattern, fn] of Object.entries(BOT.responses.keywords)) {
      if (new RegExp(pattern).test(lower)) return typeof fn === 'function' ? fn(msg) : fn;
    }
    const fb = BOT.responses.fallback;
    return fb[Math.floor(Math.random() * fb.length)];
  }
};

function initChatbot() {
  const trigger = qs('#chatbotTrigger');
  const window_ = qs('#chatWindow');
  const closeBtn = qs('#closeChatBtn');
  const input    = qs('#chatInput');
  const sendBtn  = qs('#chatSendBtn');

  if (!trigger || !window_) return;

  trigger.onclick = () => {
    APP.chatOpen = !APP.chatOpen;
    window_.style.display = APP.chatOpen ? 'flex' : 'none';
    const badge = qs('#chatBadge');
    if (APP.chatOpen && badge) badge.style.display = 'none';
  };
  if (closeBtn) closeBtn.onclick = () => {
    APP.chatOpen = false;
    window_.style.display = 'none';
  };

  if (input) {
    input.onkeydown = (e) => { if (e.key === 'Enter') sendChatMessage(); };
  }
  if (sendBtn) sendBtn.onclick = () => sendChatMessage();

  qsa('.quick-reply-btn').forEach(btn => {
    btn.onclick = () => {
      const msg = btn.textContent.trim();
      appendChatMessage(msg, 'user');
      btn.closest('.chat-quick-replies').style.display = 'none';
      processBotReply(msg);
    };
  });

  // Initial greeting
  setTimeout(() => {
    const greeting = APP.currentUser
      ? `Halo, ${APP.currentUser.name}! 👋 Saya MotoBot. Ada yang bisa saya bantu hari ini?`
      : 'Halo! 👋 Saya MotoBot. Tanya apa saja tentang servis motor atau booking jadwal!';
    appendChatMessage(greeting, 'bot');
  }, 500);
}

function sendChatMessage() {
  const input = qs('#chatInput');
  if (!input) return;
  const msg = input.value.trim();
  if (!msg) return;
  input.value = '';
  appendChatMessage(msg, 'user');
  processBotReply(msg);
}

function processBotReply(msg) {
  const messagesEl = qs('#chatMessages');
  if (!messagesEl) return;

  const typingEl = document.createElement('div');
  typingEl.className = 'message message-bot';
  typingEl.innerHTML = `<div class="msg-bubble"><div class="typing-dots"><span></span><span></span><span></span></div></div>`;
  messagesEl.appendChild(typingEl);
  messagesEl.scrollTop = messagesEl.scrollHeight;

  setTimeout(() => {
    typingEl.remove();
    const reply = BOT.reply(msg);
    appendChatMessage(reply, 'bot');
  }, 900 + Math.random() * 600);
}

function appendChatMessage(text, sender) {
  const messagesEl = qs('#chatMessages');
  if (!messagesEl) return;

  const div = document.createElement('div');
  div.className = `message message-${sender}`;
  div.innerHTML = `
    <div class="msg-bubble">${text}</div>
    <span class="msg-time">${now()}</span>`;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

// ── TOAST NOTIFICATION ────────────────────────────────
function showToast(msg, isError = false) {
  const existing = qs('#toastNotif');
  if (existing) existing.remove();

  const toast = document.createElement('div');
  toast.id = 'toastNotif';
  toast.style.cssText = `
    position:fixed; bottom:96px; right:32px; z-index:9999;
    background: ${isError ? 'rgba(244,67,54,0.9)' : 'rgba(15,23,42,0.95)'};
    border: 1px solid ${isError ? 'rgba(244,67,54,0.4)' : 'rgba(255,255,255,0.1)'};
    color:#fff; padding:12px 20px; border-radius:10px; font-size:.9rem; font-weight:600;
    backdrop-filter:blur(10px); box-shadow: 0 8px 24px rgba(0,0,0,0.4);
    animation: toastIn .3s cubic-bezier(.4,0,.2,1); max-width:320px;`;
  toast.textContent = msg;
  document.body.appendChild(toast);

  const style = document.createElement('style');
  style.textContent = `@keyframes toastIn { from{opacity:0;transform:translateY(20px)} to{opacity:1;transform:translateY(0)} }`;
  document.head.appendChild(style);

  setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateY(20px)'; toast.style.transition = 'all .3s ease'; setTimeout(() => toast.remove(), 300); }, 3500);
}

// ── HEADER & MOBILE MENU ──────────────────────────────
function initHeader() {
  const toggle = qs('#mobileMenuToggle');
  const nav    = qs('#mainNav');
  if (toggle && nav) {
    toggle.onclick = () => {
      toggle.classList.toggle('open');
      nav.classList.toggle('mobile-active');
    };
  }
}

// ── DATE MIN ──────────────────────────────────────────
function setMinDate() {
  const d = qs('#bookingDate');
  if (!d) return;
  const today = new Date().toISOString().split('T')[0];
  d.min = today;
}

// ── HERO ANIMATION ────────────────────────────────────
function initMotorSVG() {
  const container = qs('.motor-vector-box');
  if (!container) return;
  container.innerHTML = `
    <svg class="motor-svg" viewBox="0 0 200 140" fill="none" xmlns="http://www.w3.org/2000/svg">
      <circle cx="50" cy="105" r="22" stroke="rgba(255,255,255,0.08)" stroke-width="6"/>
      <circle cx="50" cy="105" r="22" stroke="url(#wheelGrad)" stroke-width="6" stroke-linecap="round" stroke-dasharray="138" stroke-dashoffset="80">
        <animateTransform attributeName="transform" type="rotate" from="0 50 105" to="360 50 105" dur="2s" repeatCount="indefinite"/>
      </circle>
      <circle cx="150" cy="105" r="22" stroke="rgba(255,255,255,0.08)" stroke-width="6"/>
      <circle cx="150" cy="105" r="22" stroke="url(#wheelGrad)" stroke-width="6" stroke-linecap="round" stroke-dasharray="138" stroke-dashoffset="80">
        <animateTransform attributeName="transform" type="rotate" from="0 150 105" to="360 150 105" dur="2s" repeatCount="indefinite"/>
      </circle>
      <path d="M72 103 L90 60 L120 55 L140 75 L155 103" stroke="rgba(255,255,255,0.5)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
      <path d="M90 60 L85 40 L105 38 L120 55" stroke="rgba(255,255,255,0.35)" stroke-width="2.5" stroke-linecap="round" fill="rgba(255,255,255,0.03)"/>
      <path d="M110 38 L130 32" stroke="rgba(255,255,255,0.5)" stroke-width="2" stroke-linecap="round"/>
      <path d="M50 103 L72 103" stroke="rgba(255,255,255,0.3)" stroke-width="3" stroke-linecap="round"/>
      <path d="M140 75 L148 68 L165 68" stroke="rgba(255,255,255,0.4)" stroke-width="2" stroke-linecap="round"/>
      <circle cx="167" cy="68" r="4" fill="var(--primary)" opacity="0.9"/>
      <path class="pulse-line" d="M10 120 Q30 100 50 115 Q70 130 90 105 Q110 80 130 100 Q150 120 170 90 Q185 70 200 80" stroke="url(#lineGrad)" stroke-width="1.5" fill="none" opacity="0.5"/>
      <defs>
        <linearGradient id="wheelGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#ff5722"/>
          <stop offset="100%" stop-color="#00bcd4"/>
        </linearGradient>
        <linearGradient id="lineGrad" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#ff5722" stop-opacity="0"/>
          <stop offset="50%" stop-color="#ff5722"/>
          <stop offset="100%" stop-color="#00bcd4" stop-opacity="0"/>
        </linearGradient>
      </defs>
    </svg>`;
}

// ── EVENT BINDING ─────────────────────────────────────
function bindEvents() {
  // Nav links
  qsa('[data-view]').forEach(el => {
    el.onclick = (e) => {
      e.preventDefault();
      navigateTo(el.dataset.view);
      // Close mobile nav
      qs('#mainNav')?.classList.remove('mobile-active');
      qs('#mobileMenuToggle')?.classList.remove('open');
    };
  });

  // Auth buttons (header)
  const btnLogin   = qs('#btnHeaderLogin');
  const btnRegister = qs('#btnHeaderRegister');
  const btnLogout  = qs('#btnLogout');

  if (btnLogin)    btnLogin.onclick    = () => showAuthModal('login');
  if (btnRegister) btnRegister.onclick = () => showAuthModal('register');
  if (btnLogout)   btnLogout.onclick   = () => { if(confirm('Yakin ingin keluar?')) logoutUser(); };

  // Booking CTA buttons
  qsa('[data-action="go-booking"]').forEach(btn => {
    btn.onclick = () => {
      if (!APP.currentUser) {
        APP._pendingNav = 'booking';
        showAuthModal('login');
      } else {
        navigateTo('booking');
      }
    };
  });

  // Admin filters
  initAdminFilters();
}

// ── INIT ──────────────────────────────────────────────
async function init() {
  seedAdminAccount();
  await restoreSession();
  updateHeaderAuth();
  initHeader();
  initChatbot();
  initMotorSVG();
  setMinDate();
  bindEvents();
  navigateTo(APP.currentUser?.role === 'admin' ? 'admin' : 'home');
}

document.addEventListener('DOMContentLoaded', () => init());
