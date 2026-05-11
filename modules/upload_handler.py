# modules/upload_handler.py
import os
import uuid
from datetime import datetime
from modules.validators import validate_file_extension, validate_file_size
from modules.db_handler import insert_record, log_system_event
from config import Config


def handle_upload(file, user_id=None):
    """
    Handle image file upload
    Returns: (success, message, data)
    """
    # Validate file presence
    if not file or not file.filename:
        return False, "No file provided", None
    
    # Validate extension
    valid_ext, ext_result = validate_file_extension(file.filename)
    if not valid_ext:
        return False, ext_result, None
    
    extension = ext_result
    
    # Validate size
    valid_size, size_msg, file_size = validate_file_size(file)
    if not valid_size:
        return False, size_msg, None
    
    # Generate unique ID
    file_uuid = str(uuid.uuid4())
    
    # Determine storage path
    if user_id:
        date_str = datetime.now().strftime('%Y-%m-%d')
        upload_dir = os.path.join(Config.PERMANENT_FOLDER, str(user_id), date_str, file_uuid)
    else:
        upload_dir = os.path.join(Config.TEMP_FOLDER, file_uuid)
    
    os.makedirs(upload_dir, exist_ok=True)
    
    # Save file
    original_filename = f"original.{extension}"
    file_path = os.path.join(upload_dir, original_filename)
    file.save(file_path)
    
    # Determine MIME type
    mime_types = {
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'bmp': 'image/bmp'
    }
    mime_type = mime_types.get(extension, 'image/jpeg')
    
    # Save to database
    image_data = {
        'uuid': file_uuid,
        'user_id': user_id,
        'original_filename': file.filename,
        'original_path': file_path,
        'file_size': file_size,
        'mime_type': mime_type,
        'status': 'uploaded'
    }
    
    image_id = insert_record('images', image_data)
    
    log_system_event('INFO', 'upload', f'File uploaded: {file.filename}', {
        'uuid': file_uuid,
        'size': file_size,
        'user_id': user_id
    })
    
    return True, "Upload successful", {
        'file_id': file_uuid,
        'image_id': image_id,
        'filename': file.filename,
        'file_size': file_size,
        'mime_type': mime_type
    }