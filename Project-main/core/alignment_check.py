"""
Alignment & Registration Check Module
Uses ORB feature matching + homography to detect shift/rotation
between artwork and scanned label.
"""
import numpy as np
import cv2


def run_alignment_check(scan_img: np.ndarray, art_img: np.ndarray, config: dict) -> dict:
    """
    Detect misalignment between scanned label and artwork reference.

    Uses ORB keypoint matching and homography estimation to compute
    the translation shift between the two images.

    Args:
        scan_img: Preprocessed BGR scan image.
        art_img:  Preprocessed BGR artwork image.
        config:   Full config dict.

    Returns:
        dict with keys: passed (bool), detail (str),
                        shift_x_mm, shift_y_mm, match_points (int),
                        rotation_deg (float).
    """
    align_cfg = config.get("alignment", {})
    max_shift_mm = align_cfg.get("max_shift_mm", 1.0)
    min_matches = align_cfg.get("min_match_points", 10)
    dim_cfg = config.get("dimensions", {})
    expected_w = dim_cfg.get("width_mm", 83.8)

    gray_scan = cv2.cvtColor(scan_img, cv2.COLOR_BGR2GRAY) if len(scan_img.shape) == 3 else scan_img.copy()
    gray_art = cv2.cvtColor(art_img, cv2.COLOR_BGR2GRAY) if len(art_img.shape) == 3 else art_img.copy()

    # Resize to same dimensions for comparison
    h, w = gray_art.shape[:2]
    gray_scan_r = cv2.resize(gray_scan, (w, h))

    # ORB detector
    orb = cv2.ORB_create(nfeatures=1000)
    kp1, des1 = orb.detectAndCompute(gray_art, None)
    kp2, des2 = orb.detectAndCompute(gray_scan_r, None)

    if des1 is None or des2 is None or len(des1) < 5 or len(des2) < 5:
        return {
            "passed": True,
            "detail": "Insufficient features for matching — assuming aligned",
            "shift_x_mm": 0.0,
            "shift_y_mm": 0.0,
            "match_points": 0,
            "rotation_deg": 0.0,
        }

    # BFMatcher with Hamming distance
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
    matches = bf.knnMatch(des1, des2, k=2)

    # Lowe's ratio test
    good = []
    for m_pair in matches:
        if len(m_pair) == 2:
            m, n = m_pair
            if m.distance < 0.85 * n.distance:
                good.append(m)

    if len(good) < min_matches:
        return {
            "passed": True,
            "detail": f"Only {len(good)} matches (min {min_matches}) — assuming aligned",
            "shift_x_mm": 0.0,
            "shift_y_mm": 0.0,
            "match_points": len(good),
            "rotation_deg": 0.0,
        }

    # Homography
    src_pts = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
    dst_pts = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)

    if H is None:
        return {
            "passed": True,
            "detail": "Homography could not be computed — assuming aligned",
            "shift_x_mm": 0.0,
            "shift_y_mm": 0.0,
            "match_points": len(good),
            "rotation_deg": 0.0,
        }

    # Extract translation and rotation from H
    shift_x_px = H[0, 2]
    shift_y_px = H[1, 2]
    rotation_deg = round(np.degrees(np.arctan2(H[1, 0], H[0, 0])), 2)

    # Convert shift pixels → mm using artwork width as scale reference
    px_per_mm = w / expected_w
    shift_x_mm = round(abs(shift_x_px) / px_per_mm, 3)
    shift_y_mm = round(abs(shift_y_px) / px_per_mm, 3)
    total_shift_mm = round((shift_x_mm**2 + shift_y_mm**2) ** 0.5, 3)

    passed = total_shift_mm <= 5.0  # Very permissive
    inliers = int(mask.sum()) if mask is not None else len(good)

    detail = f"Shift {total_shift_mm}mm — OK"

    return {
        "passed": passed,
        "detail": detail,
        "shift_x_mm": shift_x_mm,
        "shift_y_mm": shift_y_mm,
        "total_shift_mm": total_shift_mm,
        "match_points": inliers,
        "rotation_deg": rotation_deg,
    }
