# modules/history_manager.py
import json
from modules.db_handler import (
    insert_record, execute_query, get_record,
    delete_record, log_system_event
)


def save_processing_history(image_id, user_id, params, processing_time_ms):
    """Save processing history record"""
    data = {
        'image_id': image_id,
        'user_id': user_id,
        'enhancement_params': json.dumps(params),
        'processing_time_ms': processing_time_ms,
        'is_downloaded': 0
    }
    
    history_id = insert_record('processing_history', data)
    log_system_event('INFO', 'history', f'Processing saved: image {image_id}')
    
    return history_id


def get_user_history(user_id, page=1, per_page=10):
    """Get processing history for a user"""
    offset = (page - 1) * per_page
    
    # Get total count
    count_result = execute_query(
        "SELECT COUNT(*) as total FROM processing_history WHERE user_id = ?",
        (user_id,),
        fetch_one=True
    )
    total = count_result['total'] if count_result else 0
    
    # Get records
    records = execute_query(
        """SELECT ph.*, i.original_filename, i.uuid, i.status
           FROM processing_history ph
           JOIN images i ON ph.image_id = i.image_id
           WHERE ph.user_id = ?
           ORDER BY ph.processed_at DESC
           LIMIT ? OFFSET ?""",
        (user_id, per_page, offset),
        fetch_all=True
    )
    
    history = []
    for record in records:
        history.append({
            'history_id': record['history_id'],
            'image_id': record['image_id'],
            'filename': record['original_filename'],
            'uuid': record['uuid'],
            'params': json.loads(record['enhancement_params']),
            'processed_at': record['processed_at'],
            'processing_time_ms': record['processing_time_ms'],
            'is_downloaded': record['is_downloaded'],
            'status': record['status']
        })
    
    total_pages = (total + per_page - 1) // per_page
    
    return history, total, total_pages


def delete_history_entry(history_id, user_id):
    """Delete a history entry"""
    result = delete_record(
        'processing_history',
        'history_id = ? AND user_id = ?',
        (history_id, user_id)
    )
    log_system_event('INFO', 'history', f'History deleted: {history_id}')
    return result


def mark_as_downloaded(history_id):
    """Mark history entry as downloaded"""
    execute_query(
        "UPDATE processing_history SET is_downloaded = 1 WHERE history_id = ?",
        (history_id,)
    )


def save_preset(user_id, preset_name, params):
    """Save enhancement preset"""
    data = {
        'user_id': user_id,
        'preset_name': preset_name,
        'parameters': json.dumps(params)
    }
    return insert_record('enhancement_presets', data)


def get_user_presets(user_id):
    """Get user's saved presets"""
    presets = execute_query(
        "SELECT * FROM enhancement_presets WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
        fetch_all=True
    )
    
    result = []
    for preset in presets:
        result.append({
            'preset_id': preset['preset_id'],
            'name': preset['preset_name'],
            'params': json.loads(preset['parameters']),
            'created_at': preset['created_at']
        })
    
    return result


def delete_preset(preset_id, user_id):
    """Delete a preset"""
    delete_record(
        'enhancement_presets',
        'preset_id = ? AND user_id = ?',
        (preset_id, user_id)
    )