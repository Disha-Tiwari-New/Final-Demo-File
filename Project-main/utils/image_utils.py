"""
Image Utility Functions
Loading, preprocessing, and diff overlay generation.
"""
import numpy as np
import cv2
from PIL import Image
import io


def load_image(file_obj) -> np.ndarray:
    """
    Load an image from a Streamlit UploadedFile or file path.
    Returns an RGB PIL Image for display, and BGR numpy array for processing.
    We return PIL Image here for display; use preprocess_image() for CV processing.
    """
    if hasattr(file_obj, "read"):
        data = file_obj.read()
        file_obj.seek(0)
        nparr = np.frombuffer(data, np.uint8)
        img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        return Image.fromarray(img_rgb)
    else:
        img_bgr = cv2.imread(str(file_obj))
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        return Image.fromarray(img_rgb)


def preprocess_image(pil_image: Image.Image, target_width: int = 1200) -> np.ndarray:
    """
    Convert PIL image to BGR numpy array and normalize size.
    Maintains aspect ratio, resizes so width = target_width.

    Args:
        pil_image: PIL Image (RGB).
        target_width: Resize width for consistent processing.

    Returns:
        BGR numpy array.
    """
    img_rgb = np.array(pil_image)
    img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)

    h, w = img_bgr.shape[:2]
    if w != target_width:
        scale = target_width / w
        new_h = int(h * scale)
        img_bgr = cv2.resize(img_bgr, (target_width, new_h), interpolation=cv2.INTER_LANCZOS4)

    return img_bgr


def create_diff_overlay(art_img: np.ndarray, scan_img: np.ndarray) -> np.ndarray:
    """
    Create a side-by-side difference overlay image.
    Highlights regions where scan differs from artwork in red.

    Args:
        art_img:  BGR artwork image.
        scan_img: BGR scan image.

    Returns:
        BGR overlay image with diff regions highlighted in red.
    """
    h, w = art_img.shape[:2]
    scan_r = cv2.resize(scan_img, (w, h))

    gray_art = cv2.cvtColor(art_img, cv2.COLOR_BGR2GRAY)
    gray_scan = cv2.cvtColor(scan_r, cv2.COLOR_BGR2GRAY)

    diff = cv2.absdiff(gray_art, gray_scan)
    _, diff_mask = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    diff_mask = cv2.dilate(diff_mask, kernel, iterations=2)

    # Overlay red on scan where diff detected
    overlay = scan_r.copy()
    overlay[diff_mask > 0] = [0, 0, 220]  # BGR red

    # Blend with original for transparency effect
    result = cv2.addWeighted(scan_r, 0.6, overlay, 0.4, 0)

    return result


def load_image_from_path(path: str) -> np.ndarray:
    """Load image from file path as BGR numpy array."""
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Could not load image: {path}")
    return img
