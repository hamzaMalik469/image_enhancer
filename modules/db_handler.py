# modules/db_handler.py
import sqlite3
import json
from config import Config


def get_db():
    """Get database connection"""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def close_db(conn):
    """Close database connection"""
    if conn:
        conn.close()


def execute_query(query, params=None, fetch_one=False, fetch_all=False):
    """Execute a database query"""
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        if fetch_one:
            result = cursor.fetchone()
        elif fetch_all:
            result = cursor.fetchall()
        else:
            conn.commit()
            result = cursor.lastrowid
        
        return result
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        close_db(conn)


def insert_record(table, data):
    """Insert a record into a table"""
    columns = ', '.join(data.keys())
    placeholders = ', '.join(['?' for _ in data])
    query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
    return execute_query(query, list(data.values()))


def update_record(table, data, condition, condition_params):
    """Update a record in a table"""
    set_clause = ', '.join([f"{k} = ?" for k in data.keys()])
    query = f"UPDATE {table} SET {set_clause} WHERE {condition}"
    params = list(data.values()) + list(condition_params)
    return execute_query(query, params)


def delete_record(table, condition, params):
    """Delete a record from a table"""
    query = f"DELETE FROM {table} WHERE {condition}"
    return execute_query(query, params)


def get_record(table, condition, params, fetch_all=False):
    """Get record(s) from a table"""
    query = f"SELECT * FROM {table} WHERE {condition}"
    if fetch_all:
        return execute_query(query, params, fetch_all=True)
    return execute_query(query, params, fetch_one=True)


def get_all_records(table, order_by=None, limit=None, offset=None):
    """Get all records from a table"""
    query = f"SELECT * FROM {table}"
    if order_by:
        query += f" ORDER BY {order_by}"
    if limit:
        query += f" LIMIT {limit}"
    if offset:
        query += f" OFFSET {offset}"
    return execute_query(query, fetch_all=True)


def log_system_event(level, module, message, extra_data=None):
    """Log a system event"""
    data = {
        'log_level': level,
        'module': module,
        'message': message,
        'extra_data': json.dumps(extra_data) if extra_data else None
    }
    insert_record('system_logs', data)