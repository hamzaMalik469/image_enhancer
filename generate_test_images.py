# generate_test_images.py
"""
Generate test images with various quality issues
to test the Image Enhancer application
"""

import numpy as np
import cv2
import os


def create_test_directory():
    """Create directory for test images"""
    os.makedirs('test_images', exist_ok=True)
    print("Created 'test_images' directory")


def generate_gradient_image(width=800, height=600):
    """Generate a colorful gradient image"""
    image = np.zeros((height, width, 3), dtype=np.uint8)
    
    for y in range(height):
        for x in range(width):
            image[y, x] = [
                int(255 * x / width),          # Blue gradient
                int(255 * y / height),          # Green gradient
                int(255 * (1 - x / width))      # Red gradient
            ]
    
    return image


def generate_shapes_image(width=800, height=600):
    """Generate image with colorful shapes"""
    image = np.ones((height, width, 3), dtype=np.uint8) * 240
    
    # Draw circles
    cv2.circle(image, (200, 200), 100, (255, 0, 0), -1)      # Blue circle
    cv2.circle(image, (400, 300), 120, (0, 255, 0), -1)      # Green circle
    cv2.circle(image, (600, 200), 90, (0, 0, 255), -1)       # Red circle
    
    # Draw rectangles
    cv2.rectangle(image, (50, 400), (250, 550), (255, 165, 0), -1)   # Orange
    cv2.rectangle(image, (300, 400), (500, 550), (128, 0, 128), -1)  # Purple
    cv2.rectangle(image, (550, 400), (750, 550), (0, 128, 128), -1)  # Teal
    
    # Draw lines
    cv2.line(image, (0, 0), (800, 600), (0, 0, 0), 3)
    cv2.line(image, (800, 0), (0, 600), (0, 0, 0), 3)
    
    # Add text
    cv2.putText(image, "Test Image", (250, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 3)
    
    return image


def create_dark_image(base_image):
    """Create a very dark version of the image"""
    dark = (base_image * 0.2).astype(np.uint8)
    return dark


def create_bright_image(base_image):
    """Create an overexposed/bright version"""
    bright = np.clip(base_image.astype(np.float32) * 2.5, 0, 255).astype(np.uint8)
    return bright


def create_low_contrast_image(base_image):
    """Create a low contrast (washed out) image"""
    gray_value = 128
    low_contrast = np.clip(
        gray_value + (base_image.astype(np.float32) - gray_value) * 0.3, 
        0, 255
    ).astype(np.uint8)
    return low_contrast


def create_noisy_image(base_image):
    """Add heavy noise to image"""
    noise = np.random.normal(0, 40, base_image.shape).astype(np.float32)
    noisy = np.clip(base_image.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    return noisy


def create_blurry_image(base_image):
    """Create a blurry version"""
    blurry = cv2.GaussianBlur(base_image, (21, 21), 10)
    return blurry


def create_desaturated_image(base_image):
    """Create a nearly grayscale image"""
    hsv = cv2.cvtColor(base_image, cv2.COLOR_BGR2HSV)
    hsv[:, :, 1] = (hsv[:, :, 1] * 0.15).astype(np.uint8)
    desaturated = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return desaturated


def create_oversaturated_image(base_image):
    """Create an over-saturated image"""
    hsv = cv2.cvtColor(base_image, cv2.COLOR_BGR2HSV)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1].astype(np.float32) * 2.5, 0, 255).astype(np.uint8)
    oversaturated = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return oversaturated


def create_combined_issues_image(base_image):
    """Create image with multiple problems: dark + noisy + blurry"""
    result = (base_image * 0.3).astype(np.uint8)                              # Dark
    noise = np.random.normal(0, 30, result.shape).astype(np.float32)
    result = np.clip(result.astype(np.float32) + noise, 0, 255).astype(np.uint8)  # Noisy
    result = cv2.GaussianBlur(result, (11, 11), 5)                              # Blurry
    return result


def create_high_quality_image(width=800, height=600):
    """Create a detailed high-quality test image"""
    image = np.ones((height, width, 3), dtype=np.uint8) * 255
    
    # Sky gradient (top)
    for y in range(height // 2):
        ratio = y / (height // 2)
        blue = int(255 * (1 - ratio * 0.3))
        green = int(200 * (1 - ratio * 0.2))
        red = int(135 * (1 - ratio * 0.1))
        image[y, :] = [blue, green, red]
    
    # Ground gradient (bottom)
    for y in range(height // 2, height):
        ratio = (y - height // 2) / (height // 2)
        image[y, :] = [
            int(50 + 30 * ratio),
            int(120 + 50 * ratio),
            int(50 + 30 * ratio)
        ]
    
    # Sun
    cv2.circle(image, (600, 100), 50, (0, 200, 255), -1)
    cv2.circle(image, (600, 100), 60, (0, 180, 255), 3)
    
    # Mountains
    pts1 = np.array([[0, 300], [200, 150], [400, 300]], np.int32)
    pts2 = np.array([[200, 300], [450, 100], [700, 300]], np.int32)
    pts3 = np.array([[500, 300], [700, 170], [800, 300]], np.int32)
    
    cv2.fillPoly(image, [pts1], (100, 100, 80))
    cv2.fillPoly(image, [pts2], (80, 80, 60))
    cv2.fillPoly(image, [pts3], (90, 90, 70))
    
    # Trees
    for tx in [100, 250, 450, 650]:
        # Trunk
        cv2.rectangle(image, (tx - 5, 350), (tx + 5, 420), (30, 50, 80), -1)
        # Leaves
        pts = np.array([
            [tx, 280], [tx - 40, 360], [tx + 40, 360]
        ], np.int32)
        cv2.fillPoly(image, [pts], (20, 100, 30))
    
    # Text label
    cv2.putText(image, "Landscape Test", (20, 580),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    return image


def create_portrait_test(width=600, height=800):
    """Create a simple portrait-style test image"""
    image = np.ones((height, width, 3), dtype=np.uint8) * 200
    
    # Background gradient
    for y in range(height):
        ratio = y / height
        image[y, :] = [
            int(180 + 40 * ratio),
            int(160 + 50 * ratio),
            int(140 + 60 * ratio)
        ]
    
    # Head (circle)
    center_x, center_y = width // 2, height // 3
    cv2.circle(image, (center_x, center_y), 100, (180, 200, 220), -1)
    
    # Eyes
    cv2.circle(image, (center_x - 35, center_y - 15), 15, (100, 60, 40), -1)
    cv2.circle(image, (center_x + 35, center_y - 15), 15, (100, 60, 40), -1)
    cv2.circle(image, (center_x - 35, center_y - 15), 5, (0, 0, 0), -1)
    cv2.circle(image, (center_x + 35, center_y - 15), 5, (0, 0, 0), -1)
    
    # Nose
    pts = np.array([
        [center_x, center_y], 
        [center_x - 10, center_y + 25], 
        [center_x + 10, center_y + 25]
    ], np.int32)
    cv2.polylines(image, [pts], True, (150, 100, 80), 2)
    
    # Mouth
    cv2.ellipse(image, (center_x, center_y + 45), (25, 12), 0, 0, 180, (150, 80, 80), 2)
    
    # Body (shoulders)
    pts = np.array([
        [center_x - 150, height],
        [center_x - 80, center_y + 140],
        [center_x + 80, center_y + 140],
        [center_x + 150, height]
    ], np.int32)
    cv2.fillPoly(image, [pts], (50, 50, 150))
    
    # Hair
    cv2.ellipse(image, (center_x, center_y - 50), (105, 70), 0, 180, 360, (40, 30, 20), -1)
    
    cv2.putText(image, "Portrait Test", (20, height - 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    return image


def create_document_test(width=800, height=1000):
    """Create a document-style test image with text"""
    image = np.ones((height, width, 3), dtype=np.uint8) * 245
    
    # Title
    cv2.putText(image, "TEST DOCUMENT", (200, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 3)
    
    # Horizontal line
    cv2.line(image, (50, 80), (750, 80), (0, 0, 0), 2)
    
    # Simulated text lines
    y_pos = 120
    for i in range(25):
        # Random length lines to simulate text
        line_width = np.random.randint(400, 720)
        cv2.line(image, (50, y_pos), (50 + line_width, y_pos), (60, 60, 60), 1)
        y_pos += 30
        
        # Paragraph break
        if i % 5 == 4:
            y_pos += 20
    
    # Add a "table"
    cv2.rectangle(image, (50, y_pos), (750, y_pos + 150), (0, 0, 0), 2)
    for col in range(1, 4):
        x = 50 + col * 175
        cv2.line(image, (x, y_pos), (x, y_pos + 150), (0, 0, 0), 1)
    for row in range(1, 4):
        y = y_pos + row * 37
        cv2.line(image, (50, y), (750, y), (0, 0, 0), 1)
    
    cv2.putText(image, "Document Test Image", (250, height - 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (128, 128, 128), 1)
    
    return image


def create_small_image():
    """Create a small resolution image for upscaling test"""
    image = np.zeros((100, 150, 3), dtype=np.uint8)
    
    cv2.circle(image, (75, 50), 30, (0, 0, 255), -1)
    cv2.rectangle(image, (10, 10), (50, 90), (255, 0, 0), -1)
    cv2.putText(image, "SMALL", (30, 55),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    return image


def save_image(image, filename, folder='test_images'):
    """Save image to test_images folder"""
    filepath = os.path.join(folder, filename)
    cv2.imwrite(filepath, image)
    
    # Get file size
    size = os.path.getsize(filepath)
    h, w = image.shape[:2]
    
    print(f"  ✅ {filename:40s} | {w}x{h} | {size/1024:.1f} KB")


def main():
    """Generate all test images"""
    
    print("=" * 65)
    print("  IMAGE ENHANCER - Test Image Generator")
    print("=" * 65)
    print()
    
    create_test_directory()
    print()
    
    # ============================================
    # Generate base images
    # ============================================
    print("📸 Generating base images...")
    
    gradient = generate_gradient_image()
    shapes = generate_shapes_image()
    landscape = create_high_quality_image()
    portrait = create_portrait_test()
    document = create_document_test()
    small = create_small_image()
    
    save_image(gradient, '01_normal_gradient.jpg')
    save_image(shapes, '02_normal_shapes.jpg')
    save_image(landscape, '03_normal_landscape.jpg')
    save_image(portrait, '04_normal_portrait.jpg')
    save_image(document, '05_normal_document.jpg')
    save_image(small, '06_small_resolution.jpg')
    
    print()
    
    # ============================================
    # Generate problematic images
    # ============================================
    print("🔧 Generating images with quality issues...")
    
    # Dark images
    save_image(create_dark_image(landscape), '07_dark_landscape.jpg')
    save_image(create_dark_image(portrait), '08_dark_portrait.jpg')
    save_image(create_dark_image(shapes), '09_dark_shapes.jpg')
    
    # Bright / overexposed images
    save_image(create_bright_image(landscape), '10_bright_landscape.jpg')
    save_image(create_bright_image(portrait), '11_bright_portrait.jpg')
    
    # Low contrast images
    save_image(create_low_contrast_image(landscape), '12_low_contrast_landscape.jpg')
    save_image(create_low_contrast_image(document), '13_low_contrast_document.jpg')
    
    # Noisy images
    save_image(create_noisy_image(landscape), '14_noisy_landscape.jpg')
    save_image(create_noisy_image(portrait), '15_noisy_portrait.jpg')
    save_image(create_noisy_image(document), '16_noisy_document.jpg')
    
    # Blurry images
    save_image(create_blurry_image(landscape), '17_blurry_landscape.jpg')
    save_image(create_blurry_image(shapes), '18_blurry_shapes.jpg')
    
    # Desaturated images
    save_image(create_desaturated_image(landscape), '19_desaturated_landscape.jpg')
    save_image(create_desaturated_image(shapes), '20_desaturated_shapes.jpg')
    
    # Over-saturated images
    save_image(create_oversaturated_image(landscape), '21_oversaturated_landscape.jpg')
    
    # Combined issues
    save_image(create_combined_issues_image(landscape), '22_multi_issue_landscape.jpg')
    save_image(create_combined_issues_image(portrait), '23_multi_issue_portrait.jpg')
    
    print()
    
    # ============================================
    # Generate different format images
    # ============================================
    print("📁 Generating different formats...")
    
    save_image(landscape, '24_format_test.png')
    save_image(landscape, '25_format_test.bmp')
    
    # Save with different JPEG quality
    cv2.imwrite('test_images/26_low_quality.jpg', landscape, 
                [cv2.IMWRITE_JPEG_QUALITY, 10])
    size = os.path.getsize('test_images/26_low_quality.jpg')
    print(f"  ✅ {'26_low_quality.jpg':40s} | 800x600 | {size/1024:.1f} KB (JPEG Q=10)")
    
    cv2.imwrite('test_images/27_high_quality.jpg', landscape, 
                [cv2.IMWRITE_JPEG_QUALITY, 100])
    size = os.path.getsize('test_images/27_high_quality.jpg')
    print(f"  ✅ {'27_high_quality.jpg':40s} | 800x600 | {size/1024:.1f} KB (JPEG Q=100)")
    
    print()
    
    # ============================================
    # Summary
    # ============================================
    total_files = len(os.listdir('test_images'))
    total_size = sum(
        os.path.getsize(os.path.join('test_images', f)) 
        for f in os.listdir('test_images')
    )
    
    print("=" * 65)
    print(f"  ✅ Generated {total_files} test images")
    print(f"  📁 Total size: {total_size / (1024*1024):.2f} MB")
    print(f"  📂 Location: ./test_images/")
    print("=" * 65)
    print()
    print("  TEST PLAN:")
    print("  " + "-" * 60)
    print("  1. Normal images (01-05)  → Should show minimal changes")
    print("  2. Dark images (07-09)    → Test BRIGHTNESS increase")
    print("  3. Bright images (10-11)  → Test BRIGHTNESS decrease")
    print("  4. Low contrast (12-13)   → Test CONTRAST enhancement")
    print("  5. Noisy images (14-16)   → Test NOISE REDUCTION")
    print("  6. Blurry images (17-18)  → Test SHARPENING")
    print("  7. Desaturated (19-20)    → Test COLOR SATURATION up")
    print("  8. Oversaturated (21)     → Test COLOR SATURATION down")
    print("  9. Multi-issue (22-23)    → Test AUTO ENHANCE")
    print("  10. Formats (24-27)       → Test PNG, BMP, JPEG quality")
    print("  11. Small image (06)      → Test with low resolution")
    print("  " + "-" * 60)


if __name__ == '__main__':
    main()