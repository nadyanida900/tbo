"""
Database utilities dan helper functions
"""
import sqlite3
from app import app

def init_database():
    """Initialize database from app"""
    from app import init_db
    init_db()
    print("✅ Database initialized successfully")

def reset_database():
    """Reset database - hapus semua data"""
    import os
    db_path = app.config['DATABASE']
    
    if os.path.exists(db_path):
        os.remove(db_path)
        print("✅ Database reset")
        init_database()
    else:
        print("Database tidak ditemukan")

def get_db_stats():
    """Tampilkan statistik database"""
    db = sqlite3.connect(app.config['DATABASE'])
    cursor = db.cursor()
    
    tables = ['users', 'services', 'bookings', 'chat_messages']
    
    print("\n═══════════════════════════════════════")
    print("DATABASE STATISTICS")
    print("═══════════════════════════════════════")
    
    for table in tables:
        cursor.execute(f'SELECT COUNT(*) as count FROM {table}')
        count = cursor.fetchone()[0]
        print(f"{table.upper()}: {count} records")
    
    print("═══════════════════════════════════════\n")
    db.close()

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == 'init':
            init_database()
        elif command == 'reset':
            confirm = input("⚠️  Ini akan menghapus semua data. Lanjutkan? (y/n): ")
            if confirm.lower() == 'y':
                reset_database()
            else:
                print("Dibatalkan")
        elif command == 'stats':
            get_db_stats()
        else:
            print("Unknown command. Use: init, reset, or stats")
    else:
        print("Database utilities for MotoPulse")
        print("\nUsage:")
        print("  python db_utils.py init    - Initialize database")
        print("  python db_utils.py reset   - Reset database (hapus semua data)")
        print("  python db_utils.py stats   - Show database statistics")
