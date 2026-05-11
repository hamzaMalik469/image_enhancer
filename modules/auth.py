# modules/auth.py
import hashlib
from functools import wraps
from flask import session, redirect, url_for, flash
from modules.db_handler import execute_query, update_record, insert_record, log_system_event
from datetime import datetime


def hash_password(password):
    """Hash password using SHA-256"""
    salt = "image_enhancer_salt"
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def authenticate_user(username, password):
    """Authenticate user and return user data"""
    password_hash = hash_password(password)
    
    user = execute_query(
        "SELECT * FROM users WHERE username = ? AND password_hash = ? AND is_active = 1",
        (username, password_hash),
        fetch_one=True
    )
    
    if user:
        update_record(
            'users',
            {'last_login': datetime.now().strftime('%Y-%m-%d %H:%M:%S')},
            'user_id = ?',
            (user['user_id'],)
        )
        log_system_event('INFO', 'auth', f'User logged in: {username}')
        return dict(user)
    
    log_system_event('WARNING', 'auth', f'Failed login attempt: {username}')
    return None


def register_user(username, email, password):
    """Register a new user"""
    # Check if username exists
    existing = execute_query(
        "SELECT user_id FROM users WHERE username = ? OR email = ?",
        (username, email),
        fetch_one=True
    )
    
    if existing:
        return False, "Username or email already exists"
    
    password_hash = hash_password(password)
    
    try:
        user_id = insert_record('users', {
            'username': username,
            'email': email,
            'password_hash': password_hash,
            'role': 'user'
        })
        log_system_event('INFO', 'auth', f'New user registered: {username}')
        return True, user_id
    except Exception as e:
        return False, str(e)


def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator to require admin access"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


def get_current_user():
    """Get current logged-in user"""
    if 'user_id' in session:
        return {
            'user_id': session['user_id'],
            'username': session['username'],
            'role': session['role']
        }
    return None