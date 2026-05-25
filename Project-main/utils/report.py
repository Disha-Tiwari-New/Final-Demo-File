"""
Report Generation Utilities — v3
Saves inspection results as timestamped JSON and CSV reports.
Aligned with v3 record schema: product_code / sku / variant.
"""
import json, csv, os, datetime
from pathlib import Path


def generate_report(record: dict, config: dict) -> dict:
    """
    Build a clean, serializable report dict from the inspection record.
    Strips non-serializable objects (numpy arrays) from check results.
    """
    report = {
        "lvs_version":    "3.0.0",
        "plant":          "P&G Baddi",
        "product":        config.get("product", {}).get("name", "Unknown"),
        "sku_config":     config.get("product", {}).get("sku", ""),
        "illustration_ref": config.get("product", {}).get("illustration_ref", ""),
        "timestamp":      record.get("timestamp", datetime.datetime.now().isoformat()),
        "product_code":   record.get("product_code", "—"),
        "sku":            record.get("sku", "—"),
        "variant":        record.get("variant", "—"),
        "artwork_file":   record.get("artwork", ""),
        "scan_file":      record.get("scan", ""),
        "verdict":        record.get("verdict", "UNKNOWN"),
        "checks":         {},
        "log":            record.get("log", []),
    }

    for check_name, res in record.get("results", {}).items():
        if isinstance(res, dict):
            # Strip any numpy arrays or non-serializable values
            clean = {}
            for k, v in res.items():
                if hasattr(v, "dtype") or hasattr(v, "tolist"):
                    continue  # skip numpy arrays (e.g. diff_image)
                clean[k] = v
            report["checks"][check_name] = clean

    return report


def save_report(record: dict, config: dict) -> str:
    """
    Save the inspection report (JSON + append to CSV log).
    Returns path to the saved JSON file.
    """
    report     = generate_report(record, config)
    output_dir = config.get("reports", {}).get("output_dir", "reports/output")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    ts         = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_code  = record.get("product_code", "unknown").replace("/", "-").replace(" ", "_")
    base_name  = f"LVS_{ts}_{safe_code}"

    # ── JSON ──────────────────────────────────────────────────────────────────
    json_path = os.path.join(output_dir, f"{base_name}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)

    # ── CSV (append) ──────────────────────────────────────────────────────────
    csv_path   = os.path.join(output_dir, "inspection_log.csv")
    csv_exists = os.path.exists(csv_path)
    fieldnames = [
        "timestamp", "product_code", "sku", "variant", "verdict",
        "artwork_file", "scan_file",
        "ocr_passed", "barcode_passed", "dimension_passed",
        "alignment_passed", "artifact_passed",
        "diff_pct", "shift_mm", "missing_texts",
    ]
    checks = report.get("checks", {})
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not csv_exists:
            writer.writeheader()
        writer.writerow({
            "timestamp":        report["timestamp"],
            "product_code":     report["product_code"],
            "sku":              report["sku"],
            "variant":          report["variant"],
            "verdict":          report["verdict"],
            "artwork_file":     report["artwork_file"],
            "scan_file":        report["scan_file"],
            "ocr_passed":       checks.get("ocr", {}).get("passed", ""),
            "barcode_passed":   checks.get("barcode", {}).get("passed", ""),
            "dimension_passed": checks.get("dimension", {}).get("passed", ""),
            "alignment_passed": checks.get("alignment", {}).get("passed", ""),
            "artifact_passed":  checks.get("artifact", {}).get("passed", ""),
            "diff_pct":         checks.get("artifact", {}).get("diff_pct", ""),
            "shift_mm":         checks.get("alignment", {}).get("total_shift_mm", ""),
            "missing_texts":    "; ".join(checks.get("ocr", {}).get("missing", [])),
        })

    return json_path
