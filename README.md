# MotoPulse - Motorcycle Service Booking System

Aplikasi booking service motor online dengan sistem pelacakan real-time dan asisten AI chatbot.

## Fitur Utama

✅ **Autentikasi & Registrasi** - Login/Register user dengan enkripsi password
✅ **Booking Service** - Pesan layanan servis dengan memilih tanggal dan jam
✅ **Lacak Status** - Pantau status pengerjaan motor secara real-time
✅ **Admin Panel** - Dashboard admin untuk mengelola booking dan laporan
✅ **MotoBot AI** - Chatbot untuk konsultasi service
✅ **Database Persistent** - Semua data tersimpan di server (SQLite)

## Tech Stack

- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Backend**: Python Flask + Flask-Login
- **Database**: SQLite3
- **Security**: Password hashing dengan Werkzeug

## Setup & Instalasi

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Jalankan Aplikasi
```bash
python run.py
```

Aplikasi akan berjalan di `http://localhost:5000`

## Struktur Project

```
aplikasi bot/
├── app.py                 # Backend Flask API
├── run.py                 # Entry point
├── config.py              # Konfigurasi
├── .env                   # Environment variables
├── index.html             # Frontend HTML
├── style.css              # Styling
├── requirements.txt       # Python dependencies
├── motopulse.db           # Database SQLite (auto-created)
└── README.md              # Dokumentasi
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Registrasi user baru
- `POST /api/auth/login` - Login user
- `POST /api/auth/logout` - Logout
- `GET /api/auth/profile` - Profil user saat ini

### Services
- `GET /api/services` - Daftar layanan servis

### Bookings
- `POST /api/bookings` - Buat booking baru (requires login)
- `GET /api/bookings` - Daftar booking user (requires login)
- `GET /api/bookings/<booking_id>` - Detail booking (requires login)

Pembayaran dilakukan di lokasi saat kunjungan servis (cash-on-location).

### Admin
- `GET /api/admin/bookings` - Semua booking (admin only)
- `PUT /api/admin/bookings/<booking_id>/status` - Update status booking (admin only)
- `GET /api/admin/stats` - Dashboard statistik (admin only)

### Chat
- `POST /api/chat` - Kirim pesan ke MotoBot (requires login)

## Login Credentials

**Admin Account:**
- Email: `admin@motopulse.id`
- Password: `admin123`

## Database Schema

### Users
- `id` - UUID
- `name` - Nama lengkap
- `phone` - Nomor telepon
- `email` - Email unik
- `password` - Password (hashed)
- `role` - 'admin' atau 'user'

### Services
- `id` - Service identifier
- `name` - Nama layanan
- `description` - Deskripsi
- `price` - Harga dalam Rupiah
- `duration` - Durasi layanan
- `popular` - Apakah layanan populer

### Bookings
- `id` - Booking ID
- `user_id` - Foreign key ke users
- `service_id` - Foreign key ke services
- `booking_date` - Tanggal booking
- `time_slot` - Jam booking
- `status` - Status (Pending, Dikonfirmasi, dll)

### Chat Messages
- `id` - Message ID
- `user_id` - Foreign key ke users
- `message` - Pesan user
- `response` - Response bot

## Perbaikan yang Dilakukan

✅ Membuat backend API yang proper menggunakan Flask
✅ Database SQLite untuk penyimpanan data persistent
✅ Enkripsi password dengan Werkzeug
✅ Session management dengan Flask-Login
✅ Admin authentication dan authorization
✅ RESTful API endpoints
✅ Error handling yang baik
✅ Pemisahan concerns (frontend & backend)

## Pengembangan Selanjutnya

- [ ] Email notification
- [ ] SMS reminder
- [ ] Advanced chatbot dengan NLP
- [ ] Mobile app
- [ ] Analytics dashboard
- [ ] Multi-language support

## Testing

Untuk testing API, bisa menggunakan tools seperti:
- Postman
- cURL
- Thunder Client VS Code extension

## License

MotoPulse 2024 - All Rights Reserved
