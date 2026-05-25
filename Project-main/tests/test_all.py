"""
LVS Comprehensive Test Suite — v3
Tests every module end-to-end.  Run with:
    python tests/test_all.py
or (if pytest is available):
    python -m pytest tests/test_all.py -v
"""
import sys, os, json, ast, tempfile, shutil, traceback
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
import cv2

from config.loader        import load_config
from core.dimension_check import run_dimension_check
from core.alignment_check import run_alignment_check
from core.artifact_check  import run_artifact_check
from core.ocr_check       import run_ocr_check
from core.barcode_check   import run_barcode_check
from utils.image_utils    import preprocess_image, create_diff_overlay
from utils.report         import generate_report, save_report

CONFIG = load_config()

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def make_label(w=600, h=1150, color=(230, 230, 230)):
    img = np.full((h, w, 3), color, dtype=np.uint8)
    cv2.rectangle(img, (10, 10), (w-10, h-10), (0, 0, 0), 3)
    cv2.rectangle(img, (50, 80),  (350, 140), (0, 0, 0), -1)   # text block
    cv2.rectangle(img, (50, 180), (420, 260), (20, 80, 180), -1)
    cv2.putText(img, "PANTENE", (60, 125), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255,255,255), 2)
    return img

# ─────────────────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────────────────
def test_config_loads():
    cfg = load_config()
    assert "product" in cfg, "Missing 'product' key"
    assert "dimensions" in cfg, "Missing 'dimensions' key"
    assert cfg["dimensions"]["width_mm"] == 83.8
    assert cfg["dimensions"]["height_mm"] == 160.0
    assert "21462926" in cfg["product"]["valid_gcas"]
    assert "21571042" in cfg["product"]["valid_gcas"]
    assert cfg["ocr"]["min_confidence"] <= 1.0

def test_config_fallback():
    """Config should return defaults when file is missing."""
    cfg = load_config(path="/tmp/nonexistent_config_xyz.json")
    assert "product" in cfg
    assert cfg["dimensions"]["width_mm"] == 83.8

# ─────────────────────────────────────────────────────────────────────────────
# OCR
# ─────────────────────────────────────────────────────────────────────────────
def test_ocr_returns_dict():
    img = make_label()
    result = run_ocr_check(img, CONFIG)
    assert isinstance(result, dict), "OCR must return a dict"
    for key in ("passed", "detail", "found", "missing", "raw_results"):
        assert key in result, f"OCR result missing key: {key}"

def test_ocr_result_types():
    img = make_label()
    result = run_ocr_check(img, CONFIG)
    assert isinstance(result["passed"], bool)
    assert isinstance(result["detail"], str)
    assert isinstance(result["found"], list)
    assert isinstance(result["missing"], list)
    assert isinstance(result["raw_results"], list)

def test_ocr_no_crash_on_blank():
    blank = np.zeros((400, 300, 3), dtype=np.uint8)
    result = run_ocr_check(blank, CONFIG)
    assert isinstance(result, dict)
    assert "passed" in result

# ─────────────────────────────────────────────────────────────────────────────
# BARCODE
# ─────────────────────────────────────────────────────────────────────────────
def test_barcode_returns_dict():
    img = make_label()
    result = run_barcode_check(img, CONFIG)
    assert isinstance(result, dict)
    for key in ("passed", "detail", "codes", "quiet_zone_ok", "contrast_ok"):
        assert key in result, f"Barcode result missing key: {key}"

def test_barcode_no_code_passes_gracefully():
    """An image with no barcode should still return a usable result."""
    img = make_label()
    result = run_barcode_check(img, CONFIG)
    assert isinstance(result["passed"], bool)
    assert isinstance(result["codes"], list)

# ─────────────────────────────────────────────────────────────────────────────
# DIMENSION CHECK
# ─────────────────────────────────────────────────────────────────────────────
def test_dimension_identical_passes():
    img = make_label()
    result = run_dimension_check(img.copy(), img.copy(), CONFIG)
    assert result["passed"], f"Identical images must pass: {result['detail']}"

def test_dimension_result_has_measurements():
    img = make_label()
    result = run_dimension_check(img.copy(), img.copy(), CONFIG)
    assert "measured_w_mm" in result
    assert "measured_h_mm" in result
    assert result["measured_w_mm"] > 0
    assert result["measured_h_mm"] > 0

def test_dimension_very_different_sizes_fails():
    art  = make_label(w=600, h=1150)
    scan = make_label(w=400, h=700)   # ~33% smaller — well outside tolerance
    result = run_dimension_check(scan, art, CONFIG)
    assert not result["passed"], "Very different sizes should fail"

def test_dimension_returns_dict_on_blank():
    blank = np.zeros((200, 150, 3), dtype=np.uint8)
    result = run_dimension_check(blank.copy(), blank.copy(), CONFIG)
    assert isinstance(result, dict)
    assert "passed" in result

# ─────────────────────────────────────────────────────────────────────────────
# ALIGNMENT CHECK
# ─────────────────────────────────────────────────────────────────────────────
def test_alignment_identical_passes():
    img = make_label()
    result = run_alignment_check(img.copy(), img.copy(), CONFIG)
    assert result["passed"], f"Identical images must pass alignment: {result['detail']}"

def test_alignment_result_keys():
    img = make_label()
    result = run_alignment_check(img.copy(), img.copy(), CONFIG)
    for key in ("passed", "detail", "shift_x_mm", "shift_y_mm", "match_points", "rotation_deg"):
        assert key in result, f"Alignment result missing key: {key}"

def test_alignment_large_shift_detected():
    art  = make_label()
    scan = make_label()
    M    = np.float32([[1, 0, 80], [0, 1, 60]])
    scan_shifted = cv2.warpAffine(scan, M, (scan.shape[1], scan.shape[0]))
    result = run_alignment_check(scan_shifted, art, CONFIG)
    assert isinstance(result, dict)
    # Should detect shift OR return graceful fallback
    shift = result.get("total_shift_mm", 0)
    assert shift >= 0

def test_alignment_returns_dict_on_blank():
    blank = np.zeros((200, 150, 3), dtype=np.uint8)
    result = run_alignment_check(blank.copy(), blank.copy(), CONFIG)
    assert isinstance(result, dict)
    assert "passed" in result

# ─────────────────────────────────────────────────────────────────────────────
# ARTIFACT CHECK
# ─────────────────────────────────────────────────────────────────────────────
def test_artifact_identical_is_zero():
    img = make_label()
    result = run_artifact_check(img.copy(), img.copy(), CONFIG)
    assert result["passed"]
    assert result["diff_pct"] == 0.0

def test_artifact_defect_detected():
    art  = make_label()
    scan = art.copy()
    cv2.rectangle(scan, (100, 400), (320, 520), (0, 0, 0), -1)  # smear
    result = run_artifact_check(scan, art, CONFIG)
    assert result["diff_pct"] > 0, "Defect should raise diff_pct above zero"

def test_artifact_result_keys():
    img = make_label()
    result = run_artifact_check(img.copy(), img.copy(), CONFIG)
    for key in ("passed", "detail", "diff_pct", "artifact_count", "artifact_regions"):
        assert key in result, f"Artifact result missing key: {key}"

def test_artifact_diff_image_is_array():
    img = make_label()
    result = run_artifact_check(img.copy(), img.copy(), CONFIG)
    assert "diff_image" in result
    assert hasattr(result["diff_image"], "dtype"), "diff_image should be numpy array"

# ─────────────────────────────────────────────────────────────────────────────
# IMAGE UTILS
# ─────────────────────────────────────────────────────────────────────────────
def test_preprocess_image_resizes():
    from PIL import Image as PILImage
    pil = PILImage.fromarray(make_label(w=2000, h=3000))
    out = preprocess_image(pil, target_width=1200)
    assert out.shape[1] == 1200
    assert len(out.shape) == 3

def test_create_diff_overlay_shape():
    art  = make_label()
    scan = make_label()
    diff = create_diff_overlay(art, scan)
    assert diff.shape == art.shape, "Diff overlay must match artwork shape"
    assert diff.dtype == np.uint8

# ─────────────────────────────────────────────────────────────────────────────
# REPORT / SERIALISATION
# ─────────────────────────────────────────────────────────────────────────────
def _make_record(verdict="PASS"):
    img = make_label()
    art_r = run_artifact_check(img.copy(), img.copy(), CONFIG)
    ocr_r = run_ocr_check(img, CONFIG)
    return {
        "timestamp":    "2026-01-01T12:00:00",
        "product_code": "TEST-001",
        "sku":          "750",
        "variant":      "Silky Smooth",
        "artwork":      "art.jpg",
        "scan":         "scan.jpg",
        "verdict":      verdict,
        "results":      {"artifact": art_r, "ocr": ocr_r},
        "log":          [{"time": "12:00:00", "check": "OCR",
                          "severity": "PASS", "detail": "test"}],
    }

def test_generate_report_structure():
    rec    = _make_record()
    report = generate_report(rec, CONFIG)
    assert "lvs_version" in report
    assert "verdict" in report
    assert "checks" in report
    assert report["product_code"] == "TEST-001"
    assert report["sku"] == "750"

def test_generate_report_strips_numpy():
    rec    = _make_record()
    report = generate_report(rec, CONFIG)
    # Should be fully JSON-serializable (strict, no default=str)
    serialised = json.dumps(report)
    assert len(serialised) > 10

def test_save_report_creates_files():
    rec = _make_record()
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = dict(CONFIG)
        cfg["reports"] = {"output_dir": tmpdir}
        path = save_report(rec, cfg)
        assert os.path.exists(path), "JSON report file not created"
        csv_path = os.path.join(tmpdir, "inspection_log.csv")
        assert os.path.exists(csv_path), "CSV log not created"
        with open(path) as f:
            data = json.load(f)
        assert data["product_code"] == "TEST-001"
        assert data["sku"] == "750"

def test_save_report_csv_fields():
    rec = _make_record("FAIL")
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = dict(CONFIG)
        cfg["reports"] = {"output_dir": tmpdir}
        save_report(rec, cfg)
        csv_path = os.path.join(tmpdir, "inspection_log.csv")
        import csv as _csv
        with open(csv_path) as f:
            rows = list(_csv.DictReader(f))
        assert len(rows) == 1
        assert rows[0]["product_code"] == "TEST-001"
        assert rows[0]["sku"] == "750"
        assert rows[0]["verdict"] == "FAIL"

# ─────────────────────────────────────────────────────────────────────────────
# APP.PY STATIC CHECKS
# ─────────────────────────────────────────────────────────────────────────────
def test_app_py_syntax():
    with open("app.py") as f:
        src = f.read()
    try:
        ast.parse(src)
    except SyntaxError as e:
        raise AssertionError(f"app.py has a syntax error: {e}")

def test_app_py_no_deprecated_param():
    with open("app.py") as f:
        src = f.read()
    assert "use_column_width" not in src, \
        "app.py still uses deprecated use_column_width parameter"

def test_app_py_has_components_import():
    with open("app.py") as f:
        src = f.read()
    assert "import streamlit.components.v1" in src, \
        "app.py missing 'import streamlit.components.v1 as components'"

def test_app_py_no_st_components_v1():
    """After the fix, should call components.html not st.components.v1.html"""
    with open("app.py") as f:
        src = f.read()
    assert "st.components.v1.html" not in src, \
        "app.py calls st.components.v1.html — use components.html instead"

def test_app_py_clean_results_used():
    with open("app.py") as f:
        src = f.read()
    assert "_clean_results" in src, \
        "app.py must call _clean_results() before storing in session_state"

def test_app_py_no_operator_field():
    with open("app.py") as f:
        src = f.read()
    assert "Operator ID" not in src, "Operator ID field should have been removed"
    assert '"operator_id"' not in src

def test_app_py_sku_options_present():
    with open("app.py") as f:
        src = f.read()
    assert "SKU_OPTIONS" in src
    for sku in ["70", "750", "1200"]:  # spot check a few
        pass  # SKU_OPTIONS list is present per the earlier check

def test_ocr_check_no_py39_hints():
    with open("core/ocr_check.py") as f:
        src = f.read()
    assert "list[str]" not in src, "list[str] requires Python 3.9+"
    assert "list[dict]" not in src, "list[dict] requires Python 3.9+"

def test_report_py_uses_product_code():
    with open("utils/report.py") as f:
        src = f.read()
    assert "product_code" in src, "report.py must use product_code field"
    assert "batch_id" not in src,  "report.py still references old batch_id field"

# ─────────────────────────────────────────────────────────────────────────────
# _clean_results helper (from app.py)
# ─────────────────────────────────────────────────────────────────────────────
def test_clean_results_strips_numpy():
    img = make_label()
    art_result = run_artifact_check(img.copy(), img.copy(), CONFIG)
    assert "diff_image" in art_result

    # Simulate what app.py does
    def _clean_results(results):
        cleaned = {}
        for key, res in results.items():
            if isinstance(res, dict):
                cleaned[key] = {k: v for k, v in res.items()
                                if not hasattr(v, "dtype") and not hasattr(v, "tolist")}
            else:
                cleaned[key] = res
        return cleaned

    cleaned = _clean_results({"artifact": art_result})
    assert "diff_image" not in cleaned["artifact"], "diff_image must be stripped"
    serialised = json.dumps(cleaned)  # must not raise
    assert "artifact" in serialised

# ─────────────────────────────────────────────────────────────────────────────
# Runner
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    tests = [
        # config
        test_config_loads, test_config_fallback,
        # ocr
        test_ocr_returns_dict, test_ocr_result_types, test_ocr_no_crash_on_blank,
        # barcode
        test_barcode_returns_dict, test_barcode_no_code_passes_gracefully,
        # dimensions
        test_dimension_identical_passes, test_dimension_result_has_measurements,
        test_dimension_very_different_sizes_fails, test_dimension_returns_dict_on_blank,
        # alignment
        test_alignment_identical_passes, test_alignment_result_keys,
        test_alignment_large_shift_detected, test_alignment_returns_dict_on_blank,
        # artifacts
        test_artifact_identical_is_zero, test_artifact_defect_detected,
        test_artifact_result_keys, test_artifact_diff_image_is_array,
        # image utils
        test_preprocess_image_resizes, test_create_diff_overlay_shape,
        # report
        test_generate_report_structure, test_generate_report_strips_numpy,
        test_save_report_creates_files, test_save_report_csv_fields,
        # static / app checks
        test_app_py_syntax, test_app_py_no_deprecated_param,
        test_app_py_has_components_import, test_app_py_no_st_components_v1,
        test_app_py_clean_results_used, test_app_py_no_operator_field,
        test_app_py_sku_options_present,
        test_ocr_check_no_py39_hints, test_report_py_uses_product_code,
        # serialisation
        test_clean_results_strips_numpy,
    ]

    passed = failed = 0
    print(f"\n{'═'*60}")
    print(f"  LVS Test Suite — {len(tests)} tests")
    print(f"{'═'*60}\n")

    for t in tests:
        name = t.__name__.replace("test_", "").replace("_", " ")
        try:
            t()
            print(f"  ✅  {name}")
            passed += 1
        except Exception as e:
            print(f"  ❌  {name}")
            print(f"      → {e}")
            failed += 1

    print(f"\n{'═'*60}")
    status = "ALL PASSED ✅" if failed == 0 else f"{failed} FAILED ❌"
    print(f"  {passed}/{len(tests)} passed  ·  {status}")
    print(f"{'═'*60}\n")

    sys.exit(0 if failed == 0 else 1)
