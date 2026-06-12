"""
MotoPulse - Backend Flask API
Motorcycle Service Booking System
"""

import json
from flask import Flask, request, jsonify, send_from_directory
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import sqlite3
import os
import uuid
from functools import wraps
from config import config

app = Flask(__name__, static_folder='.', static_url_path='')
app.config.from_object(config.get(os.getenv('FLASK_ENV', 'development'), config['default']))
app.config['SECRET_KEY'] = app.config.get('SECRET_KEY', 'motopulse_secret_key_2024')
app.config['DATABASE'] = app.config.get('DATABASE', 'motopulse.db')


def fmtDate(date_str):
    if not date_str:
        return ''
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').strftime('%d %B %Y')
    except ValueError:
        return date_str

STATUS_STEPS = ['Pending', 'Dikonfirmasi', 'Dalam Antrian', 'Proses Servis', 'Selesai']

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ─── DATABASE ────────────────────────────────────────
def get_db():
    """Get database connection"""
    db = sqlite3.connect(app.config['DATABASE'], check_same_thread=False)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    """Initialize database tables"""
    db = get_db()
    cursor = db.cursor()
    
    # Users table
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
    
    # Services table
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
    
    # Bookings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            service_id TEXT,
            service_items TEXT,
            booking_date TEXT NOT NULL,
            time_slot TEXT NOT NULL,
            mechanic TEXT,
            status TEXT DEFAULT 'Pending',
            payment_method TEXT DEFAULT 'Cash',
            payment_status TEXT DEFAULT 'Unpaid',
            payment_reference TEXT,
            amount_due REAL DEFAULT 0,
            motor_brand TEXT,
            motor_model TEXT,
            motor_plate TEXT,
            motor_year TEXT,
            motor_color TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    
    cursor.execute('PRAGMA table_info(bookings)')
    existing_columns = [row['name'] for row in cursor.fetchall()]
    for column, column_type in {
        'service_items': 'TEXT',
        'mechanic': 'TEXT',
        'payment_method': 'TEXT',
        'payment_status': 'TEXT',
        'payment_reference': 'TEXT',
        'amount_due': 'REAL',
        'motor_brand': 'TEXT',
        'motor_model': 'TEXT',
        'motor_plate': 'TEXT',
        'motor_year': 'TEXT',
        'motor_color': 'TEXT',
        'notes': 'TEXT',
    }.items():
        if column not in existing_columns:
            try:
                cursor.execute(f'ALTER TABLE bookings ADD COLUMN {column} {column_type}')
                db.commit()
            except sqlite3.OperationalError as exc:
                if 'duplicate column' not in str(exc).lower():
                    raise
                db.rollback()
    
    # Chat messages table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            message TEXT NOT NULL,
            response TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    
    db.commit()
    
    # Seed default services if empty
    cursor.execute('SELECT COUNT(*) as count FROM services')
    if cursor.fetchone()['count'] == 0:
        services = [
            ('ganti_oli', 'Ganti Oli', 'Oli mesin premium multi-grade', 85000, '30 menit', 0),
            ('tune_up', 'Tune Up Lengkap', 'Busi, filter udara, karburator', 250000, '90 menit', 1),
            ('rem', 'Service Rem', 'Kampas rem, cek kabel & hidrolik', 150000, '45 menit', 0),
            ('ban', 'Ganti Ban', 'Tambal, ganti ban luar/dalam', 120000, '30 menit', 0),
            ('kelistrikan', 'Kelistrikan', 'Aki, kabel, starter & lampu', 200000, '60 menit', 0),
            ('rantai', 'Rantai & Gear', 'Kencangkan / ganti rantai & gear', 75000, '30 menit', 0),
        ]
        cursor.executemany(
            'INSERT INTO services VALUES (?, ?, ?, ?, ?, ?)',
            services
        )
        db.commit()
    
    # Seed admin account if not exists
    cursor.execute("SELECT * FROM users WHERE email = ?", ('admin@motopulse.id',))
    if not cursor.fetchone():
        admin_id = str(uuid.uuid4())
        cursor.execute('''
            INSERT INTO users (id, name, phone, email, password, role)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            admin_id,
            'Administrator',
            '081200000000',
            'admin@motopulse.id',
            generate_password_hash('admin123'),
            'admin'
        ))
        db.commit()
    
    db.close()

# ─── USER MODEL ──────────────────────────────────────
class User(UserMixin):
    def __init__(self, id, name, email, phone, role):
        self.id = id
        self.name = name
        self.email = email
        self.phone = phone
        self.role = role
    
    def is_admin(self):
        return self.role == 'admin'

@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    user_row = cursor.fetchone()
    db.close()
    
    if user_row:
        return User(user_row['id'], user_row['name'], user_row['email'], user_row['phone'], user_row['role'])
    return None

# ─── AUTH ROUTES ─────────────────────────────────────
@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register new user"""
    data = request.get_json(silent=True)
    if not data or not all(k in data for k in ['name', 'phone', 'email', 'password']):
        return jsonify({'ok': False, 'msg': 'Missing required fields or invalid JSON'}), 400
    
    db = get_db()
    cursor = db.cursor()
    
    # Check if email exists
    cursor.execute('SELECT * FROM users WHERE email = ?', (data['email'],))
    if cursor.fetchone():
        db.close()
        return jsonify({'ok': False, 'msg': 'Email sudah digunakan.'}), 400
    
    # Create new user
    user_id = str(uuid.uuid4())
    try:
        cursor.execute('''
            INSERT INTO users (id, name, phone, email, password, role)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            user_id,
            data['name'],
            data['phone'],
            data['email'],
            generate_password_hash(data['password']),
            'user'
        ))
        db.commit()
        
        # ✅ FIX: tambah data['phone'] sebagai argument ke-4
        user = User(user_id, data['name'], data['email'], data['phone'], 'user')
        login_user(user)
        
        db.close()
        return jsonify({
            'ok': True,
            'msg': 'Registrasi berhasil',
            'user': {
                'id': user.id,
                'name': user.name,
                'phone': user.phone,
                'email': user.email,
                'role': user.role
            }
        }), 201
    except Exception as e:
        db.close()
        return jsonify({'ok': False, 'msg': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user"""
    data = request.get_json(silent=True)
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'ok': False, 'msg': 'Email dan password diperlukan'}), 400
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM users WHERE email = ?', (data['email'],))
    user_row = cursor.fetchone()
    db.close()
    
    if not user_row or not check_password_hash(user_row['password'], data['password']):
        return jsonify({'ok': False, 'msg': 'Email atau password salah'}), 401
    
    # ✅ FIX: tambah user_row['phone'] sebagai argument ke-4
    user = User(user_row['id'], user_row['name'], user_row['email'], user_row['phone'], user_row['role'])
    login_user(user)
    
    return jsonify({
        'ok': True,
        'msg': 'Login berhasil',
        'user': {
            'id': user.id,
            'name': user.name,
            'phone': user.phone,
            'email': user.email,
            'role': user.role
        }
    }), 200

@app.route('/api/auth/logout', methods=['POST'])
@login_required
def logout():
    """Logout user"""
    logout_user()
    return jsonify({'ok': True, 'msg': 'Logout berhasil'}), 200

@app.route('/api/auth/profile', methods=['GET'])
@login_required
def get_profile():
    """Get current user profile"""
    return jsonify({
        'ok': True,
        'user': {
            'id': current_user.id,
            'name': current_user.name,
            'phone': current_user.phone,
            'email': current_user.email,
            'role': current_user.role
        }
    }), 200

# ─── SERVICES ROUTES ─────────────────────────────────
@app.route('/api/services', methods=['GET'])
def get_services():
    """Get all services"""
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM services')
    services = [dict(row) for row in cursor.fetchall()]
    db.close()
    
    return jsonify({'ok': True, 'services': services}), 200

# ─── BOOKINGS ROUTES ─────────────────────────────────
@app.route('/api/bookings', methods=['POST'])
@login_required
def create_booking():
    """Create new booking"""
    data = request.get_json(silent=True) or {}
    motor = data.get('motor') or {}

    service_ids = data.get('service_ids')
    if service_ids is None:
        service_ids = data.get('services')

    if isinstance(service_ids, dict):
        service_ids = [service_ids.get('id')] if service_ids.get('id') else []
    elif isinstance(service_ids, str):
        service_ids = [service_ids]
    elif isinstance(service_ids, list):
        normalized = []
        for item in service_ids:
            if isinstance(item, dict):
                if item.get('id'):
                    normalized.append(item['id'])
            else:
                normalized.append(item)
        service_ids = normalized
    else:
        service_ids = []

    booking_date = data.get('booking_date') or data.get('bookingDate') or data.get('date')
    time_slot = data.get('time_slot') or data.get('timeSlot')

    if not booking_date or not time_slot or not service_ids:
        return jsonify({'ok': False, 'msg': 'Missing required fields or invalid JSON'}), 400

    if not isinstance(service_ids, list) or not service_ids:
        return jsonify({'ok': False, 'msg': 'service_ids harus berupa daftar layanan'}), 400

    if not motor.get('brand') or not motor.get('model') or not motor.get('plate'):
        return jsonify({'ok': False, 'msg': 'Informasi motor tidak lengkap'}), 400

    db = get_db()
    cursor = db.cursor()
    placeholders = ','.join('?' for _ in service_ids)
    cursor.execute(f'SELECT id, price FROM services WHERE id IN ({placeholders})', tuple(service_ids))
    service_rows = cursor.fetchall()
    if len(service_rows) != len(set(service_ids)):
        db.close()
        return jsonify({'ok': False, 'msg': 'Salah satu layanan tidak ditemukan'}), 404

    amount_due = sum(row['price'] for row in service_rows)
    booking_id = 'BK-' + str(uuid.uuid4())[:8].upper()
    payment_method = 'Cash'
    payment_status = 'Due at Service'
    payment_reference = ''
    service_items = json.dumps(service_ids)
    first_service_id = service_ids[0]

    try:
        cursor.execute('''
            INSERT INTO bookings (id, user_id, service_id, service_items, booking_date, time_slot, status,
                                  payment_method, payment_status, payment_reference, amount_due,
                                  motor_brand, motor_model, motor_plate, motor_year, motor_color)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            booking_id,
            current_user.id,
            first_service_id,
            service_items,
            booking_date,
            time_slot,
            'Pending',
            payment_method,
            payment_status,
            payment_reference,
            amount_due,
            motor.get('brand'),
            motor.get('model'),
            motor.get('plate'),
            motor.get('year'),
            motor.get('color')
        ))
        db.commit()
        db.close()

        return jsonify({
            'ok': True,
            'msg': 'Booking berhasil dibuat',
            'booking_id': booking_id,
            'payment': {
                'method': payment_method,
                'status': payment_status,
                'reference': payment_reference,
                'amount_due': amount_due
            }
        }), 201
    except Exception as e:
        db.close()
        return jsonify({'ok': False, 'msg': str(e)}), 500

@app.route('/api/bookings', methods=['GET'])
@login_required
def get_bookings():
    """Get user bookings"""
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM bookings WHERE user_id = ? ORDER BY created_at DESC', (current_user.id,))
    rows = cursor.fetchall()
    bookings = []
    for row in rows:
        booking = dict(row)
        if booking.get('service_items'):
            service_ids = json.loads(booking['service_items'])
        else:
            service_ids = [booking['service_id']] if booking.get('service_id') else []

        cursor.execute(f"SELECT * FROM services WHERE id IN ({','.join('?' for _ in service_ids)})", tuple(service_ids)) if service_ids else None
        services = [dict(s) for s in cursor.fetchall()] if service_ids else []

        booking['service_items'] = service_ids
        booking['services'] = services
        booking['date'] = fmtDate(booking['booking_date']) if booking.get('booking_date') else ''
        booking['statusIdx'] = STATUS_STEPS.index(booking['status']) if booking['status'] in STATUS_STEPS else 0
        booking['customer'] = {
            'name': current_user.name,
            'phone': current_user.phone,
            'email': current_user.email
        }
        booking['motor'] = {
            'brand': booking.get('motor_brand') or '',
            'model': booking.get('motor_model') or '',
            'plate': booking.get('motor_plate') or '',
            'year': booking.get('motor_year') or '',
            'color': booking.get('motor_color') or ''
        }
        bookings.append(booking)
    db.close()
    return jsonify({'ok': True, 'bookings': bookings}), 200

@app.route('/api/bookings/<booking_id>', methods=['GET'])
@login_required
def get_booking(booking_id):
    """Get booking details"""
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM bookings WHERE id = ? AND user_id = ?', (booking_id, current_user.id))
    booking = cursor.fetchone()
    if not booking:
        db.close()
        return jsonify({'ok': False, 'msg': 'Booking tidak ditemukan'}), 404
    booking_data = dict(booking)
    if booking_data.get('service_items'):
        service_ids = json.loads(booking_data['service_items'])
    else:
        service_ids = [booking_data['service_id']] if booking_data.get('service_id') else []

    services = []
    if service_ids:
        cursor.execute(f"SELECT * FROM services WHERE id IN ({','.join('?' for _ in service_ids)})", tuple(service_ids))
        services = [dict(s) for s in cursor.fetchall()]

    booking_data['service_items'] = service_ids
    booking_data['services'] = services
    booking_data['date'] = fmtDate(booking_data['booking_date']) if booking_data.get('booking_date') else ''
    booking_data['statusIdx'] = STATUS_STEPS.index(booking_data['status']) if booking_data['status'] in STATUS_STEPS else 0
    booking_data['customer'] = {
        'name': current_user.name,
        'phone': current_user.phone,
        'email': current_user.email
    }
    booking_data['motor'] = {
        'brand': booking_data.get('motor_brand') or '',
        'model': booking_data.get('motor_model') or '',
        'plate': booking_data.get('motor_plate') or '',
        'year': booking_data.get('motor_year') or '',
        'color': booking_data.get('motor_color') or ''
    }
    db.close()
    return jsonify({'ok': True, 'booking': booking_data}), 200

# ─── ADMIN ROUTES ────────────────────────────────────
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            return jsonify({'ok': False, 'msg': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated_function

@app.route('/api/admin/bookings', methods=['GET'])
@admin_required
def admin_get_bookings():
    """Admin: Get all bookings"""
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM bookings ORDER BY created_at DESC')
    rows = cursor.fetchall()
    bookings = []
    for row in rows:
        booking = dict(row)
        if booking.get('service_items'):
            service_ids = json.loads(booking['service_items'])
        else:
            service_ids = [booking['service_id']] if booking.get('service_id') else []

        services = []
        if service_ids:
            cursor.execute(f"SELECT * FROM services WHERE id IN ({','.join('?' for _ in service_ids)})", tuple(service_ids))
            services = [dict(s) for s in cursor.fetchall()]

        booking['service_items'] = service_ids
        booking['services'] = services
        booking['user_name'] = None
        booking['user_phone'] = None
        booking['customer'] = {
            'name': None,
            'phone': None,
            'email': None
        }
        booking['motor'] = {
            'brand': booking.get('motor_brand') or '',
            'model': booking.get('motor_model') or '',
            'plate': booking.get('motor_plate') or '',
            'year': booking.get('motor_year') or '',
            'color': booking.get('motor_color') or ''
        }
        if booking.get('user_id'):
            ucur = db.cursor()
            ucur.execute('SELECT name, phone, email FROM users WHERE id = ?', (booking['user_id'],))
            user_row = ucur.fetchone()
            if user_row:
                booking['user_name'] = user_row['name']
                booking['user_phone'] = user_row['phone']
                booking['customer'] = {
                    'name': user_row['name'],
                    'phone': user_row['phone'],
                    'email': user_row['email']
                }

        booking['date'] = fmtDate(booking['booking_date']) if booking.get('booking_date') else ''
        booking['timeSlot'] = booking.get('time_slot') or ''
        booking['statusIdx'] = STATUS_STEPS.index(booking['status']) if booking['status'] in STATUS_STEPS else 0
        bookings.append(booking)
    db.close()
    
    return jsonify({'ok': True, 'bookings': bookings}), 200

@app.route('/api/admin/bookings/<booking_id>/status', methods=['PUT'])
@admin_required
def admin_update_booking_status(booking_id):
    """Admin: Update booking status"""
    data = request.get_json(silent=True)
    if not data or 'status' not in data:
        return jsonify({'ok': False, 'msg': 'Status diperlukan'}), 400
    
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            'UPDATE bookings SET status = ? WHERE id = ?',
            (data['status'], booking_id)
        )
        db.commit()
        db.close()
        
        return jsonify({
            'ok': True,
            'msg': 'Status booking berhasil diupdate'
        }), 200
    except Exception as e:
        db.close()
        return jsonify({'ok': False, 'msg': str(e)}), 500

@app.route('/api/admin/stats', methods=['GET'])
@admin_required
def admin_get_stats():
    """Admin: Get dashboard statistics"""
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute('SELECT COUNT(*) as total FROM users WHERE role = "user"')
    total_users = cursor.fetchone()['total']
    
    cursor.execute('SELECT COUNT(*) as total FROM bookings')
    total_bookings = cursor.fetchone()['total']
    
    cursor.execute('SELECT SUM(amount_due) as revenue FROM bookings WHERE status = "Selesai"')
    revenue_data = cursor.fetchone()
    revenue = revenue_data['revenue'] or 0
    
    cursor.execute('SELECT status, COUNT(*) as count FROM bookings GROUP BY status')
    status_breakdown = {row['status']: row['count'] for row in cursor.fetchall()}
    
    db.close()
    
    return jsonify({
        'ok': True,
        'stats': {
            'total_users': total_users,
            'total_bookings': total_bookings,
            'revenue': revenue,
            'status_breakdown': status_breakdown
        }
    }), 200

# ─── CHAT ROUTES ─────────────────────────────────────
@app.route('/api/chat', methods=['POST'])
@login_required
def chat():
    """Send chat message to bot"""
    data = request.get_json(silent=True)
    if not data or not data.get('message'):
        return jsonify({'ok': False, 'msg': 'Message diperlukan'}), 400
    
    user_message = data['message'].lower()
    
    # Simple bot responses
    responses = {
        'harga ganti oli': 'Layanan Ganti Oli kami seharga Rp 85.000 dengan durasi 30 menit.',
        'harga tune up': 'Layanan Tune Up Lengkap seharga Rp 250.000 dengan durasi 90 menit.',
        'jam operasional': 'Kami buka pukul 08:00 - 17:00 setiap hari kerja.',
        'mekanik terbaik': 'Kami memiliki mekanik berpengalaman dengan rating 4.6 - 4.9 ⭐',
        'berapa lama': 'Durasi layanan tergantung jenis servis. Ganti oli 30 menit, Tune Up 90 menit, dll.',
    }
    
    bot_response = 'Maaf, saya tidak mengerti pertanyaan Anda. Silakan hubungi customer service kami.'
    
    for keyword, response in responses.items():
        if keyword in user_message:
            bot_response = response
            break
    
    # Save message to database
    db = get_db()
    cursor = db.cursor()
    msg_id = str(uuid.uuid4())
    cursor.execute('''
        INSERT INTO chat_messages (id, user_id, message, response)
        VALUES (?, ?, ?, ?)
    ''', (msg_id, current_user.id, data['message'], bot_response))
    db.commit()
    db.close()
    
    return jsonify({
        'ok': True,
        'response': bot_response
    }), 200

@login_manager.unauthorized_handler
def handle_unauthorized():
    return jsonify({'ok': False, 'msg': 'Unauthorized access'}), 401

@app.route('/', defaults={'path': 'index.html'})
@app.route('/<path:path>')
def serve_static(path):
    if os.path.isfile(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')

# ─── ERROR HANDLERS ──────────────────────────────────
@app.errorhandler(404)
def not_found(error):
    return jsonify({'ok': False, 'msg': 'Endpoint tidak ditemukan'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'ok': False, 'msg': 'Internal server error'}), 500

# ─── MAIN ────────────────────────────────────────────
if __name__ == '__main__':
    if not os.path.exists(app.config['DATABASE']):
        init_db()
    else:
        # Create tables if they don't exist
        init_db()
    
    app.run(debug=True, host='0.0.0.0', port=5000)