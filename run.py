"""
Entry point untuk menjalankan aplikasi MotoPulse
"""
import os
from app import app, init_db

if __name__ == '__main__':
    # Initialize database and migrate existing tables
    print("Initializing database...")
    init_db()

    # Run development server
    print("Starting MotoPulse Backend API...")
    print("Visit http://localhost:5000 to see API endpoints")
    app.run(debug=True, host='0.0.0.0', port=5000)
