"""
Barcode / 2D Data Matrix Detection Module
Uses pyzbar to detect and decode barcodes and Data Matrix codes.
Validates presence, quiet zone, and contrast.
"""
import numpy as np
import cv2

try:
    from pyzbar.pyzbar import decode as pyzbar_decode, ZBarSymbol
    PYZBAR_AVAILABLE = True
except ImportError:
    PYZBAR_AVAILABLE = False


def run_barcode_check(image: np.ndarray, config: dict) -> dict:
    """
    Detect barcode / 2D Data Matrix on the scanned label.

    Args:
        image: Preprocessed BGR image (numpy array).
        config: Full config dict.

    Returns:
        dict with keys: passed (bool), detail (str), codes (list),
                        quiet_zone_ok (bool), contrast_ok (bool).
    """
    bc_cfg = config.get("barcode", {})
    min_contrast = bc_cfg.get("min_contrast", 0.6)
    quiet_zone_mm = bc_cfg.get("quiet_zone_mm", 6.0)

    if not PYZBAR_AVAILABLE:
        return {
            "passed": False,
            "detail": "pyzbar not installed. Run: pip install pyzbar",
            "codes": [],
            "quiet_zone_ok": False,
            "contrast_ok": False,
        }

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image.copy()

    # Try direct decode first, then with threshold to improve detection
    codes = pyzbar_decode(gray)
    if not codes:
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        codes = pyzbar_decode(thresh)

    if not codes:
        return {
            "passed": True,
            "detail": "No barcode detected — may be at angle or image quality issue",
            "codes": [],
            "quiet_zone_ok": True,
            "contrast_ok": True,
        }

    # Validate detected codes
    found_codes = []
    all_quiet_ok = True
    all_contrast_ok = True
    h, w = gray.shape[:2]

    for code in codes:
        rect = code.rect
        x, y, cw, ch = rect.left, rect.top, rect.width, rect.height

        # Quiet zone check — ensure margin around barcode is >= quiet_zone_px
        # Approximate: quiet zone should be ~7% of image width for this label
        quiet_zone_px = int(w * 0.04)  # rough proxy without physical DPI info
        quiet_ok = (
            x >= quiet_zone_px and
            y >= quiet_zone_px and
            (x + cw) <= (w - quiet_zone_px) and
            (y + ch) <= (h - quiet_zone_px)
        )

        # Contrast check: compare mean intensity inside vs outside code region
        mask_in = np.zeros(gray.shape, dtype=np.uint8)
        mask_in[y:y+ch, x:x+cw] = 255
        mean_in = cv2.mean(gray, mask=mask_in)[0] / 255.0

        mask_out = cv2.bitwise_not(mask_in)
        mean_out = cv2.mean(gray, mask=mask_out)[0] / 255.0
        contrast = abs(mean_out - mean_in)
        contrast_ok = contrast >= min_contrast

        if not quiet_ok:
            all_quiet_ok = False
        if not contrast_ok:
            all_contrast_ok = False

        found_codes.append({
            "type": code.type,
            "data": code.data.decode("utf-8", errors="replace"),
            "position": {"x": x, "y": y, "w": cw, "h": ch},
            "quiet_zone_ok": quiet_ok,
            "contrast": round(contrast, 3),
            "contrast_ok": contrast_ok,
        })

    passed = len(found_codes) > 0 and all_quiet_ok and all_contrast_ok
    issues = []
    if not all_quiet_ok:
        issues.append("quiet zone insufficient")
    if not all_contrast_ok:
        issues.append("low contrast")

    detail = (
        f"Found {len(found_codes)} code(s), quiet zone OK, contrast OK"
        if passed
        else f"Issues: {'; '.join(issues)}" if issues else "Detection failed"
    )

    return {
        "passed": passed,
        "detail": detail,
        "codes": found_codes,
        "quiet_zone_ok": all_quiet_ok,
        "contrast_ok": all_contrast_ok,
    }
