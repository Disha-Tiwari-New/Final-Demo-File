"""Config loader — reads config/settings.json and returns dict."""
import json
import os
from pathlib import Path

DEFAULT_CONFIG = {
    "product": {
        "name": "Pantene Silky Smooth 750ml",
        "sku": "LBF PTN BADDI Column 750ml BO",
        "valid_gcas": ["21462926", "21571042"],
        "illustration_ref": "ILST-00116375.002"
    },
    "dimensions": {
        "width_mm": 83.8,
        "height_mm": 160.0,
        "tolerance_mm": 0.5,
        "bleed_mm": 2.0,
        "copy_margin_mm": 2.0,
        "corner_radius_mm": 2.0
    },
    "barcode": {
        "type": "ECC200",
        "matrix_size": "12x12",
        "quiet_zone_mm": 6.0,
        "min_contrast": 0.6
    },
    "ocr": {
        "engine": "easyocr",
        "languages": ["en"],
        "min_confidence": 0.85,
        "required_texts": [
            "PANTENE",
            "HAIR SCIENCE",
            "SILKY SMOOTH",
            "PRO-V",
            "VITAMIN E",
            "SHAMPOO"
        ]
    },
    "alignment": {
        "max_shift_mm": 1.0,
        "min_match_points": 10
    },
    "artifact": {
        "pixel_diff_threshold_pct": 2.0,
        "min_contour_area_px": 50
    },
    "reports": {
        "output_dir": "reports/output",
        "formats": ["json", "csv"]
    },
    "watcher": {
        "input_dir": "sample_data/input",
        "processed_dir": "sample_data/processed",
        "artwork_dir": "sample_data/artwork"
    }
}


def load_config(path: str = None) -> dict:
    """Load config from JSON file, fall back to defaults."""
    config_path = path or os.path.join(
        Path(__file__).parent, "settings.json"
    )
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            user_cfg = json.load(f)
        # Deep merge user config over defaults
        merged = DEFAULT_CONFIG.copy()
        for k, v in user_cfg.items():
            if isinstance(v, dict) and k in merged:
                merged[k].update(v)
            else:
                merged[k] = v
        return merged
    return DEFAULT_CONFIG


def save_config(cfg: dict, path: str = None):
    """Persist config to JSON file."""
    config_path = path or os.path.join(
        Path(__file__).parent, "settings.json"
    )
    with open(config_path, "w") as f:
        json.dump(cfg, f, indent=2)
    print(f"Config saved to {config_path}")
