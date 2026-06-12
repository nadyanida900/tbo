"""
MotoPulse - Streamlit App
Motorcycle Service Booking System
"""

import streamlit as st
import sqlite3
import uuid
import json
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

# ─── PAGE CONFIG ─────────────────────────────────────
st.set_page_config(
    page_title="MotoPulse - Booking Service Motor",
    page_icon="🏍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── DATABASE ────────────────────────────────────────
DB_PATH = "motopulse.db"

def get_db():
    db = sqlite3.connect(DB_PATH, check_same_thread=False)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    cursor = db.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS services (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            duration TEXT NOT NULL,
            popular BOOLEAN DEFAULT 0
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            service_items TEXT,
            booking_date TEXT NOT NULL,
            time_slot TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            amount_due REAL DEFAULT 0,
            motor_brand TEXT,
            motor_model TEXT,
            motor_plate TEXT,
            motor_year TEXT,
            motor_color TEXT,
            notes TEXT,
            mechanic TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            message TEXT NOT NULL,
            response TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    db.commit()

    # Seed services
    cursor.execute('SELECT COUNT(*) as count FROM services')
    if cursor.fetchone()['count'] == 0:
        services = [
            ('ganti_oli',   'Ganti Oli',        'Oli mesin premium multi-grade',         85000,  '30 menit', 0),
            ('tune_up',     'Tune Up Lengkap',   'Busi, filter udara, karburator',        250000, '90 menit', 1),
            ('rem',         'Service Rem',       'Kampas rem, cek kabel & hidrolik',      150000, '45 menit', 0),
            ('ban',         'Ganti Ban',         'Tambal, ganti ban luar/dalam',          120000, '30 menit', 0),
            ('kelistrikan', 'Kelistrikan',       'Aki, kabel, starter & lampu',           200000, '60 menit', 0),
            ('rantai',      'Rantai & Gear',     'Kencangkan / ganti rantai & gear',      75000,  '30 menit', 0),
        ]
        cursor.executemany('INSERT INTO services VALUES (?, ?, ?, ?, ?, ?)', services)
        db.commit()

    # Seed admin
    cursor.execute("SELECT * FROM users WHERE email = ?", ('admin@motopulse.id',))
    if not cursor.fetchone():
        cursor.execute('''
            INSERT INTO users (id, name, phone, email, password, role)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (str(uuid.uuid4()), 'Administrator', '081200000000',
              'admin@motopulse.id', generate_password_hash('admin123'), 'admin'))
        db.commit()

    db.close()

# ─── SESSION STATE ────────────────────────────────────
def init_session():
    if 'user' not in st.session_state:
        st.session_state.user = None
    if 'page' not in st.session_state:
        st.session_state.page = 'home'
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'booking_step' not in st.session_state:
        st.session_state.booking_step = 1
    if 'booking_data' not in st.session_state:
        st.session_state.booking_data = {}

# ─── HELPERS ─────────────────────────────────────────
STATUS_STEPS = ['Pending', 'Dikonfirmasi', 'Dalam Antrian', 'Proses Servis', 'Selesai']
TIME_SLOTS   = ['08:00','09:00','10:00','11:00','13:00','14:00','15:00','16:00']

def fmt_price(n):
    return f"Rp {int(n):,}".replace(',', '.')

def fmt_date(d):
    if not d:
        return '-'
    try:
        return datetime.strptime(d, '%Y-%m-%d').strftime('%d %B %Y')
    except:
        return d

def get_services():
    db = get_db()
    rows = db.execute('SELECT * FROM services').fetchall()
    db.close()
    return [dict(r) for r in rows]

def get_user_bookings(user_id):
    db = get_db()
    rows = db.execute(
        'SELECT * FROM bookings WHERE user_id = ? ORDER BY created_at DESC', (user_id,)
    ).fetchall()
    db.close()
    return [dict(r) for r in rows]

def get_all_bookings():
    db = get_db()
    rows = db.execute('SELECT * FROM bookings ORDER BY created_at DESC').fetchall()
    db.close()
    return [dict(r) for r in rows]

def get_user_by_id(user_id):
    db = get_db()
    row = db.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    db.close()
    return dict(row) if row else None

def bot_reply(msg):
    msg = msg.lower()
    if any(k in msg for k in ['harga', 'biaya', 'tarif', 'bayar']):
        return ("💰 **Harga layanan kami:**\n"
                "- Ganti Oli: Rp 85.000\n"
                "- Tune Up Lengkap: Rp 250.000\n"
                "- Service Rem: Rp 150.000\n"
                "- Ganti Ban: Rp 120.000\n"
                "- Kelistrikan: Rp 200.000\n"
                "- Rantai & Gear: Rp 75.000")
    if any(k in msg for k in ['jam', 'buka', 'operasional', 'waktu']):
        return "🕐 Kami buka **Senin–Sabtu: 08.00–17.00**, Minggu: 08.00–14.00"
    if any(k in msg for k in ['lokasi', 'alamat', 'dimana']):
        return "📍 **Jl. Raya Moto No. 1, Jakarta Selatan** — dekat tol TB Simatupang"
    if any(k in msg for k in ['booking', 'servis', 'pesan', 'jadwal']):
        return "📅 Silakan klik menu **Booking Servis** di sidebar untuk membuat jadwal servis!"
    if any(k in msg for k in ['mekanik', 'teknisi']):
        return ("👨‍🔧 **Tim Mekanik kami:**\n"
                "- Budi Santoso (Engine) ⭐4.9\n"
                "- Ahmad Rizky (Kelistrikan) ⭐4.8\n"
                "- Sari Dewi (General) ⭐4.7\n"
                "- Dedi Cahyono (Rem & Suspensi) ⭐4.6")
    if any(k in msg for k in ['lama', 'durasi', 'berapa lama']):
        return ("⏱️ **Estimasi durasi:**\n"
                "- Ganti Oli: 30 menit\n"
                "- Tune Up: 90 menit\n"
                "- Service Rem: 45 menit\n"
                "- Kelistrikan: 60 menit")
    return "🤖 Maaf, saya belum paham. Coba tanya: harga, jam buka, lokasi, atau mekanik."

# ─── CSS ─────────────────────────────────────────────
def inject_css():
    st.markdown("""
    <style>
    /* Main theme */
    .stApp { background-color: #0f172a; color: #e2e8f0; }

    /* Metric cards */
    [data-testid="metric-container"] {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 16px;
    }

    /* Buttons */
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #ff5722, #ff7043);
        border: none;
        color: white;
    }

    /* Service card */
    .service-card {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 12px;
    }
    .service-card h4 { color: #ff5722; margin: 0 0 8px 0; }
    .service-card .price { color: #00bcd4; font-size: 1.2em; font-weight: 700; }

    /* Status badge */
    .status-pending    { color: #ffa726; font-weight: 700; }
    .status-confirmed  { color: #42a5f5; font-weight: 700; }
    .status-progress   { color: #ab47bc; font-weight: 700; }
    .status-done       { color: #66bb6a; font-weight: 700; }

    /* Chat bubble */
    .chat-user { background: #ff5722; color: white; border-radius: 12px 12px 2px 12px; padding: 10px 14px; margin: 4px 0; display: inline-block; max-width: 80%; float: right; clear: both; }
    .chat-bot  { background: rgba(255,255,255,0.1); color: #e2e8f0; border-radius: 12px 12px 12px 2px; padding: 10px 14px; margin: 4px 0; display: inline-block; max-width: 80%; float: left; clear: both; }
    .chat-wrap { overflow: hidden; margin: 6px 0; }

    /* Booking summary */
    .summary-box {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 10px;
        padding: 16px;
        margin: 8px 0;
    }

    /* Progress bar step */
    .step-bar { display: flex; gap: 8px; margin-bottom: 20px; }
    .step-item { flex: 1; text-align: center; padding: 8px; border-radius: 8px; font-size: 0.85em; font-weight: 600; }
    .step-active   { background: #ff5722; color: white; }
    .step-done     { background: #2d6a4f; color: #b7e4c7; }
    .step-inactive { background: rgba(255,255,255,0.05); color: #64748b; }

    /* Sidebar */
    section[data-testid="stSidebar"] { background: #1e293b; }
    section[data-testid="stSidebar"] .stButton > button { width: 100%; text-align: left; background: transparent; border: none; color: #94a3b8; padding: 10px 16px; }
    section[data-testid="stSidebar"] .stButton > button:hover { background: rgba(255,87,34,0.1); color: #ff5722; }

    /* Hide streamlit branding */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header { visibility: hidden; }
    </style>
    """, unsafe_allow_html=True)

# ─── AUTH PAGES ──────────────────────────────────────
def page_login():
    st.markdown("## 🔐 Masuk ke MotoPulse")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            email    = st.text_input("Email", placeholder="email@contoh.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button("Masuk Sekarang", use_container_width=True, type="primary")

        if submitted:
            if not email or not password:
                st.error("Email dan password wajib diisi.")
            else:
                db = get_db()
                row = db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
                db.close()
                if row and check_password_hash(row['password'], password):
                    st.session_state.user = dict(row)
                    st.session_state.page = 'home'
                    st.success(f"Selamat datang, {row['name']}! 🎉")
                    st.rerun()
                else:
                    st.error("Email atau password salah.")

        st.markdown("---")
        st.markdown("Belum punya akun?")
        if st.button("Daftar Sekarang", use_container_width=True):
            st.session_state.page = 'register'
            st.rerun()

        st.info("🔑 **Admin demo:** admin@motopulse.id / admin123")

def page_register():
    st.markdown("## 📝 Daftar Akun Baru")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("register_form"):
            name     = st.text_input("Nama Lengkap", placeholder="Nama kamu")
            phone    = st.text_input("No. HP", placeholder="08xxxxxxxxxx")
            email    = st.text_input("Email", placeholder="email@contoh.com")
            password = st.text_input("Password", type="password", placeholder="Min. 6 karakter")
            submitted = st.form_submit_button("Buat Akun", use_container_width=True, type="primary")

        if submitted:
            if not all([name, phone, email, password]):
                st.error("Semua field wajib diisi.")
            elif len(password) < 6:
                st.error("Password minimal 6 karakter.")
            else:
                db = get_db()
                existing = db.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()
                if existing:
                    st.error("Email sudah digunakan.")
                    db.close()
                else:
                    user_id = str(uuid.uuid4())
                    db.execute(
                        'INSERT INTO users (id, name, phone, email, password, role) VALUES (?,?,?,?,?,?)',
                        (user_id, name, phone, email, generate_password_hash(password), 'user')
                    )
                    db.commit()
                    db.close()
                    st.success("Akun berhasil dibuat! Silakan masuk.")
                    st.session_state.page = 'login'
                    st.rerun()

        st.markdown("---")
        if st.button("Sudah punya akun? Masuk", use_container_width=True):
            st.session_state.page = 'login'
            st.rerun()

# ─── HOME PAGE ────────────────────────────────────────
def page_home():
    user = st.session_state.user

    # Hero
    st.markdown("""
    <div style='background: linear-gradient(135deg, #1e293b, #0f172a);
                border: 1px solid rgba(255,87,34,0.3);
                border-radius: 16px; padding: 40px; margin-bottom: 24px; text-align: center;'>
        <h1 style='color: #ff5722; font-size: 2.5em; margin: 0;'>🏍️ MotoPulse</h1>
        <p style='color: #94a3b8; font-size: 1.1em; margin: 12px 0;'>
            Servis Motor Tanpa Antre dengan Teknologi Pintar
        </p>
        <div style='display: flex; justify-content: center; gap: 40px; margin-top: 20px;'>
            <div><span style='color:#ff5722;font-size:1.8em;font-weight:700;'>15k+</span><br/>
                 <span style='color:#64748b;font-size:0.85em;'>Motor Servis</span></div>
            <div><span style='color:#ff5722;font-size:1.8em;font-weight:700;'>99%</span><br/>
                 <span style='color:#64748b;font-size:0.85em;'>Kepuasan</span></div>
            <div><span style='color:#ff5722;font-size:1.8em;font-weight:700;'>4.9⭐</span><br/>
                 <span style='color:#64748b;font-size:0.85em;'>Rating</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # CTA buttons
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🔧 Booking Servis Sekarang", use_container_width=True, type="primary"):
            if not user:
                st.session_state.page = 'login'
            else:
                st.session_state.page = 'booking'
                st.session_state.booking_step = 1
                st.session_state.booking_data = {}
            st.rerun()
    with col2:
        if st.button("📍 Lacak Status Booking", use_container_width=True):
            if not user:
                st.session_state.page = 'login'
            else:
                st.session_state.page = 'tracker'
            st.rerun()
    with col3:
        if st.button("🤖 Tanya MotoBot AI", use_container_width=True):
            st.session_state.page = 'chatbot'
            st.rerun()

    st.markdown("---")

    # Services grid
    st.markdown("### 🛠️ Paket Layanan Kami")
    services = get_services()
    cols = st.columns(3)
    for i, svc in enumerate(services):
        with cols[i % 3]:
            popular = "🔥 Populer" if svc['popular'] else ""
            st.markdown(f"""
            <div class='service-card'>
                <h4>{svc['name']} {popular}</h4>
                <p style='color:#94a3b8;font-size:0.9em;'>{svc['description']}</p>
                <p style='color:#64748b;font-size:0.85em;'>⏱️ {svc['duration']}</p>
                <span class='price'>{fmt_price(svc['price'])}</span>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # Features
    st.markdown("### ✨ Kenapa MotoPulse?")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.info("⚡ **Tanpa Antri**\n\nDatang sesuai slot jam booking. Motor langsung ditangani mekanik khusus.")
    with c2:
        st.info("📡 **Tracking Real-time**\n\nPantau status pengerjaan motor dari Pending hingga Selesai.")
    with c3:
        st.info("🛡️ **Sparepart Original**\n\nHanya suku cadang original dengan garansi 7 hari setelah servis.")

# ─── BOOKING PAGE ─────────────────────────────────────
def page_booking():
    user = st.session_state.user
    step = st.session_state.booking_step
    data = st.session_state.booking_data

    st.markdown("## 🔧 Form Booking Servis")

    # Step indicator
    steps_html = ""
    labels = ["1. Layanan", "2. Data Diri", "3. Jadwal", "4. Konfirmasi"]
    for i, label in enumerate(labels):
        s = i + 1
        css = "step-active" if s == step else ("step-done" if s < step else "step-inactive")
        steps_html += f"<div class='step-item {css}'>{label}</div>"
    st.markdown(f"<div class='step-bar'>{steps_html}</div>", unsafe_allow_html=True)

    # ── STEP 1: Pilih Layanan ──
    if step == 1:
        st.markdown("### Pilih Jenis Layanan")
        services = get_services()
        selected = data.get('service_ids', [])

        for svc in services:
            checked = svc['id'] in selected
            col_check, col_info, col_price = st.columns([0.5, 4, 1.5])
            with col_check:
                val = st.checkbox("", value=checked, key=f"svc_{svc['id']}")
            with col_info:
                st.markdown(f"**{svc['name']}** {'🔥' if svc['popular'] else ''}")
                st.caption(f"{svc['description']} • {svc['duration']}")
            with col_price:
                st.markdown(f"**{fmt_price(svc['price'])}**")

            if val and svc['id'] not in selected:
                selected.append(svc['id'])
            elif not val and svc['id'] in selected:
                selected.remove(svc['id'])

        data['service_ids'] = selected
        total = sum(s['price'] for s in services if s['id'] in selected)
        data['total_price'] = total

        st.markdown(f"**Total: {fmt_price(total)}** ({len(selected)} layanan dipilih)")

        if st.button("Lanjut →", type="primary", use_container_width=True):
            if not selected:
                st.error("⚠️ Pilih minimal 1 layanan.")
            else:
                st.session_state.booking_step = 2
                st.session_state.booking_data = data
                st.rerun()

    # ── STEP 2: Data Diri & Motor ──
    elif step == 2:
        st.markdown("### Data Pelanggan & Motor")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Informasi Pelanggan**")
            name  = st.text_input("Nama Lengkap *", value=data.get('cust_name', user['name']))
            phone = st.text_input("No. HP *", value=data.get('cust_phone', user.get('phone', '')))
            email = st.text_input("Email", value=data.get('cust_email', user['email']))
        with col2:
            st.markdown("**Informasi Motor**")
            brand = st.selectbox("Merek Motor *",
                                 ["", "Honda", "Yamaha", "Suzuki", "Kawasaki", "Vespa", "Lainnya"],
                                 index=["", "Honda", "Yamaha", "Suzuki", "Kawasaki", "Vespa", "Lainnya"].index(data.get('motor_brand', '')))
            model = st.text_input("Model / Tipe *", value=data.get('motor_model', ''), placeholder="cth: Beat, NMAX")
            plate = st.text_input("Nomor Plat *", value=data.get('motor_plate', ''), placeholder="cth: B 1234 AB")
            year  = st.text_input("Tahun", value=data.get('motor_year', ''), placeholder="cth: 2021")
            color = st.text_input("Warna", value=data.get('motor_color', ''), placeholder="cth: Hitam")

        col_back, col_next = st.columns(2)
        with col_back:
            if st.button("← Kembali", use_container_width=True):
                st.session_state.booking_step = 1
                st.rerun()
        with col_next:
            if st.button("Lanjut →", type="primary", use_container_width=True):
                if not name or not phone or not brand or not model or not plate:
                    st.error("⚠️ Lengkapi semua field wajib (*).")
                else:
                    data.update({
                        'cust_name': name, 'cust_phone': phone, 'cust_email': email,
                        'motor_brand': brand, 'motor_model': model, 'motor_plate': plate,
                        'motor_year': year, 'motor_color': color
                    })
                    st.session_state.booking_step = 3
                    st.session_state.booking_data = data
                    st.rerun()

    # ── STEP 3: Jadwal ──
    elif step == 3:
        st.markdown("### Pilih Jadwal Servis")

        booking_date = st.date_input("Tanggal Servis *",
                                     min_value=datetime.today(),
                                     value=datetime.today())
        time_slot = st.selectbox("Jam Servis *", TIME_SLOTS,
                                 index=TIME_SLOTS.index(data.get('time_slot', TIME_SLOTS[0])))

        col_back, col_next = st.columns(2)
        with col_back:
            if st.button("← Kembali", use_container_width=True):
                st.session_state.booking_step = 2
                st.rerun()
        with col_next:
            if st.button("Lanjut →", type="primary", use_container_width=True):
                data['booking_date'] = booking_date.strftime('%Y-%m-%d')
                data['time_slot']    = time_slot
                st.session_state.booking_step = 4
                st.session_state.booking_data = data
                st.rerun()

    # ── STEP 4: Konfirmasi ──
    elif step == 4:
        st.markdown("### Konfirmasi Booking")

        services = get_services()
        selected_svcs = [s for s in services if s['id'] in data.get('service_ids', [])]

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            <div class='summary-box'>
                <b>👤 Pelanggan</b><br/>
                Nama: {data.get('cust_name', '-')}<br/>
                HP: {data.get('cust_phone', '-')}<br/>
                Email: {data.get('cust_email', '-')}
            </div>
            """, unsafe_allow_html=True)
            st.markdown(f"""
            <div class='summary-box'>
                <b>🏍️ Motor</b><br/>
                {data.get('motor_brand', '-')} {data.get('motor_model', '-')}<br/>
                Plat: {data.get('motor_plate', '-')}<br/>
                Tahun: {data.get('motor_year', '-')} | Warna: {data.get('motor_color', '-')}
            </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div class='summary-box'>
                <b>📅 Jadwal</b><br/>
                Tanggal: {fmt_date(data.get('booking_date', ''))}<br/>
                Jam: {data.get('time_slot', '-')}
            </div>
            """, unsafe_allow_html=True)
            svc_list = "<br/>".join([f"• {s['name']} — {fmt_price(s['price'])}" for s in selected_svcs])
            st.markdown(f"""
            <div class='summary-box'>
                <b>🛠️ Layanan</b><br/>
                {svc_list}<br/><br/>
                <b>Total: {fmt_price(data.get('total_price', 0))}</b><br/>
                Pembayaran: Cash di lokasi
            </div>
            """, unsafe_allow_html=True)

        st.info("💵 Pembayaran dilakukan langsung di bengkel saat servis selesai.")

        col_back, col_submit = st.columns(2)
        with col_back:
            if st.button("← Kembali", use_container_width=True):
                st.session_state.booking_step = 3
                st.rerun()
        with col_submit:
            if st.button("✅ Konfirmasi & Buat Booking", type="primary", use_container_width=True):
                booking_id = 'BK-' + str(uuid.uuid4())[:8].upper()
                db = get_db()
                db.execute('''
                    INSERT INTO bookings
                    (id, user_id, service_items, booking_date, time_slot, status,
                     amount_due, motor_brand, motor_model, motor_plate, motor_year, motor_color)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                ''', (
                    booking_id, user['id'],
                    json.dumps(data.get('service_ids', [])),
                    data.get('booking_date'), data.get('time_slot'),
                    'Pending', data.get('total_price', 0),
                    data.get('motor_brand'), data.get('motor_model'),
                    data.get('motor_plate'), data.get('motor_year'), data.get('motor_color')
                ))
                db.commit()
                db.close()

                st.success(f"🎉 Booking **{booking_id}** berhasil dibuat!")
                st.balloons()
                st.session_state.booking_step = 1
                st.session_state.booking_data = {}

                import time
                time.sleep(2)
                st.session_state.page = 'tracker'
                st.rerun()

# ─── TRACKER PAGE ─────────────────────────────────────
def page_tracker():
    user = st.session_state.user
    st.markdown("## 📍 Lacak Status Booking")

    bookings = get_user_bookings(user['id'])

    if not bookings:
        st.info("Belum ada booking. Yuk buat booking pertamamu!")
        if st.button("🔧 Buat Booking Sekarang", type="primary"):
            st.session_state.page = 'booking'
            st.session_state.booking_step = 1
            st.session_state.booking_data = {}
            st.rerun()
        return

    services_all = {s['id']: s for s in get_services()}

    for b in bookings:
        status_idx = STATUS_STEPS.index(b['status']) if b['status'] in STATUS_STEPS else 0
        pct = [0, 25, 50, 75, 100][status_idx]

        status_colors = {
            'Pending': '🟡', 'Dikonfirmasi': '🔵',
            'Dalam Antrian': '🟣', 'Proses Servis': '🟣', 'Selesai': '🟢'
        }
        icon = status_colors.get(b['status'], '⚪')

        with st.expander(f"{icon} **{b['id']}** — {b['motor_brand']} {b['motor_model']} | {fmt_date(b['booking_date'])} {b['time_slot']} | {b['status']}"):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**🏍️ Motor:** {b['motor_brand']} {b['motor_model']}")
                st.markdown(f"**🔢 Plat:** {b['motor_plate']}")
                st.markdown(f"**📅 Jadwal:** {fmt_date(b['booking_date'])} pukul {b['time_slot']}")
                st.markdown(f"**💰 Total:** {fmt_price(b['amount_due'])}")
            with col2:
                svc_ids = json.loads(b['service_items']) if b.get('service_items') else []
                svc_names = [services_all[sid]['name'] for sid in svc_ids if sid in services_all]
                st.markdown(f"**🛠️ Layanan:** {', '.join(svc_names) if svc_names else '-'}")
                st.markdown(f"**👨‍🔧 Mekanik:** {b.get('mechanic') or 'Menunggu penugasan'}")
                if b.get('notes'):
                    st.markdown(f"**📝 Catatan:** {b['notes']}")

            st.markdown("**Progress Status:**")
            st.progress(pct / 100)
            cols = st.columns(5)
            for i, s in enumerate(STATUS_STEPS):
                with cols[i]:
                    if i < status_idx:
                        st.markdown(f"✅ ~~{s}~~")
                    elif i == status_idx:
                        st.markdown(f"**▶️ {s}**")
                    else:
                        st.markdown(f"⬜ {s}")

# ─── ADMIN PAGE ──────────────────────────────────────
def page_admin():
    user = st.session_state.user
    if user.get('role') != 'admin':
        st.error("🔒 Akses ditolak. Halaman ini hanya untuk admin.")
        return

    st.markdown("## 🛠️ Admin Dashboard — MotoPulse")

    bookings = get_all_bookings()
    db = get_db()
    total_users = db.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0]
    revenue = db.execute("SELECT SUM(amount_due) FROM bookings WHERE status='Selesai'").fetchone()[0] or 0
    db.close()

    # Stats
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📋 Total Booking", len(bookings))
    col2.metric("⏳ Pending", sum(1 for b in bookings if b['status'] == 'Pending'))
    col3.metric("⚙️ Sedang Servis", sum(1 for b in bookings if b['status'] in ['Dalam Antrian', 'Proses Servis']))
    col4.metric("✅ Selesai", sum(1 for b in bookings if b['status'] == 'Selesai'))

    st.markdown(f"**👥 Total User:** {total_users} | **💰 Total Revenue:** {fmt_price(revenue)}")
    st.markdown("---")

    # Filter
    status_filter = st.selectbox("Filter Status", ["Semua"] + STATUS_STEPS)
    search = st.text_input("🔍 Cari ID / nama motor / plat")

    filtered = bookings
    if status_filter != "Semua":
        filtered = [b for b in filtered if b['status'] == status_filter]
    if search:
        q = search.lower()
        filtered = [b for b in filtered if
                    q in b['id'].lower() or
                    q in (b.get('motor_plate') or '').lower() or
                    q in (b.get('motor_brand') or '').lower()]

    st.markdown(f"**{len(filtered)} booking ditemukan**")

    services_all = {s['id']: s for s in get_services()}

    for b in filtered:
        user_info = get_user_by_id(b['user_id']) or {}
        svc_ids   = json.loads(b['service_items']) if b.get('service_items') else []
        svc_names = [services_all[sid]['name'] for sid in svc_ids if sid in services_all]

        with st.expander(f"**{b['id']}** | {user_info.get('name', 'User')} | {b['motor_brand']} {b['motor_model']} {b['motor_plate']} | {b['status']}"):
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.markdown(f"**Pelanggan:** {user_info.get('name', '-')}")
                st.markdown(f"**HP:** {user_info.get('phone', '-')}")
                st.markdown(f"**Motor:** {b['motor_brand']} {b['motor_model']} — {b['motor_plate']}")
                st.markdown(f"**Jadwal:** {fmt_date(b['booking_date'])} pukul {b['time_slot']}")
            with col2:
                st.markdown(f"**Layanan:** {', '.join(svc_names) or '-'}")
                st.markdown(f"**Total:** {fmt_price(b['amount_due'])}")
                st.markdown(f"**Mekanik:** {b.get('mechanic') or '-'}")
            with col3:
                new_status = st.selectbox(
                    "Ubah Status",
                    STATUS_STEPS,
                    index=STATUS_STEPS.index(b['status']) if b['status'] in STATUS_STEPS else 0,
                    key=f"status_{b['id']}"
                )
                new_mechanic = st.text_input("Mekanik", value=b.get('mechanic') or '', key=f"mech_{b['id']}")
                new_notes    = st.text_area("Catatan", value=b.get('notes') or '', key=f"notes_{b['id']}", height=60)

                if st.button("💾 Simpan", key=f"save_{b['id']}", type="primary"):
                    db = get_db()
                    db.execute(
                        'UPDATE bookings SET status=?, mechanic=?, notes=? WHERE id=?',
                        (new_status, new_mechanic, new_notes, b['id'])
                    )
                    db.commit()
                    db.close()
                    st.success("✅ Berhasil diperbarui!")
                    st.rerun()

# ─── CHATBOT PAGE ─────────────────────────────────────
def page_chatbot():
    st.markdown("## 🤖 MotoBot AI — Asisten Virtual MotoPulse")

    if not st.session_state.chat_history:
        user = st.session_state.user
        greeting = (f"Halo, {user['name']}! 👋 Saya MotoBot. Tanya apa saja tentang servis motor!"
                    if user else
                    "Halo! 👋 Saya MotoBot. Tanya apa saja tentang servis motor atau booking jadwal!")
        st.session_state.chat_history.append(('bot', greeting))

    # Display chat history
    chat_html = ""
    for sender, msg in st.session_state.chat_history:
        if sender == 'user':
            chat_html += f"<div class='chat-wrap'><div class='chat-user'>{msg}</div></div>"
        else:
            chat_html += f"<div class='chat-wrap'><div class='chat-bot'>{msg}</div></div>"

    st.markdown(f"<div style='min-height:300px;padding:16px;background:rgba(255,255,255,0.03);border-radius:12px;margin-bottom:16px;overflow-y:auto;'>{chat_html}</div>", unsafe_allow_html=True)

    # Quick replies
    st.markdown("**Pertanyaan cepat:**")
    qcols = st.columns(5)
    quick = ["💰 Harga", "📅 Cara Booking", "🕐 Jam Buka", "📍 Lokasi", "👨‍🔧 Mekanik"]
    for i, q in enumerate(quick):
        with qcols[i]:
            if st.button(q, key=f"quick_{i}", use_container_width=True):
                reply = bot_reply(q)
                st.session_state.chat_history.append(('user', q))
                st.session_state.chat_history.append(('bot', reply))
                st.rerun()

    # Input
    with st.form("chat_form", clear_on_submit=True):
        col_inp, col_btn = st.columns([5, 1])
        with col_inp:
            user_msg = st.text_input("Ketik pesan...", label_visibility="collapsed", placeholder="Ketik pesan...")
        with col_btn:
            send = st.form_submit_button("Kirim", use_container_width=True, type="primary")

    if send and user_msg.strip():
        reply = bot_reply(user_msg)
        st.session_state.chat_history.append(('user', user_msg))
        st.session_state.chat_history.append(('bot', reply))

        # Save to DB if logged in
        if st.session_state.user:
            db = get_db()
            db.execute(
                'INSERT INTO chat_messages (id, user_id, message, response) VALUES (?,?,?,?)',
                (str(uuid.uuid4()), st.session_state.user['id'], user_msg, reply)
            )
            db.commit()
            db.close()
        st.rerun()

    if st.button("🗑️ Hapus Riwayat Chat"):
        st.session_state.chat_history = []
        st.rerun()

# ─── SIDEBAR ──────────────────────────────────────────
def render_sidebar():
    user = st.session_state.user

    with st.sidebar:
        st.markdown("""
        <div style='text-align:center; padding: 20px 0 10px;'>
            <span style='font-size:2em;'>🏍️</span>
            <h2 style='color:#ff5722; margin:4px 0;'>MotoPulse</h2>
            <p style='color:#64748b; font-size:0.8em;'>Premium Motorcycle Care</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        if user:
            st.markdown(f"👤 **{user['name']}**")
            st.caption(f"{'🛡️ Admin' if user['role'] == 'admin' else '🙋 User'} • {user['email']}")
            st.markdown("---")

        # Navigation
        nav_items = [
            ("🏠 Beranda",         "home"),
            ("🔧 Booking Servis",  "booking"),
            ("📍 Lacak Status",    "tracker"),
            ("🤖 MotoBot AI",      "chatbot"),
        ]
        if user and user.get('role') == 'admin':
            nav_items.append(("⚙️ Admin Panel", "admin"))

        for label, page_key in nav_items:
            # Require login for booking, tracker, admin
            if page_key in ['booking', 'tracker', 'admin'] and not user:
                if st.button(f"🔒 {label.split(' ',1)[1]}", use_container_width=True, key=f"nav_{page_key}"):
                    st.session_state.page = 'login'
                    st.rerun()
            else:
                if st.button(label, use_container_width=True, key=f"nav_{page_key}"):
                    if page_key == 'booking':
                        st.session_state.booking_step = 1
                        st.session_state.booking_data = {}
                    st.session_state.page = page_key
                    st.rerun()

        st.markdown("---")

        if user:
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.user = None
                st.session_state.page = 'home'
                st.session_state.chat_history = []
                st.rerun()
        else:
            if st.button("🔐 Masuk", use_container_width=True, type="primary"):
                st.session_state.page = 'login'
                st.rerun()
            if st.button("📝 Daftar", use_container_width=True):
                st.session_state.page = 'register'
                st.rerun()

        st.markdown("---")
        st.caption("© 2024 MotoPulse\nPremium Motorcycle Care")

# ─── MAIN ────────────────────────────────────────────
def main():
    init_db()
    init_session()
    inject_css()
    render_sidebar()

    page = st.session_state.page
    user = st.session_state.user

    # Auth guard
    if page in ['booking', 'tracker', 'admin'] and not user:
        page = 'login'

    page_map = {
        'home':     page_home,
        'login':    page_login,
        'register': page_register,
        'booking':  page_booking,
        'tracker':  page_tracker,
        'admin':    page_admin,
        'chatbot':  page_chatbot,
    }

    page_map.get(page, page_home)()

if __name__ == '__main__':
    main()