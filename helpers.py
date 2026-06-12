"""
Helper utilities untuk MotoPulse API
"""
from functools import wraps
from flask import jsonify, request
from datetime import datetime
import re

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_phone(phone):
    """Validate Indonesian phone number"""
    # Format: 08xx, +628xx, 628xx
    pattern = r'^(\+62|62|0)8[0-9]{8,11}$'
    return re.match(pattern, phone) is not None

def format_price(price):
    """Format price to Indonesian Rupiah"""
    return f"Rp {int(price):,}".replace(',', '.')

def format_datetime(dt_string):
    """Format datetime string"""
    if isinstance(dt_string, str):
        dt = datetime.fromisoformat(dt_string)
    else:
        dt = dt_string
    return dt.strftime('%d %B %Y %H:%M')

def get_time_slots():
    """Get available time slots"""
    return ['08:00', '09:00', '10:00', '11:00', '13:00', '14:00', '15:00', '16:00']

def get_booking_status_steps():
    """Get booking status steps"""
    return ['Pending', 'Dikonfirmasi', 'Dalam Antrian', 'Proses Servis', 'Selesai']

def get_mechanics():
    """Get list of mechanics"""
    return [
        {'name': 'Budi Santoso', 'spec': 'Engine Specialist', 'rating': 4.9},
        {'name': 'Ahmad Rizky', 'spec': 'Electrical Specialist', 'rating': 4.8},
        {'name': 'Sari Dewi', 'spec': 'General Mechanic', 'rating': 4.7},
        {'name': 'Dedi Cahyono', 'spec': 'Brake & Suspension', 'rating': 4.6},
    ]

def error_response(msg, status_code=400):
    """Return error response"""
    return jsonify({'ok': False, 'msg': msg}), status_code

def success_response(data=None, msg='Success', status_code=200):
    """Return success response"""
    response = {'ok': True, 'msg': msg}
    if data:
        response.update(data)
    return jsonify(response), status_code

# Example usage in API:
# return error_response('Email sudah digunakan', 400)
# return success_response({'user': user_data}, 'Login berhasil')
