# modules/enhancer.py
import cv2
import numpy as np
from PIL import Image, ImageEnhance
import time


def pil_to_cv2(pil_image):
    """Convert PIL Image to OpenCV format"""
    numpy_image = np.array(pil_image)
    if len(numpy_image.shape) == 3:
        return cv2.cvtColor(numpy_image, cv2.COLOR_RGB2BGR)
    return numpy_image


def cv2_to_pil(cv2_image):
    """Convert OpenCV image to PIL format"""
    if len(cv2_image.shape) == 3:
        rgb_image = cv2.cvtColor(cv2_image, cv2.COLOR_BGR2RGB)
    else:
        rgb_image = cv2_image
    return Image.fromarray(rgb_image)


def apply_brightness(image, factor):
    """
    Adjust image brightness
    factor: 0.0 (black) to 3.0 (very bright), 1.0 = no change
    """
    if abs(factor - 1.0) < 0.01:
        return image
    
    pil_img = cv2_to_pil(image)
    enhancer = ImageEnhance.Brightness(pil_img)
    enhanced = enhancer.enhance(factor)
    return pil_to_cv2(enhanced)


def apply_contrast(image, factor):
    """
    Adjust image contrast
    factor: 0.0 (grey) to 3.0 (high contrast), 1.0 = no change
    """
    if abs(factor - 1.0) < 0.01:
        return image
    
    pil_img = cv2_to_pil(image)
    enhancer = ImageEnhance.Contrast(pil_img)
    enhanced = enhancer.enhance(factor)
    return pil_to_cv2(enhanced)


def apply_sharpening(image, level):
    """
    Sharpen image
    level: 0.0 to 5.0, 1.0 = no change
    """
    if abs(level - 1.0) < 0.01:
        return image
    
    if level < 1.0:
        # Soften / blur
        sigma = (1.0 - level) * 5
        return cv2.GaussianBlur(image, (0, 0), sigma)
    else:
        # Sharpen using unsharp mask
        sigma = 1.0
        amount = level - 1.0
        
        blurred = cv2.GaussianBlur(image, (0, 0), sigma)
        sharpened = cv2.addWeighted(image, 1.0 + amount, blurred, -amount, 0)
        
        return np.clip(sharpened, 0, 255).astype(np.uint8)


def apply_noise_reduction(image, strength):
    """
    Reduce noise in image
    strength: 0 to 30
    """
    if strength <= 0:
        return image
    
    strength = int(min(strength, 30))
    
    denoised = cv2.fastNlMeansDenoisingColored(
        image,
        None,
        h=strength,
        templateWindowSize=7,
        searchWindowSize=21
    )
    
    return denoised


def apply_color_saturation(image, factor):
    """
    Adjust color saturation
    factor: 0.0 (grayscale) to 2.0 (vivid), 1.0 = no change
    """
    if abs(factor - 1.0) < 0.01:
        return image
    
    pil_img = cv2_to_pil(image)
    enhancer = ImageEnhance.Color(pil_img)
    enhanced = enhancer.enhance(factor)
    return pil_to_cv2(enhanced)


def apply_histogram_equalization(image):
    """Apply CLAHE histogram equalization"""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_eq = clahe.apply(l)
    
    lab_eq = cv2.merge([l_eq, a, b])
    return cv2.cvtColor(lab_eq, cv2.COLOR_LAB2BGR)


def apply_auto_enhancement(image):
    """Automatically enhance image based on analysis"""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    mean_brightness = np.mean(gray)
    std_dev = np.std(gray)
    
    result = image.copy()
    
    # Brightness adjustment
    if mean_brightness < 100:
        brightness_factor = 1.0 + (100 - mean_brightness) / 200
    elif mean_brightness > 180:
        brightness_factor = 1.0 - (mean_brightness - 180) / 200
    else:
        brightness_factor = 1.0
    
    brightness_factor = max(0.5, min(brightness_factor, 1.8))
    
    # Contrast adjustment
    if std_dev < 50:
        result = apply_histogram_equalization(result)
        contrast_factor = 1.15
    else:
        contrast_factor = 1.0
    
    # Apply adjustments
    result = apply_brightness(result, brightness_factor)
    result = apply_contrast(result, contrast_factor)
    result = apply_sharpening(result, 1.3)
    result = apply_noise_reduction(result, 5)
    
    return result


def apply_all_enhancements(image, params):
    """
    Apply all selected enhancements to image
    Returns: enhanced image and processing time in ms
    """
    start_time = time.time()
    
    result = image.copy()
    
    # Auto enhance overrides manual settings
    if params.get('auto_enhance', False):
        result = apply_auto_enhancement(result)
        processing_time = int((time.time() - start_time) * 1000)
        return result, processing_time
    
    # Apply in optimal order
    
    # 1. Brightness
    brightness = params.get('brightness', 1.0)
    result = apply_brightness(result, brightness)
    
    # 2. Contrast
    contrast = params.get('contrast', 1.0)
    result = apply_contrast(result, contrast)
    
    # 3. Color Saturation
    saturation = params.get('color_saturation', 1.0)
    result = apply_color_saturation(result, saturation)
    
    # 4. Noise Reduction (before sharpening)
    denoise = params.get('denoise_strength', 0)
    result = apply_noise_reduction(result, denoise)
    
    # 5. Sharpening (last)
    sharpness = params.get('sharpness', 1.0)
    result = apply_sharpening(result, sharpness)
    
    processing_time = int((time.time() - start_time) * 1000)
    
    return result, processing_time