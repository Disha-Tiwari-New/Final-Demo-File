"""
Folder Watcher
Monitors the input directory for new scanned label images
and automatically runs verification against the reference artwork.

Usage:
    python watcher.py --artwork sample_data/artwork/reference.jpg
    python watcher.py --artwork sample_data/artwork/reference.jpg --watch_dir C:\\LVS\\input
"""
import time
import argparse
import shutil
import datetime
import json
import os
import sys
from pathlib import Path

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False

import cv2
from config.loader import load_config
from core.ocr_check import run_ocr_check
from core.barcode_check import run_barcode_check
from core.dimension_check import run_dimension_check
from core.alignment_check import run_alignment_check
from core.artifact_check import run_artifact_check
from utils.image_utils import load_image_from_path, preprocess_image
from utils.report import save_report
from PIL import Image

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tiff", ".tif", ".bmp"}
CONFIG = load_config()


def verify_label(scan_path: str, artwork_path: str) -> dict:
    """Run full verification pipeline on a scan vs artwork pair."""
    print(f"\n[{datetime.datetime.now().strftime('%H:%M:%S')}] Processing: {Path(scan_path).name}")

    art_pil = Image.fromarray(cv2.cvtColor(load_image_from_path(artwork_path), cv2.COLOR_BGR2RGB))
    scan_pil = Image.fromarray(cv2.cvtColor(load_image_from_path(scan_path), cv2.COLOR_BGR2RGB))

    from utils.image_utils import preprocess_image as pi
    art_cv = pi(art_pil)
    scan_cv = pi(scan_pil)

    results = {}
    log = []
    ts = datetime.datetime.now().strftime("%H:%M:%S")

    checks = [
        ("ocr",       lambda: run_ocr_check(scan_cv, CONFIG)),
        ("barcode",   lambda: run_barcode_check(scan_cv, CONFIG)),
        ("dimension", lambda: run_dimension_check(scan_cv, art_cv, CONFIG)),
        ("alignment", lambda: run_alignment_check(scan_cv, art_cv, CONFIG)),
        ("artifact",  lambda: run_artifact_check(scan_cv, art_cv, CONFIG)),
    ]

    for name, fn in checks:
        res = fn()
        results[name] = res
        sev = "PASS" if res["passed"] else ("WARN" if name == "alignment" else "FAIL")
        log.append({"time": ts, "check": name.upper(), "severity": sev, "detail": res["detail"]})
        icon = "✅" if res["passed"] else "❌"
        print(f"  {icon} {name.upper()}: {res['detail']}")

    # GCAS informational
    results["gcas"] = {"passed": True, "informational": True,
                       "detail": f"Multi-version accepted: {', '.join(CONFIG['product']['valid_gcas'])}"}
    log.append({"time": ts, "check": "GCAS", "severity": "INFO", "detail": results["gcas"]["detail"]})

    critical = ["ocr", "barcode", "dimension", "alignment", "artifact"]
    overall_pass = all(results[k]["passed"] for k in critical)
    verdict = "PASS" if overall_pass else "FAIL"
    print(f"\n  ▶ Verdict: {verdict}")

    record = {
        "timestamp": datetime.datetime.now().isoformat(),
        "batch_id": "AUTO-WATCHER",
        "operator": "WATCHER",
        "shift": "AUTO",
        "artwork": artwork_path,
        "scan": scan_path,
        "verdict": verdict,
        "results": results,
        "log": log,
    }

    report_path = save_report(record, CONFIG)
    print(f"  📁 Report saved: {report_path}")
    return record


class LabelScanHandler(FileSystemEventHandler):
    def __init__(self, artwork_path: str, processed_dir: str):
        self.artwork_path = artwork_path
        self.processed_dir = processed_dir
        Path(processed_dir).mkdir(parents=True, exist_ok=True)

    def on_created(self, event):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return
        time.sleep(0.5)  # Wait for file to finish writing
        try:
            record = verify_label(str(path), self.artwork_path)
            # Move to processed
            dest = Path(self.processed_dir) / path.name
            shutil.move(str(path), str(dest))
        except Exception as e:
            print(f"  ⚠️  Error processing {path.name}: {e}")


def main():
    parser = argparse.ArgumentParser(description="LVS Folder Watcher — Auto-verify label scans")
    parser.add_argument("--artwork", required=True, help="Path to approved artwork reference image")
    parser.add_argument("--watch_dir", default=CONFIG["watcher"]["input_dir"],
                        help="Directory to watch for new scans")
    parser.add_argument("--processed_dir", default=CONFIG["watcher"]["processed_dir"],
                        help="Directory to move processed scans to")
    args = parser.parse_args()

    if not os.path.exists(args.artwork):
        print(f"ERROR: Artwork file not found: {args.artwork}")
        sys.exit(1)

    Path(args.watch_dir).mkdir(parents=True, exist_ok=True)

    if not WATCHDOG_AVAILABLE:
        print("ERROR: watchdog not installed. Run: pip install watchdog")
        sys.exit(1)

    print(f"🔍 LVS Folder Watcher started")
    print(f"   Watching: {args.watch_dir}")
    print(f"   Artwork:  {args.artwork}")
    print(f"   Reports:  {CONFIG['reports']['output_dir']}")
    print("   Press Ctrl+C to stop.\n")

    handler = LabelScanHandler(args.artwork, args.processed_dir)
    observer = Observer()
    observer.schedule(handler, args.watch_dir, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("\n✋ Watcher stopped.")
    observer.join()


if __name__ == "__main__":
    main()
