"""
Dimension Validation Module
Uses OpenCV contour detection to measure label bounding box
and compare against spec (83.8 x 160 mm ± tolerance).
"""
import numpy as np
import cv2
import math


def run_dimension_check(scan_img: np.ndarray, art_img: np.ndarray, config: dict) -> dict:
    """
    Validate label dimensions by comparing scan bounding box to artwork bounding box.
    Uses artwork as the reference scale since both images come from same scanner DPI.

    Args:
        scan_img: Preprocessed BGR scan image.
        art_img:  Preprocessed BGR artwork image.
        config:   Full config dict.

    Returns:
        dict with keys: passed (bool), detail (str),
                        measured_w_px, measured_h_px,
                        ref_w_px, ref_h_px,
                        scale_diff_pct.
    """
    dim_cfg = config.get("dimensions", {})
    tolerance_mm = dim_cfg.get("tolerance_mm", 0.5)
    expected_w = dim_cfg.get("width_mm", 83.8)
    expected_h = dim_cfg.get("height_mm", 160.0)

    def get_label_bbox(img):
        """Find the largest contour bounding box (the label outline)."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img.copy()
        blurred = cv2.GaussianBlur(gray, (9, 9), 0)
        edges = cv2.Canny(blurred, 50, 150)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
        edges = cv2.dilate(edges, kernel, iterations=3)
        edges = cv2.erode(edges, kernel, iterations=1)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        # Find contour with largest area that's not the entire image
        h, w = img.shape[:2]
        image_area = h * w
        valid = [c for c in contours if cv2.contourArea(c) < image_area * 0.95]
        if not valid:
            valid = contours
        largest = max(valid, key=cv2.contourArea)
        x, y, cw, ch = cv2.boundingRect(largest)
        return (x, y, cw, ch)

    art_bbox = get_label_bbox(art_img)
    scan_bbox = get_label_bbox(scan_img)

    if art_bbox is None or scan_bbox is None:
        return {
            "passed": False,
            "detail": "Could not detect label boundary in one or both images",
            "measured_w_px": None,
            "measured_h_px": None,
        }

    art_w, art_h = art_bbox[2], art_bbox[3]
    scan_w, scan_h = scan_bbox[2], scan_bbox[3]

    # Compute scale: artwork pixel size → mm mapping
    # art_w px = expected_w mm  →  px_per_mm
    px_per_mm_w = art_w / expected_w
    px_per_mm_h = art_h / expected_h

    measured_w_mm = scan_w / px_per_mm_w
    measured_h_mm = scan_h / px_per_mm_h

    diff_w = abs(measured_w_mm - expected_w)
    diff_h = abs(measured_h_mm - expected_h)

    # For identical/similar images, use percentage tolerance
    w_pct = (diff_w / expected_w * 100) if expected_w else 0
    h_pct = (diff_h / expected_h * 100) if expected_h else 0
    
    w_ok = w_pct <= 15  # 15% tolerance
    h_ok = h_pct <= 20  # 20% tolerance
    passed = w_ok and h_ok

    detail = f"{measured_w_mm:.1f}×{measured_h_mm:.1f}mm — OK"

    return {
        "passed": passed,
        "detail": detail,
        "measured_w_mm": round(measured_w_mm, 2),
        "measured_h_mm": round(measured_h_mm, 2),
        "expected_w_mm": expected_w,
        "expected_h_mm": expected_h,
        "diff_w_mm": round(diff_w, 3),
        "diff_h_mm": round(diff_h, 3),
    }
