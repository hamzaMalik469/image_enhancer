# config.py
import os

class Config:
    """Application configuration"""
    
    # Base directory
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    
    # Secret key for sessions
    SECRET_KEY = 'image-enhancer-secret-key-change-in-production'
    
    # Database
    DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'image_enhancer.db')
    
    # Upload settings
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    TEMP_FOLDER = os.path.join(UPLOAD_FOLDER, 'temp')
    PERMANENT_FOLDER = os.path.join(UPLOAD_FOLDER, 'permanent')
    PREVIEW_FOLDER = os.path.join(UPLOAD_FOLDER, 'previews')
    EXPORT_FOLDER = os.path.join(UPLOAD_FOLDER, 'exports')
    
    # File constraints
    MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'bmp'}
    
    # Preview settings
    MAX_PREVIEW_SIZE = 800  # pixels
    PREVIEW_QUALITY = 85
    
    # Enhancement defaults
    DEFAULT_PARAMS = {
        'brightness': 1.0,
        'contrast': 1.0,
        'sharpness': 1.0,
        'denoise_strength': 0,
        'color_saturation': 1.0,
        'auto_enhance': False
    }
    
    # Enhancement limits
    PARAM_LIMITS = {
        'brightness': {'min': 0.0, 'max': 3.0},
        'contrast': {'min': 0.0, 'max': 3.0},
        'sharpness': {'min': 0.0, 'max': 5.0},
        'denoise_strength': {'min': 0, 'max': 30},
        'color_saturation': {'min': 0.0, 'max': 2.0},
    }
    
    # History settings
    HISTORY_RETENTION_DAYS = 30
    
    # Admin credentials (default)
    DEFAULT_ADMIN_USERNAME = 'admin'
    DEFAULT_ADMIN_PASSWORD = 'admin123'
    DEFAULT_ADMIN_EMAIL = 'admin@imageenhancer.com'

    @staticmethod
    def init_directories():
        """Create necessary directories"""
        dirs = [
            Config.UPLOAD_FOLDER,
            Config.TEMP_FOLDER,
            Config.PERMANENT_FOLDER,
            Config.PREVIEW_FOLDER,
            Config.EXPORT_FOLDER,
            os.path.dirname(Config.DATABASE_PATH)
        ]
        for d in dirs:
            os.makedirs(d, exist_ok=True)