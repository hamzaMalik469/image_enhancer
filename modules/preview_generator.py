# modules/preview_generator.py
import cv2
import base64
import numpy as np
from config import Config
from modules.enhancer import apply_all_enhancements


def create_thumbnail(image, max_size=None):
    """Create a thumbnail of the image"""
    if max_size is None:
        max_size = Config.MAX_PREVIEW_SIZE
    
    height, width = image.shape[:2]
    
    if width <= max_size and height <= max_size:
        return image.copy()
    
    scale = max_size / max(width, height)
    new_width = int(width * scale)
    new_height = int(height * scale)
    
    return cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)


def image_to_base64(image, quality=None):
    """Convert OpenCV image to base64 string"""
    if quality is None:
        quality = Config.PREVIEW_QUALITY
    
    encode_params = [cv2.IMWRITE_JPEG_QUALITY, quality]
    _, buffer = cv2.imencode('.jpg', image, encode_params)
    base64_str = base64.b64encode(buffer).decode('utf-8')
    
    return f"data:image/jpeg;base64,{base64_str}"


def generate_preview(image_path, params=None):
    """
    Generate preview of enhanced image
    Returns: (original_base64, enhanced_base64) or (None, None)
    """
    # Load image
    image = cv2.imread(image_path)
    if image is None:
        return None, None
    
    # Create thumbnail of original
    thumbnail = create_thumbnail(image)
    original_b64 = image_to_base64(thumbnail)
    
    # Apply enhancements if params provided
    if params:
        enhanced_thumb, _ = apply_all_enhancements(thumbnail, params)
        enhanced_b64 = image_to_base64(enhanced_thumb)
    else:
        enhanced_b64 = original_b64
    
    return original_b64, enhanced_b64


def generate_comparison(image_path, params):
    """
    Generate side-by-side comparison
    Returns: base64 encoded comparison image
    """
    image = cv2.imread(image_path)
    if image is None:
        return None
    
    # Create thumbnails
    max_half = Config.MAX_PREVIEW_SIZE // 2
    original_thumb = create_thumbnail(image, max_half)
    enhanced_thumb, _ = apply_all_enhancements(original_thumb.copy(), params)
    
    # Make same height
    h1, w1 = original_thumb.shape[:2]
    h2, w2 = enhanced_thumb.shape[:2]
    
    max_h = max(h1, h2)
    
    if h1 < max_h:
        original_thumb = cv2.copyMakeBorder(
            original_thumb, 0, max_h - h1, 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0)
        )
    if h2 < max_h:
        enhanced_thumb = cv2.copyMakeBorder(
            enhanced_thumb, 0, max_h - h2, 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0)
        )
    
    # Add separator line
    separator = np.full((max_h, 3, 3), 200, dtype=np.uint8)
    
    # Combine
    comparison = np.hstack([original_thumb, separator, enhanced_thumb])
    
    return image_to_base64(comparison)