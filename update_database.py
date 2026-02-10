"""
Script to update database schema to add subject column
"""
import sqlite3
import os

def update_database():
    """Add subject column to attendance table"""
    db_name = "attendance_system.db"
    
    if not os.path.exists(db_name):
        print(f"Database {db_name} not found!")
        return
    
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    
    try:
        # Check if subject column already exists
        cursor.execute("PRAGMA table_info(attendance)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'subject' not in columns:
            print("Adding subject column to attendance table...")
            cursor.execute("ALTER TABLE attendance ADD COLUMN subject TEXT")
            conn.commit()
            print("Subject column added successfully!")
        else:
            print("Subject column already exists!")
            
    except Exception as e:
        print(f"Error updating database: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    update_database()
