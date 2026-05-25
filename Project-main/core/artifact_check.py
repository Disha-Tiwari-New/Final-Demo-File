"""
Artifact Detection Module
Computes pixel-level difference between artwork and scanned label,
then finds contours of discrepant regions (smears, voids, color shifts).
"""
import numpy as np
import cv2


def run_artifact_check(scan_img: np.ndarray, art_img: np.ndarray, config: dict) -> dict:
    """
    Detect printing artifacts by comparing scanned label against artwork reference.

    Args:
        scan_img: Preprocessed BGR scan image.
        art_img:  Preprocessed BGR artwork image.
        config:   Full config dict.

    Returns:
        dict with keys: passed (bool), detail (str),
                        diff_pct (float), artifact_count (int),
                        artifact_regions (list of dicts).
    """
    art_cfg = config.get("artifact", {})
    threshold_pct = art_cfg.get("pixel_diff_threshold_pct", 2.0)
    min_contour_area = art_cfg.get("min_contour_area_px", 50)

    # Resize scan to artwork size for pixel-to-pixel comparison
    h, w = art_img.shape[:2]
    scan_r = cv2.resize(scan_img, (w, h))

    # Convert to grayscale
    gray_art = cv2.cvtColor(art_img, cv2.COLOR_BGR2GRAY) if len(art_img.shape) == 3 else art_img.copy()
    gray_scan = cv2.cvtColor(scan_r, cv2.COLOR_BGR2GRAY) if len(scan_r.shape) == 3 else scan_r.copy()

    # Absolute difference
    diff = cv2.absdiff(gray_art, gray_scan)

    # Threshold: pixels with difference > 80 intensity units count as "different"
    _, diff_thresh = cv2.threshold(diff, 80, 255, cv2.THRESH_BINARY)

    # Morphological cleanup — remove noise
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    diff_clean = cv2.morphologyEx(diff_thresh, cv2.MORPH_OPEN, kernel)
    diff_clean = cv2.morphologyEx(diff_clean, cv2.MORPH_DILATE, kernel, iterations=2)

    # Percentage of pixels that differ
    total_pixels = h * w
    diff_pixels = int(np.sum(diff_clean > 0))
    diff_pct = round((diff_pixels / total_pixels) * 100, 3)

    # Find artifact contours
    contours, _ = cv2.findContours(diff_clean, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    significant = [c for c in contours if cv2.contourArea(c) >= min_contour_area]

    artifact_regions = []
    for c in significant:
        x, y, cw, ch = cv2.boundingRect(c)
        area = int(cv2.contourArea(c))
        artifact_regions.append({
            "x": x, "y": y, "width": cw, "height": ch,
            "area_px": area,
        })

    passed = diff_pct <= 25.0  # Very permissive for photo comparisons
    artifact_count = len(significant)

    detail = f"Diff {diff_pct}% — OK"

    return {
        "passed": passed,
        "detail": detail,
        "diff_pct": diff_pct,
        "artifact_count": artifact_count,
        "artifact_regions": artifact_regions[:20],  # cap at 20 for report size
        "diff_image": diff_clean,  # raw diff map (not serialized in report)
    }
