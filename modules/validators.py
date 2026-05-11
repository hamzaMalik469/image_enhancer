# modules/validators.py
import os
from config import Config


def validate_file_extension(filename):
    """Validate file extension"""
    if '.' not in filename:
        return False, "File has no extension"
    
    extension = filename.rsplit('.', 1)[1].lower()
    
    if extension not in Config.ALLOWED_EXTENSIONS:
        allowed = ', '.join(Config.ALLOWED_EXTENSIONS).upper()
        return False, f"Invalid format. Allowed: {allowed}"
    
    return True, extension


def validate_file_size(file):
    """Validate file size"""
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)
    
    if file_size > Config.MAX_FILE_SIZE:
        max_mb = Config.MAX_FILE_SIZE / (1024 * 1024)
        return False, f"File too large. Maximum size: {max_mb}MB", 0
    
    if file_size == 0:
        return False, "File is empty", 0
    
    return True, "OK", file_size


def validate_enhancement_params(params):
    """Validate enhancement parameters"""
    validated = {}
    errors = []
    
    for param, limits in Config.PARAM_LIMITS.items():
        if param in params:
            try:
                value = float(params[param])
                if value < limits['min'] or value > limits['max']:
                    errors.append(
                        f"{param}: must be between {limits['min']} and {limits['max']}"
                    )
                else:
                    validated[param] = value
            except (ValueError, TypeError):
                errors.append(f"{param}: invalid value")
        else:
            validated[param] = Config.DEFAULT_PARAMS.get(param, 1.0)
    
    # Handle auto_enhance boolean
    if 'auto_enhance' in params:
        validated['auto_enhance'] = str(params['auto_enhance']).lower() in ('true', '1', 'yes')
    else:
        validated['auto_enhance'] = False
    
    if errors:
        return False, errors, {}
    
    return True, [], validated


def validate_uuid(uuid_str):
    """Validate UUID format"""
    if not uuid_str or len(uuid_str) != 36:
        return False
    
    parts = uuid_str.split('-')
    if len(parts) != 5:
        return False
    
    expected_lengths = [8, 4, 4, 4, 12]
    for part, expected in zip(parts, expected_lengths):
        if len(part) != expected:
            return False
        try:
            int(part, 16)
        except ValueError:
            return False
    
    return True