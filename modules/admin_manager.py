# modules/admin_manager.py
import json
from modules.db_handler import (
    execute_query, get_all_records, update_record,
    delete_record, log_system_event
)
from modules.auth import hash_password


def get_dashboard_stats():
    """Get dashboard statistics"""
    stats = {}
    
    # Total users
    result = execute_query(
        "SELECT COUNT(*) as count FROM users WHERE role = 'user'",
        fetch_one=True
    )
    stats['total_users'] = result['count'] if result else 0
    
    # Total images processed
    result = execute_query(
        "SELECT COUNT(*) as count FROM images",
        fetch_one=True
    )
    stats['total_images'] = result['count'] if result else 0
    
    # Today's processing
    result = execute_query(
        "SELECT COUNT(*) as count FROM images WHERE DATE(uploaded_at) = DATE('now')",
        fetch_one=True
    )
    stats['today_images'] = result['count'] if result else 0
    
    # Errors today
    result = execute_query(
        "SELECT COUNT(*) as count FROM system_logs WHERE log_level = 'ERROR' AND DATE(timestamp) = DATE('now')",
        fetch_one=True
    )
    stats['today_errors'] = result['count'] if result else 0
    
    return stats


def get_recent_activity(limit=10):
    """Get recent system activity"""
    logs = execute_query(
        "SELECT * FROM system_logs ORDER BY timestamp DESC LIMIT ?",
        (limit,),
        fetch_all=True
    )
    
    activity = []
    for log in logs:
        activity.append({
            'log_id': log['log_id'],
            'level': log['log_level'],
            'module': log['module'],
            'message': log['message'],
            'timestamp': log['timestamp'],
            'extra': json.loads(log['extra_data']) if log['extra_data'] else None
        })
    
    return activity


def get_system_logs(page=1, per_page=20, level=None, module=None):
    """Get system logs with filtering"""
    offset = (page - 1) * per_page
    
    conditions = []
    params = []
    
    if level:
        conditions.append("log_level = ?")
        params.append(level)
    
    if module:
        conditions.append("module = ?")
        params.append(module)
    
    where_clause = " AND ".join(conditions) if conditions else "1=1"
    
    # Count
    count_result = execute_query(
        f"SELECT COUNT(*) as total FROM system_logs WHERE {where_clause}",
        params if params else None,
        fetch_one=True
    )
    total = count_result['total'] if count_result else 0
    
    # Fetch
    all_params = params + [per_page, offset]
    logs = execute_query(
        f"SELECT * FROM system_logs WHERE {where_clause} ORDER BY timestamp DESC LIMIT ? OFFSET ?",
        all_params,
        fetch_all=True
    )
    
    total_pages = (total + per_page - 1) // per_page
    
    return [dict(l) for l in logs], total, total_pages


def get_all_users(page=1, per_page=20):
    """Get all users"""
    offset = (page - 1) * per_page
    
    count_result = execute_query(
        "SELECT COUNT(*) as total FROM users",
        fetch_one=True
    )
    total = count_result['total'] if count_result else 0
    
    users = execute_query(
        "SELECT user_id, username, email, role, created_at, last_login, is_active FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (per_page, offset),
        fetch_all=True
    )
    
    total_pages = (total + per_page - 1) // per_page
    
    return [dict(u) for u in users], total, total_pages


def toggle_user_status(user_id):
    """Toggle user active status"""
    user = execute_query(
        "SELECT is_active, username FROM users WHERE user_id = ?",
        (user_id,),
        fetch_one=True
    )
    
    if user:
        new_status = 0 if user['is_active'] else 1
        update_record('users', {'is_active': new_status}, 'user_id = ?', (user_id,))
        action = "activated" if new_status else "deactivated"
        log_system_event('INFO', 'admin', f'User {user["username"]} {action}')
        return True
    
    return False


def reset_user_password(user_id, new_password):
    """Reset user password"""
    password_hash = hash_password(new_password)
    update_record('users', {'password_hash': password_hash}, 'user_id = ?', (user_id,))
    
    user = execute_query(
        "SELECT username FROM users WHERE user_id = ?",
        (user_id,),
        fetch_one=True
    )
    
    if user:
        log_system_event('INFO', 'admin', f'Password reset: {user["username"]}')


def delete_user(user_id):
    """Delete user account"""
    user = execute_query(
        "SELECT username, role FROM users WHERE user_id = ?",
        (user_id,),
        fetch_one=True
    )
    
    if user and user['role'] == 'admin':
        return False, "Cannot delete admin account"
    
    delete_record('processing_history', 'user_id = ?', (user_id,))
    delete_record('enhancement_presets', 'user_id = ?', (user_id,))
    delete_record('images', 'user_id = ?', (user_id,))
    delete_record('users', 'user_id = ?', (user_id,))
    
    log_system_event('INFO', 'admin', f'User deleted: {user["username"]}')
    return True, "User deleted"


def clear_old_logs(days=90):
    """Clear logs older than specified days"""
    execute_query(
        "DELETE FROM system_logs WHERE timestamp < datetime('now', ?)",
        (f'-{days} days',)
    )
    log_system_event('INFO', 'admin', f'Cleared logs older than {days} days')