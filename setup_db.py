# setup_db.py
import sqlite3
import hashlib
import os
from config import Config


def hash_password(password):
    """Hash password using SHA-256 with salt"""
    salt = "image_enhancer_salt"
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def create_database():
    """Create database tables"""
    
    Config.init_directories()
    
    conn = sqlite3.connect(Config.DATABASE_PATH)
    cursor = conn.cursor()
    
    # Create USERS table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) UNIQUE NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(256) NOT NULL,
            role VARCHAR(20) DEFAULT 'user',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_login DATETIME,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    # Create IMAGES table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS images (
            image_id INTEGER PRIMARY KEY AUTOINCREMENT,
            uuid VARCHAR(36) UNIQUE NOT NULL,
            user_id INTEGER,
            original_filename VARCHAR(255) NOT NULL,
            original_path VARCHAR(500) NOT NULL,
            enhanced_path VARCHAR(500),
            file_size INTEGER NOT NULL,
            mime_type VARCHAR(50) NOT NULL,
            uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            processed_at DATETIME,
            status VARCHAR(20) DEFAULT 'uploaded',
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Create PROCESSING_HISTORY table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS processing_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            image_id INTEGER NOT NULL,
            user_id INTEGER,
            enhancement_params TEXT NOT NULL,
            processed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            processing_time_ms INTEGER NOT NULL,
            is_downloaded BOOLEAN DEFAULT 0,
            FOREIGN KEY (image_id) REFERENCES images(image_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Create ENHANCEMENT_PRESETS table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS enhancement_presets (
            preset_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            preset_name VARCHAR(100) NOT NULL,
            parameters TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Create SYSTEM_LOGS table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_level VARCHAR(10) NOT NULL,
            module VARCHAR(50) NOT NULL,
            message TEXT NOT NULL,
            extra_data TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create SYSTEM_CONFIG table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_config (
            config_id INTEGER PRIMARY KEY AUTOINCREMENT,
            config_key VARCHAR(100) UNIQUE NOT NULL,
            config_value TEXT NOT NULL,
            data_type VARCHAR(20) NOT NULL,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert default admin user
    admin_hash = hash_password(Config.DEFAULT_ADMIN_PASSWORD)
    cursor.execute('''
        INSERT OR IGNORE INTO users (username, email, password_hash, role)
        VALUES (?, ?, ?, 'admin')
    ''', (Config.DEFAULT_ADMIN_USERNAME, Config.DEFAULT_ADMIN_EMAIL, admin_hash))
    
    # Insert default config values
    default_configs = [
        ('max_file_size', str(Config.MAX_FILE_SIZE), 'int'),
        ('max_preview_size', str(Config.MAX_PREVIEW_SIZE), 'int'),
        ('history_retention_days', str(Config.HISTORY_RETENTION_DAYS), 'int'),
        ('allowed_extensions', 'jpg,jpeg,png,bmp', 'str'),
    ]
    
    for key, value, dtype in default_configs:
        cursor.execute('''
            INSERT OR IGNORE INTO system_config (config_key, config_value, data_type)
            VALUES (?, ?, ?)
        ''', (key, value, dtype))
    
    conn.commit()
    conn.close()
    
    print("Database created successfully!")
    print(f"Database location: {Config.DATABASE_PATH}")
    print(f"Default admin: {Config.DEFAULT_ADMIN_USERNAME} / {Config.DEFAULT_ADMIN_PASSWORD}")


if __name__ == '__main__':
    create_database()