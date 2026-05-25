"""
Label Verification System (LVS) — v3.0
P&G Baddi Plant · Pantene Haircare Line
Redesigned UI: dark industrial theme, drag-to-compare slider, animated cards
"""

import streamlit as st
import streamlit.components.v1 as components
import cv2, numpy as np, json, os, io, csv, datetime, base64
from PIL import Image

from core.ocr_check       import run_ocr_check
from core.barcode_check   import run_barcode_check
from core.dimension_check import run_dimension_check
from core.alignment_check import run_alignment_check
from core.artifact_check  import run_artifact_check
from utils.report         import generate_report, save_report
from utils.image_utils    import load_image, preprocess_image, create_diff_overlay
from config.loader        import load_config

try:
    import plotly.graph_objects as go
    PLOTLY_OK = True
except ImportError:
    PLOTLY_OK = False

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LVS · P&G Baddi",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

CONFIG      = load_config()
SKU_OPTIONS = ["70","72","75","90","180","200","300","340",
               "400","500","600","625","650","1000","1150","1200"]

for k, d in [("history",[]),("total",0),("passed",0),("failed",0),
             ("last_diff",None),("last_record",None),
             ("last_art",None),("last_scan",None)]:
    if k not in st.session_state:
        st.session_state[k] = d

# ═════════════════════════════════════════════════════════════════════════════
# GLOBAL CSS — dark industrial theme
# ═════════════════════════════════════════════════════════════════════════════
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=Plus+Jakarta+Sans:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">

<style>
/* ── Root palette ── */
:root {
  --bg:       #0b0d12;
  --surface:  #12151c;
  --surface2: #1a1e28;
  --border:   #252933;
  --border2:  #2f3342;
  --accent:   #00e5c3;
  --accent2:  #6366f1;
  --pass:     #00d084;
  --fail:     #ff4466;
  --warn:     #f59e0b;
  --info:     #38bdf8;
  --text:     #dde3f0;
  --muted:    #7a8499;
  --font-h:   'Syne', sans-serif;
  --font-b:   'Plus Jakarta Sans', sans-serif;
  --font-m:   'JetBrains Mono', monospace;
}

/* ── App background ── */
.stApp { background: var(--bg) !important; font-family: var(--font-b); color: var(--text); }
.stApp > header { background: transparent !important; }
section[data-testid="stSidebar"] { background: var(--surface) !important; border-right: 1px solid var(--border); }

/* ── Typography ── */
h1,h2,h3,h4 { font-family: var(--font-h) !important; color: var(--text) !important; letter-spacing: -0.02em; }
p, label, span, div { color: var(--text); }
code { font-family: var(--font-m) !important; background: var(--surface2) !important;
       color: var(--accent) !important; padding: 2px 6px; border-radius: 4px; }

/* ── Tabs ── */
[data-baseweb="tab-list"] {
  background: var(--surface) !important;
  border-radius: 12px !important;
  padding: 4px !important;
  gap: 2px !important;
  border: 1px solid var(--border) !important;
}
[data-baseweb="tab"] {
  background: transparent !important;
  color: var(--muted) !important;
  font-family: var(--font-b) !important;
  font-weight: 500 !important;
  font-size: 13px !important;
  border-radius: 8px !important;
  padding: 8px 16px !important;
  transition: all 0.2s !important;
}
[aria-selected="true"][data-baseweb="tab"] {
  background: var(--surface2) !important;
  color: var(--accent) !important;
  border-bottom: 2px solid var(--accent) !important;
}
[data-baseweb="tab-panel"] { padding-top: 24px !important; }

/* ── Buttons ── */
.stButton > button {
  background: linear-gradient(135deg, var(--accent2), #818cf8) !important;
  color: #fff !important;
  border: none !important;
  border-radius: 10px !important;
  font-family: var(--font-b) !important;
  font-weight: 600 !important;
  font-size: 14px !important;
  padding: 10px 24px !important;
  letter-spacing: 0.02em !important;
  box-shadow: 0 4px 15px rgba(99,102,241,0.35) !important;
  transition: all 0.2s !important;
}
.stButton > button:hover {
  transform: translateY(-2px) !important;
  box-shadow: 0 8px 25px rgba(99,102,241,0.5) !important;
}
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, var(--accent), #00a896) !important;
  box-shadow: 0 4px 15px rgba(0,229,195,0.3) !important;
}
.stButton > button[kind="primary"]:hover {
  box-shadow: 0 8px 25px rgba(0,229,195,0.5) !important;
}
.stButton > button:disabled {
  background: var(--border2) !important;
  box-shadow: none !important;
  color: var(--muted) !important;
}

/* ── Download buttons ── */
.stDownloadButton > button {
  background: var(--surface2) !important;
  color: var(--accent) !important;
  border: 1px solid var(--border2) !important;
  border-radius: 8px !important;
  font-family: var(--font-m) !important;
  font-size: 12px !important;
}

/* ── Metrics ── */
[data-testid="metric-container"] {
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-radius: 12px !important;
  padding: 16px 20px !important;
}
[data-testid="metric-container"] label {
  color: var(--muted) !important;
  font-family: var(--font-b) !important;
  font-size: 11px !important;
  text-transform: uppercase !important;
  letter-spacing: 0.08em !important;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
  color: var(--text) !important;
  font-family: var(--font-h) !important;
  font-size: 28px !important;
  font-weight: 700 !important;
}
[data-testid="stMetricDelta"] { font-size: 12px !important; }

/* ── File uploader ── */
[data-testid="stFileUploader"] {
  background: var(--surface) !important;
  border: 2px dashed var(--border2) !important;
  border-radius: 12px !important;
  padding: 20px !important;
  transition: border-color 0.2s !important;
}
[data-testid="stFileUploader"]:hover { border-color: var(--accent) !important; }
[data-testid="stFileUploader"] label { color: var(--muted) !important; }

/* ── Expander ── */
[data-testid="stExpander"] {
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
}
[data-testid="stExpander"] summary { color: var(--text) !important; font-weight: 600 !important; }

/* ── Selectbox / text input ── */
[data-baseweb="select"] > div,
.stTextInput > div > div > input {
  background: var(--surface2) !important;
  border: 1px solid var(--border2) !important;
  border-radius: 8px !important;
  color: var(--text) !important;
  font-family: var(--font-b) !important;
}

/* ── Alerts / info boxes ── */
.stAlert { border-radius: 10px !important; font-family: var(--font-b) !important; }
[data-baseweb="notification"] { border-radius: 10px !important; }

/* ── Progress bar ── */
[data-testid="stProgressBar"] > div > div {
  background: linear-gradient(90deg, var(--accent), var(--accent2)) !important;
  border-radius: 4px !important;
}

/* ── Dataframe ── */
[data-testid="stDataFrame"] { border-radius: 10px !important; overflow: hidden !important; }
iframe { border-radius: 10px !important; }

/* ── Toggle ── */
[data-testid="stToggle"] label { color: var(--text) !important; }

/* ── Divider ── */
hr { border-color: var(--border) !important; opacity: 0.6 !important; }

/* ── Custom card ── */
.lvs-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 18px 20px;
  margin-bottom: 12px;
  transition: border-color 0.25s, box-shadow 0.25s, transform 0.2s;
  position: relative;
  overflow: hidden;
}
.lvs-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 3px;
  background: linear-gradient(90deg, var(--accent2), var(--accent));
  opacity: 0;
  transition: opacity 0.25s;
}
.lvs-card:hover { border-color: var(--border2); box-shadow: 0 8px 32px rgba(0,0,0,0.4);
                   transform: translateY(-2px); }
.lvs-card:hover::before { opacity: 1; }
.lvs-card.pass { border-left: 3px solid var(--pass); }
.lvs-card.fail { border-left: 3px solid var(--fail); }
.lvs-card.warn { border-left: 3px solid var(--warn); }
.lvs-card.info { border-left: 3px solid var(--info); }
.lvs-card h4 { margin: 0 0 6px; font-size: 14px; font-family: var(--font-b); font-weight: 600; }
.lvs-card .detail { font-size: 12px; color: var(--muted); font-family: var(--font-m); }
.lvs-card .badge {
  display: inline-block; font-size: 10px; font-weight: 700; letter-spacing: 0.08em;
  padding: 3px 8px; border-radius: 20px; text-transform: uppercase; margin-bottom: 8px;
}
.badge-pass { background: rgba(0,208,132,0.15); color: var(--pass); }
.badge-fail { background: rgba(255,68,102,0.15); color: var(--fail); }
.badge-warn { background: rgba(245,158,11,0.15); color: var(--warn); }
.badge-info { background: rgba(56,189,248,0.15); color: var(--info); }

/* ── Verdict banner ── */
.verdict-pass {
  background: linear-gradient(135deg, rgba(0,208,132,0.12), rgba(0,229,195,0.06));
  border: 1px solid rgba(0,208,132,0.3);
  border-radius: 16px;
  padding: 24px 32px;
  text-align: center;
  animation: fadeSlideIn 0.5s ease;
}
.verdict-fail {
  background: linear-gradient(135deg, rgba(255,68,102,0.12), rgba(180,0,60,0.06));
  border: 1px solid rgba(255,68,102,0.3);
  border-radius: 16px;
  padding: 24px 32px;
  text-align: center;
  animation: fadeSlideIn 0.5s ease;
}
.verdict-pass h2 { color: var(--pass) !important; font-size: 28px !important; margin: 0 0 4px; }
.verdict-fail h2 { color: var(--fail) !important; font-size: 28px !important; margin: 0 0 4px; }
.verdict-pass p, .verdict-fail p { color: var(--muted); font-size: 13px; margin: 0; }

@keyframes fadeSlideIn {
  from { opacity: 0; transform: translateY(-12px); }
  to   { opacity: 1; transform: translateY(0); }
}
@keyframes pulse-pass {
  0%, 100% { box-shadow: 0 0 0 0 rgba(0,208,132,0.4); }
  50%       { box-shadow: 0 0 0 8px rgba(0,208,132,0); }
}
@keyframes pulse-fail {
  0%, 100% { box-shadow: 0 0 0 0 rgba(255,68,102,0.4); }
  50%       { box-shadow: 0 0 0 8px rgba(255,68,102,0); }
}

/* ── KPI card ── */
.kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }
.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 20px 24px;
  text-align: center;
  transition: transform 0.2s, box-shadow 0.2s;
}
.kpi-card:hover { transform: translateY(-3px); box-shadow: 0 12px 40px rgba(0,0,0,0.5); }
.kpi-card .kpi-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.1em;
                        color: var(--muted); margin-bottom: 8px; }
.kpi-card .kpi-value { font-family: var(--font-h); font-size: 36px; font-weight: 800; line-height: 1; }
.kpi-card .kpi-sub   { font-size: 11px; color: var(--muted); margin-top: 4px; }
.kpi-total  .kpi-value { color: var(--text); }
.kpi-pass   .kpi-value { color: var(--pass); }
.kpi-fail   .kpi-value { color: var(--fail); }
.kpi-rate   .kpi-value { color: var(--accent); }

/* ── Page header ── */
.lvs-header {
  background: linear-gradient(135deg, var(--surface) 0%, #0f1420 100%);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 24px 32px;
  margin-bottom: 24px;
  display: flex;
  align-items: center;
  gap: 20px;
}
.lvs-header-icon { font-size: 40px; }
.lvs-header h1 { font-family: var(--font-h); font-size: 26px; font-weight: 800;
                  color: var(--text) !important; margin: 0; letter-spacing: -0.03em; }
.lvs-header p  { color: var(--muted); font-size: 13px; margin: 4px 0 0; }
.lvs-header .status-dot {
  width: 10px; height: 10px; border-radius: 50%;
  background: var(--pass);
  box-shadow: 0 0 8px var(--pass);
  animation: pulse-pass 2s infinite;
  display: inline-block; margin-right: 6px;
}

/* ── Upload zone ── */
.upload-zone {
  background: var(--surface);
  border: 2px dashed var(--border2);
  border-radius: 14px;
  padding: 28px 24px;
  text-align: center;
  transition: all 0.25s;
}
.upload-zone:hover { border-color: var(--accent); background: rgba(0,229,195,0.04); }
.upload-zone h4 { font-family: var(--font-h); font-size: 15px; margin: 0 0 6px; }
.upload-zone p  { color: var(--muted); font-size: 12px; margin: 0; }

/* ── Log entry ── */
.log-entry {
  display: flex; align-items: flex-start; gap: 12px;
  padding: 10px 14px;
  border-radius: 8px;
  margin-bottom: 6px;
  background: var(--surface);
  border: 1px solid var(--border);
  font-size: 13px;
}
.log-time { font-family: var(--font-m); color: var(--muted); font-size: 11px; white-space: nowrap; }
.log-check { font-weight: 600; min-width: 80px; }
.log-detail { color: var(--muted); flex: 1; }

/* ── Sidebar custom ── */
.sidebar-stat {
  background: var(--surface2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 8px;
}
.sidebar-stat .label { font-size: 10px; text-transform: uppercase; letter-spacing: 0.1em; color: var(--muted); }
.sidebar-stat .value { font-family: var(--font-h); font-size: 22px; font-weight: 700; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--surface); }
::-webkit-scrollbar-thumb { background: var(--border2); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: var(--muted); }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def pil_to_b64(img: Image.Image, quality: int = 82) -> str:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode()

def cv_to_pil(img_bgr: np.ndarray) -> Image.Image:
    return Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))

def _record_to_csv_row(rec):
    row = {
        "Timestamp":    rec["timestamp"],
        "Product Code": rec.get("product_code", ""),
        "SKU":          rec.get("sku", ""),
        "Variant":      rec.get("variant", ""),
        "Artwork":      rec.get("artwork", ""),
        "Scan":         rec.get("scan", ""),
        "Verdict":      rec["verdict"],
    }
    for chk in ["ocr","barcode","dimension","alignment","artifact"]:
        r = rec["results"].get(chk, {})
        row[f"{chk}_pass"]   = r.get("passed", "")
        row[f"{chk}_detail"] = r.get("detail", "")
    return row

def _history_to_csv(records):
    if not records:
        return ""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(_record_to_csv_row(records[0]).keys()))
    w.writeheader()
    for r in records:
        w.writerow(_record_to_csv_row(r))
    return buf.getvalue()

def _clean_results(results: dict) -> dict:
    """
    Strip non-JSON-serializable values (numpy arrays, etc.) from check results
    so they can be stored in session_state and rendered with st.json() safely.
    """
    cleaned = {}
    for key, res in results.items():
        if isinstance(res, dict):
            cleaned[key] = {k: v for k, v in res.items()
                            if not hasattr(v, "dtype") and not hasattr(v, "tolist")}
        else:
            cleaned[key] = res
    return cleaned
    if passed:
        st.markdown(f"""
        <div class="verdict-pass">
          <h2>✅ INSPECTION PASSED</h2>
          <p>Batch approved for release &nbsp;·&nbsp; {ts}</p>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="verdict-fail">
          <h2>❌ INSPECTION FAILED</h2>
          <p>Do not release batch &nbsp;·&nbsp; {ts}</p>
        </div>""", unsafe_allow_html=True)

def check_cards(results: dict):
    """Render a row of animated check-result cards."""
    checks = [
        ("ocr",       "OCR Text",    "🔤"),
        ("barcode",   "Barcode",     "▦"),
        ("dimension", "Dimensions",  "📐"),
        ("alignment", "Alignment",   "🎯"),
        ("artifact",  "Artifacts",   "🔍"),
    ]
    cols = st.columns(5)
    for col, (key, label, icon) in zip(cols, checks):
        if key not in results:
            continue
        res  = results[key]
        ok   = res["passed"]
        cls  = "pass" if ok else "fail"
        badge_cls = "badge-pass" if ok else "badge-fail"
        badge_txt = "PASS" if ok else "FAIL"
        col.markdown(f"""
        <div class="lvs-card {cls}" style="text-align:center;padding:16px 12px;">
          <div style="font-size:24px;margin-bottom:8px">{icon}</div>
          <h4 style="margin:0 0 6px">{label}</h4>
          <span class="badge {badge_cls}">{badge_txt}</span>
          <div class="detail">{res['detail']}</div>
        </div>""", unsafe_allow_html=True)

def comparison_slider(img_art: Image.Image, img_scan: Image.Image, height: int = 500):
    """Interactive drag-to-compare slider between artwork and scan."""
    b64_art  = pil_to_b64(img_art)
    b64_scan = pil_to_b64(img_scan)
    html = f"""
    <style>
      .cmp-wrap {{
        position: relative; width: 100%; height: {height}px;
        border-radius: 12px; overflow: hidden;
        border: 1px solid #252933; background: #0b0d12;
        cursor: col-resize; user-select: none;
      }}
      .cmp-img {{
        position: absolute; top: 0; left: 0;
        width: 100%; height: 100%;
        display: flex; align-items: center; justify-content: center;
      }}
      .cmp-img img {{
        max-width: 100%; max-height: 100%; object-fit: contain; display: block; pointer-events: none;
      }}
      .cmp-after {{
        clip-path: inset(0 50% 0 0);
        transition: clip-path 0s;
      }}
      .cmp-divider {{
        position: absolute; top: 0; left: 50%; width: 3px; height: 100%;
        background: linear-gradient(180deg, #00e5c3, #6366f1);
        transform: translateX(-50%);
        cursor: col-resize; z-index: 10;
      }}
      .cmp-handle {{
        position: absolute; top: 50%; left: 50%;
        transform: translate(-50%, -50%);
        width: 40px; height: 40px; border-radius: 50%;
        background: #12151c; border: 3px solid #00e5c3;
        display: flex; align-items: center; justify-content: center;
        font-size: 14px; color: #00e5c3; cursor: col-resize; z-index: 11;
        box-shadow: 0 4px 20px rgba(0,229,195,0.4);
      }}
      .cmp-label {{
        position: absolute; top: 12px;
        background: rgba(11,13,18,0.85);
        backdrop-filter: blur(6px);
        border-radius: 6px; padding: 4px 10px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px; font-weight: 500; letter-spacing: 0.06em;
        border: 1px solid #252933;
      }}
      .cmp-label-l {{ left: 12px;  color: #38bdf8; border-color: rgba(56,189,248,0.3); }}
      .cmp-label-r {{ right: 12px; color: #00e5c3; border-color: rgba(0,229,195,0.3); }}
      .cmp-pct {{
        position: absolute; bottom: 12px; left: 50%; transform: translateX(-50%);
        background: rgba(11,13,18,0.85); border-radius: 20px; padding: 4px 14px;
        font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #7a8499;
        border: 1px solid #252933;
      }}
    </style>
    <div class="cmp-wrap" id="cmpWrap">
      <div class="cmp-img cmp-before">
        <img src="data:image/jpeg;base64,{b64_art}" alt="Artwork">
      </div>
      <div class="cmp-img cmp-after" id="cmpAfter">
        <img src="data:image/jpeg;base64,{b64_scan}" alt="Scan">
      </div>
      <div class="cmp-divider" id="cmpDiv">
        <div class="cmp-handle">⇔</div>
      </div>
      <span class="cmp-label cmp-label-l">ARTWORK</span>
      <span class="cmp-label cmp-label-r">SCAN</span>
      <span class="cmp-pct" id="cmpPct">50%</span>
    </div>
    <script>
      (function() {{
        const wrap   = document.getElementById('cmpWrap');
        const after  = document.getElementById('cmpAfter');
        const divider= document.getElementById('cmpDiv');
        const pct    = document.getElementById('cmpPct');
        let dragging = false;

        function update(x) {{
          const rect = wrap.getBoundingClientRect();
          let p = Math.max(0, Math.min(1, (x - rect.left) / rect.width));
          const pctVal = Math.round(p * 100);
          const right  = Math.round((1 - p) * 100);
          after.style.clipPath    = `inset(0 ${{right}}% 0 0)`;
          divider.style.left      = (p * 100) + '%';
          pct.textContent         = pctVal + '%';
        }}

        wrap.addEventListener('mousedown', e => {{ dragging = true; update(e.clientX); e.preventDefault(); }});
        window.addEventListener('mousemove', e => {{ if (dragging) update(e.clientX); }});
        window.addEventListener('mouseup',   () => dragging = false);

        wrap.addEventListener('touchstart', e => {{ dragging = true; update(e.touches[0].clientX); }}, {{passive:true}});
        window.addEventListener('touchmove', e => {{ if (dragging) update(e.touches[0].clientX); }}, {{passive:true}});
        window.addEventListener('touchend',  () => dragging = false);
      }})();
    </script>
    """
    components.html(html, height=height + 10)

def diff_with_overlay(diff_img_bgr, height: int = 500):
    """Show diff overlay image in styled container."""
    pil = cv_to_pil(diff_img_bgr)
    b64 = pil_to_b64(pil)
    st.markdown(f"""
    <div style="border-radius:12px;overflow:hidden;border:1px solid #252933;background:#0b0d12;text-align:center;padding:8px;">
      <div style="font-family:'JetBrains Mono',monospace;font-size:11px;color:#ff4466;
                  letter-spacing:0.06em;margin-bottom:6px;padding:4px 0">
        ⬤ DIFFERENCE OVERLAY — red = discrepancy
      </div>
      <img src="data:image/jpeg;base64,{b64}" style="max-width:100%;max-height:{height}px;
           border-radius:8px;display:block;margin:0 auto;">
    </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:8px 0 16px">
      <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/8/85/Procter_%26_Gamble_logo.svg/200px-Procter_%26_Gamble_logo.svg.png"
           style="width:90px;filter:brightness(0) invert(1);opacity:0.85">
    </div>""", unsafe_allow_html=True)

    st.markdown("#### ⚙️ Configuration")
    st.markdown(f"""
    <div class="lvs-card" style="padding:12px 14px;">
      <div style="font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:0.08em">Product</div>
      <div style="font-weight:600;font-size:13px;margin-top:3px">{CONFIG['product']['name']}</div>
      <div style="font-size:11px;color:var(--muted);margin-top:8px">GCAS</div>
      <div style="font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--accent)">
        {', '.join(CONFIG['product']['valid_gcas'])}
      </div>
      <div style="font-size:11px;color:var(--muted);margin-top:8px">Label Size</div>
      <div style="font-family:'JetBrains Mono',monospace;font-size:12px">
        {CONFIG['dimensions']['width_mm']}×{CONFIG['dimensions']['height_mm']} mm
        &nbsp;±{CONFIG['dimensions']['tolerance_mm']}
      </div>
    </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 🧩 Check Modules")
    enable_ocr      = st.toggle("OCR Text Verification",    value=True)
    enable_barcode  = st.toggle("Barcode / 2D Matrix",      value=True)
    enable_dim      = st.toggle("Dimension Validation",     value=True)
    enable_align    = st.toggle("Alignment & Registration", value=True)
    enable_artifact = st.toggle("Artifact Detection",       value=True)

    st.markdown("---")
    st.markdown("#### 📊 Session Stats")
    total  = st.session_state.total
    passed = st.session_state.passed
    failed = st.session_state.failed
    rate   = round((passed/total)*100, 1) if total else 0.0
    st.markdown(f"""
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:8px">
      <div class="sidebar-stat">
        <div class="label">Total</div>
        <div class="value">{total}</div>
      </div>
      <div class="sidebar-stat">
        <div class="label">Pass Rate</div>
        <div class="value" style="color:var(--accent)">{rate}%</div>
      </div>
      <div class="sidebar-stat">
        <div class="label">✅ Passed</div>
        <div class="value" style="color:var(--pass)">{passed}</div>
      </div>
      <div class="sidebar-stat">
        <div class="label">❌ Failed</div>
        <div class="value" style="color:var(--fail)">{failed}</div>
      </div>
    </div>""", unsafe_allow_html=True)

    if total > 0:
        st.progress(passed / total)

    if st.button("🔄 Reset Session", use_container_width=True):
        for k in ["history","last_diff","last_record","last_art","last_scan"]:
            st.session_state[k] = [] if k == "history" else None
        st.session_state.total = st.session_state.passed = st.session_state.failed = 0
        st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE HEADER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="lvs-header">
  <div class="lvs-header-icon">🔬</div>
  <div>
    <h1>Label Verification System</h1>
    <p><span class="status-dot"></span>Live · P&G Baddi Plant · Pantene Haircare Line · Automated Print Quality Inspection</p>
  </div>
</div>""", unsafe_allow_html=True)

tab_verify, tab_results, tab_history, tab_dashboard, tab_batch = st.tabs([
    "🔍 Verify Label",
    "📊 Results & Diff",
    "📋 Inspection History",
    "📈 Dashboard",
    "⚡ Batch Processing",
])

# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — VERIFY
# ═════════════════════════════════════════════════════════════════════════════
with tab_verify:
    col_art, col_scan = st.columns(2, gap="large")

    with col_art:
        st.markdown("""
        <div class="upload-zone">
          <h4>📄 Artwork — Reference</h4>
          <p>Upload the approved master artwork file</p>
        </div>""", unsafe_allow_html=True)
        artwork_file = st.file_uploader("", type=["jpg","jpeg","png","tiff","tif","bmp"],
                                        key="artwork_upload", label_visibility="collapsed")
        if artwork_file:
            artwork_img = load_image(artwork_file)
            st.image(artwork_img, caption=f"✓ {artwork_file.name}", use_container_width=True)

    with col_scan:
        st.markdown("""
        <div class="upload-zone">
          <h4>📷 Scanned Label — Physical</h4>
          <p>Upload the scanned image from the line</p>
        </div>""", unsafe_allow_html=True)
        scan_file = st.file_uploader("", type=["jpg","jpeg","png","tiff","tif","bmp"],
                                     key="scan_upload", label_visibility="collapsed")
        if scan_file:
            scan_img = load_image(scan_file)
            st.image(scan_img, caption=f"✓ {scan_file.name}", use_container_width=True)

    st.markdown("---")

    with st.expander("📝 Product Metadata", expanded=False):
        mc1, mc2, mc3 = st.columns(3)
        product_code = mc1.text_input("Product Code", placeholder="e.g. PAN-750-BO-001")
        sku_sel = mc2.selectbox("SKU (ml)", ["— select —"] + SKU_OPTIONS)
        sku     = "" if sku_sel == "— select —" else sku_sel
        variant = mc3.text_input("Variant", placeholder="e.g. Silky Smooth")

    run_disabled = not (artwork_file and scan_file)
    if st.button("▶  Run Verification", type="primary",
                 disabled=run_disabled, use_container_width=True):

        art_cv  = preprocess_image(artwork_img)
        scan_cv = preprocess_image(scan_img)
        results = {}
        log_entries = []
        ts = datetime.datetime.now().strftime("%H:%M:%S")

        steps = []
        if enable_ocr:      steps.append(("ocr",       "OCR Text Verification",    lambda: run_ocr_check(scan_cv, CONFIG)))
        if enable_barcode:  steps.append(("barcode",   "Barcode / 2D Matrix",      lambda: run_barcode_check(scan_cv, CONFIG)))
        if enable_dim:      steps.append(("dimension", "Dimension Validation",     lambda: run_dimension_check(scan_cv, art_cv, CONFIG)))
        if enable_align:    steps.append(("alignment", "Alignment & Registration", lambda: run_alignment_check(scan_cv, art_cv, CONFIG)))
        if enable_artifact: steps.append(("artifact",  "Artifact Detection",       lambda: run_artifact_check(scan_cv, art_cv, CONFIG)))

        prog = st.progress(0.0, text="Starting verification…")
        step_container = st.empty()

        for i, (key, label, fn) in enumerate(steps):
            prog.progress((i + 0.5) / len(steps), text=f"Running {label}…")
            step_container.markdown(f"""
            <div class="log-entry">
              <span style="color:var(--accent);font-size:14px">⟳</span>
              <span class="log-check">{label}</span>
              <span class="log-detail">Processing…</span>
            </div>""", unsafe_allow_html=True)
            res = fn()
            results[key] = res
            sev = "PASS" if res["passed"] else ("WARN" if key == "alignment" else "FAIL")
            log_entries.append({"time": ts, "check": key.upper(), "severity": sev, "detail": res["detail"]})
            prog.progress((i + 1) / len(steps), text=f"✓ {label} — {sev}")

        step_container.empty()
        prog.empty()

        results["gcas"] = {"passed": True, "informational": True,
                           "detail": f"Multi-version SKU — GCAS {', '.join(CONFIG['product']['valid_gcas'])} accepted."}
        log_entries.append({"time": ts, "check": "GCAS", "severity": "INFO",
                            "detail": results["gcas"]["detail"]})

        critical = ["ocr","barcode","dimension","alignment","artifact"]
        overall_pass = all(results[k]["passed"] for k in critical if k in results)

        record = {
            "timestamp":    datetime.datetime.now().isoformat(),
            "product_code": product_code or "—",
            "sku":          sku or "—",
            "variant":      variant or "—",
            "artwork":      artwork_file.name,
            "scan":         scan_file.name,
            "verdict":      "PASS" if overall_pass else "FAIL",
            "results":      _clean_results(results),
            "log":          log_entries,
        }
        st.session_state.history.insert(0, record)
        st.session_state.total  += 1
        if overall_pass:
            st.session_state.passed += 1
        else:
            st.session_state.failed += 1

        diff_overlay = create_diff_overlay(art_cv, scan_cv)
        st.session_state.last_diff   = diff_overlay
        st.session_state.last_record = record
        st.session_state.last_art    = artwork_img
        st.session_state.last_scan   = scan_img
        save_report(record, CONFIG)

        st.markdown("<br>", unsafe_allow_html=True)
        verdict_banner(overall_pass, record["timestamp"][:19].replace("T", " "))
        st.markdown("<br>", unsafe_allow_html=True)

        st.markdown("#### Check Results")
        check_cards(results)

        st.markdown("<br>", unsafe_allow_html=True)
        st.info("📊 Switch to **Results & Diff** to see the drag-to-compare image viewer and full report.")

    elif run_disabled:
        st.markdown("""
        <div class="lvs-card" style="text-align:center;padding:40px;border-style:dashed">
          <div style="font-size:40px;margin-bottom:12px">⬆️</div>
          <h4 style="margin:0 0 8px">Upload both images to begin</h4>
          <p style="color:var(--muted);margin:0;font-size:13px">
            Upload an artwork reference on the left and the scanned label on the right,
            then click <strong>Run Verification</strong>.
          </p>
        </div>""", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — RESULTS & DIFF
# ═════════════════════════════════════════════════════════════════════════════
with tab_results:
    if st.session_state.last_record is None:
        st.markdown("""
        <div class="lvs-card" style="text-align:center;padding:40px">
          <div style="font-size:40px;margin-bottom:12px">📊</div>
          <h4>No results yet</h4>
          <p style="color:var(--muted)">Run a verification in the <strong>Verify Label</strong> tab first.</p>
        </div>""", unsafe_allow_html=True)
    else:
        record  = st.session_state.last_record
        ts_disp = record["timestamp"][:19].replace("T", " ")
        verdict_banner(record["verdict"] == "PASS", ts_disp)

        st.markdown("<br>", unsafe_allow_html=True)

        # Metadata row
        mc1, mc2, mc3, mc4 = st.columns(4)
        mc1.metric("Product Code", record.get("product_code", "—"))
        mc2.metric("SKU",          record.get("sku", "—"))
        mc3.metric("Variant",      record.get("variant", "—"))
        fails = [k.upper() for k in ["ocr","barcode","dimension","alignment","artifact"]
                 if k in record["results"] and not record["results"][k]["passed"]]
        mc4.metric("Failed Checks", len(fails) if fails else 0)

        st.markdown("---")

        # Drag-to-compare + diff overlay
        v_col1, v_col2 = st.columns([2, 1], gap="large")
        with v_col1:
            st.markdown("#### 🖼️ Drag to Compare — Artwork vs Scan")
            st.caption("Click and drag left/right to reveal artwork or scan")
            comparison_slider(st.session_state.last_art, st.session_state.last_scan, height=480)
        with v_col2:
            st.markdown("#### 🔴 Difference Overlay")
            st.caption("Red regions = pixel-level discrepancies")
            if st.session_state.last_diff is not None:
                diff_with_overlay(st.session_state.last_diff, height=480)

        st.markdown("---")
        st.markdown("#### 🔎 Check Results")
        check_cards(record["results"])

        st.markdown("---")
        st.markdown("#### 📋 Inspection Log")
        sev_color = {"PASS": "var(--pass)", "FAIL": "var(--fail)", "WARN": "var(--warn)", "INFO": "var(--info)"}
        sev_icon  = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️", "INFO": "ℹ️"}
        for entry in record["log"]:
            sev = entry["severity"]
            st.markdown(f"""
            <div class="log-entry">
              <span class="log-time">{entry['time']}</span>
              <span class="log-check" style="color:{sev_color.get(sev,'var(--text)')}">{sev_icon.get(sev,'•')} {entry['check']}</span>
              <span class="log-detail">{entry['detail']}</span>
            </div>""", unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("#### ⬇️ Export")
        e1, e2, e3 = st.columns(3)
        e1.download_button("📄 JSON Report",
            json.dumps(record, indent=2, default=str),
            f"LVS_{record['timestamp'][:10]}.json", "application/json")
        csv_buf = io.StringIO()
        w = csv.DictWriter(csv_buf, fieldnames=list(_record_to_csv_row(record).keys()))
        w.writeheader(); w.writerow(_record_to_csv_row(record))
        e2.download_button("📊 CSV Report", csv_buf.getvalue(),
            f"LVS_{record['timestamp'][:10]}.csv", "text/csv")

# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — HISTORY
# ═════════════════════════════════════════════════════════════════════════════
with tab_history:
    history = st.session_state.history

    if not history:
        st.markdown("""
        <div class="lvs-card" style="text-align:center;padding:40px">
          <div style="font-size:40px;margin-bottom:12px">📋</div>
          <h4>No inspections yet</h4>
          <p style="color:var(--muted)">History builds up as you run verifications.</p>
        </div>""", unsafe_allow_html=True)
    else:
        fc1, fc2, fc3 = st.columns(3)
        f_v = fc1.selectbox("Verdict", ["All","PASS","FAIL"], key="h_v")
        f_s = fc2.selectbox("SKU", ["All"]+[s for s in SKU_OPTIONS if any(r.get("sku")==s for r in history)], key="h_s")
        f_q = fc3.text_input("Search code / variant", "", key="h_q")

        filtered = history
        if f_v != "All": filtered = [r for r in filtered if r["verdict"] == f_v]
        if f_s != "All": filtered = [r for r in filtered if r.get("sku") == f_s]
        if f_q:
            q = f_q.lower()
            filtered = [r for r in filtered if q in r.get("product_code","").lower() or q in r.get("variant","").lower()]

        st.markdown(f"""
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
          <span style="color:var(--muted);font-size:13px">
            Showing <strong style="color:var(--text)">{len(filtered)}</strong> of
            <strong style="color:var(--text)">{len(history)}</strong> records
          </span>
        </div>""", unsafe_allow_html=True)

        ex1, ex2 = st.columns(2)
        ex1.download_button("⬇️ Export Filtered CSV", _history_to_csv(filtered),
                             "LVS_history_filtered.csv", "text/csv")
        ex2.download_button("⬇️ Export All CSV", _history_to_csv(history),
                             "LVS_history_all.csv", "text/csv")
        st.markdown("<br>", unsafe_allow_html=True)

        for rec in filtered:
            v    = rec["verdict"]
            ok   = v == "PASS"
            cls  = "pass" if ok else "fail"
            ts   = rec["timestamp"][:19].replace("T", " ")
            fails = [k.upper() for k in ["ocr","barcode","dimension","alignment","artifact"]
                     if k in rec["results"] and not rec["results"][k]["passed"]]

            with st.expander(
                f"{'✅' if ok else '❌'}  {ts}  ·  {rec.get('product_code','—')}  ·  SKU {rec.get('sku','—')}  ·  {v}"
            ):
                dc1, dc2, dc3 = st.columns(3)
                dc1.metric("Verdict",  v)
                dc2.metric("SKU",      rec.get("sku","—"))
                dc3.metric("Variant",  rec.get("variant","—"))
                check_cards(rec["results"])
                with st.expander("Raw JSON"):
                    st.json(rec["results"])

# ═════════════════════════════════════════════════════════════════════════════
# TAB 4 — DASHBOARD
# ═════════════════════════════════════════════════════════════════════════════
with tab_dashboard:
    history = st.session_state.history

    if not history:
        st.markdown("""
        <div class="lvs-card" style="text-align:center;padding:60px 40px">
          <div style="font-size:48px;margin-bottom:16px">📈</div>
          <h4>Dashboard activates after first inspection</h4>
          <p style="color:var(--muted)">Head to <strong>Verify Label</strong> and run your first check.</p>
        </div>""", unsafe_allow_html=True)
    else:
        total  = st.session_state.total
        passed = st.session_state.passed
        failed = st.session_state.failed
        pass_r = round((passed/total)*100, 1) if total else 0.0
        fail_r = round((failed/total)*100, 1) if total else 0.0

        # KPI cards
        st.markdown(f"""
        <div class="kpi-grid">
          <div class="kpi-card kpi-total">
            <div class="kpi-label">Total Inspected</div>
            <div class="kpi-value">{total}</div>
            <div class="kpi-sub">this session</div>
          </div>
          <div class="kpi-card kpi-pass">
            <div class="kpi-label">Passed</div>
            <div class="kpi-value">{passed}</div>
            <div class="kpi-sub">{pass_r}% of total</div>
          </div>
          <div class="kpi-card kpi-fail">
            <div class="kpi-label">Failed</div>
            <div class="kpi-value">{failed}</div>
            <div class="kpi-sub">{fail_r}% of total</div>
          </div>
          <div class="kpi-card kpi-rate">
            <div class="kpi-label">Pass Rate</div>
            <div class="kpi-value">{pass_r}%</div>
            <div class="kpi-sub">{"🟢 target met" if pass_r >= 90 else "🔴 below target"}</div>
          </div>
        </div>""", unsafe_allow_html=True)

        if PLOTLY_OK:
            dark_layout = dict(
                paper_bgcolor="#12151c", plot_bgcolor="#12151c",
                font=dict(color="#dde3f0", family="Plus Jakarta Sans"),
                margin=dict(t=40, b=20, l=20, r=20),
            )

            # Row 1: pie + bar
            pc1, pc2 = st.columns(2, gap="large")

            with pc1:
                fig_pie = go.Figure(go.Pie(
                    labels=["PASS","FAIL"], values=[passed, failed],
                    marker=dict(colors=["#00d084","#ff4466"],
                                line=dict(color="#12151c", width=2)),
                    hole=0.5, textinfo="label+percent",
                    textfont=dict(color="#dde3f0", size=13),
                ))
                fig_pie.update_layout(
                    title=dict(text="Pass / Fail Split", font=dict(size=15, family="Syne")),
                    showlegend=False, height=280, **dark_layout)
                st.plotly_chart(fig_pie, use_container_width=True)

            with pc2:
                check_keys_map = {"OCR":"ocr","Barcode":"barcode","Dimensions":"dimension",
                                   "Alignment":"alignment","Artifacts":"artifact"}
                names  = list(check_keys_map.keys())
                counts = [sum(1 for r in history if ck in r["results"]
                              and not r["results"][ck]["passed"])
                          for ck in check_keys_map.values()]
                colors = ["#ff4466" if c > 0 else "#00d084" for c in counts]

                fig_bar = go.Figure(go.Bar(
                    x=names, y=counts, marker_color=colors,
                    text=counts, textposition="outside",
                    textfont=dict(color="#dde3f0"),
                ))
                fig_bar.update_layout(
                    title=dict(text="Failures by Check Type", font=dict(size=15, family="Syne")),
                    xaxis=dict(gridcolor="#252933"),
                    yaxis=dict(gridcolor="#252933", zeroline=False),
                    height=280, **dark_layout)
                st.plotly_chart(fig_bar, use_container_width=True)

            # Row 2: trend line
            times  = [r["timestamp"][:19].replace("T"," ") for r in reversed(history)]
            verd   = [r["verdict"] for r in reversed(history)]
            cp, cf, p2, f2 = [], [], 0, 0
            for v in verd:
                if v == "PASS": p2 += 1
                else:           f2 += 1
                cp.append(p2); cf.append(f2)

            fig_trend = go.Figure()
            fig_trend.add_trace(go.Scatter(
                x=times, y=cp, mode="lines+markers", name="Cumulative PASS",
                line=dict(color="#00d084", width=2),
                marker=dict(size=6, color="#00d084"),
                fill="tozeroy", fillcolor="rgba(0,208,132,0.08)",
            ))
            fig_trend.add_trace(go.Scatter(
                x=times, y=cf, mode="lines+markers", name="Cumulative FAIL",
                line=dict(color="#ff4466", width=2),
                marker=dict(size=6, color="#ff4466"),
                fill="tozeroy", fillcolor="rgba(255,68,102,0.08)",
            ))
            fig_trend.update_layout(
                title=dict(text="Inspection Trend — This Session", font=dict(size=15, family="Syne")),
                xaxis=dict(gridcolor="#252933"),
                yaxis=dict(gridcolor="#252933", title="Count"),
                legend=dict(orientation="h", y=1.1, bgcolor="rgba(0,0,0,0)"),
                height=260, **dark_layout)
            st.plotly_chart(fig_trend, use_container_width=True)

        st.markdown("---")

        # Filterable table
        st.markdown("#### 🗂️ All Inspections")
        fc1, fc2 = st.columns(2)
        dv = fc1.selectbox("Verdict", ["All","PASS","FAIL"], key="dash_v")
        ds = fc2.selectbox("SKU", ["All"]+[s for s in SKU_OPTIONS if any(r.get("sku")==s for r in history)], key="dash_s")

        tbl = history
        if dv != "All": tbl = [r for r in tbl if r["verdict"] == dv]
        if ds != "All": tbl = [r for r in tbl if r.get("sku") == ds]

        rows = []
        for rec in tbl:
            fails = [k.upper() for k in ["ocr","barcode","dimension","alignment","artifact"]
                     if k in rec["results"] and not rec["results"][k]["passed"]]
            rows.append({
                "Timestamp":     rec["timestamp"][:19].replace("T"," "),
                "Product Code":  rec.get("product_code","—"),
                "SKU":           rec.get("sku","—"),
                "Variant":       rec.get("variant","—"),
                "Verdict":       rec["verdict"],
                "Failed Checks": ", ".join(fails) if fails else "—",
            })
        if rows:
            st.dataframe(rows, use_container_width=True, height=300)
            buf = io.StringIO()
            wr  = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
            wr.writeheader(); wr.writerows(rows)
            st.download_button("⬇️ Export Table CSV", buf.getvalue(),
                                "LVS_dashboard.csv", "text/csv")

        st.markdown("---")
        st.markdown("#### 📜 Session Log")
        all_log = []
        for rec in reversed(history):
            for e in rec.get("log", []):
                all_log.append({"Time": e["time"],
                                 "Inspection": rec["timestamp"][:19].replace("T"," "),
                                 "Check": e["check"], "Severity": e["severity"],
                                 "Detail": e["detail"]})
        if all_log:
            st.dataframe(all_log, use_container_width=True, height=220)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 5 — BATCH PROCESSING
# ═════════════════════════════════════════════════════════════════════════════
with tab_batch:
    st.markdown("""
    <div class="lvs-card" style="padding:20px 24px;margin-bottom:20px">
      <h4 style="margin:0 0 6px">⚡ Batch Processing</h4>
      <p style="color:var(--muted);font-size:13px;margin:0">
        Upload one reference artwork and multiple scanned labels — all checks run in sequence.
        Results feed directly into the Dashboard and Inspection History.
      </p>
    </div>""", unsafe_allow_html=True)

    ba, bs = st.columns(2, gap="large")
    with ba:
        batch_art_file = st.file_uploader("Reference Artwork",
            type=["jpg","jpeg","png","tiff","tif","bmp"], key="batch_art")
        if batch_art_file:
            st.image(load_image(batch_art_file), caption="Reference", use_container_width=True)
            batch_art_file.seek(0)

    with bs:
        batch_scan_files = st.file_uploader("Scanned Labels (select multiple)",
            type=["jpg","jpeg","png","tiff","tif","bmp"],
            accept_multiple_files=True, key="batch_scans")
        if batch_scan_files:
            st.markdown(f"""
            <div class="lvs-card pass" style="text-align:center;padding:20px">
              <div style="font-size:28px;margin-bottom:6px">📁</div>
              <strong>{len(batch_scan_files)} file(s) ready</strong>
            </div>""", unsafe_allow_html=True)

    with st.expander("📝 Batch Metadata (applied to all)", expanded=False):
        bm1, bm2, bm3 = st.columns(3)
        b_pc  = bm1.text_input("Product Code", key="b_pc")
        b_sku = bm2.selectbox("SKU (ml)", ["— select —"]+SKU_OPTIONS, key="b_sku")
        b_var = bm3.text_input("Variant", key="b_var")

    batch_dis = not (batch_art_file and batch_scan_files)
    if st.button("▶  Run Batch Verification", type="primary",
                 disabled=batch_dis, use_container_width=True):

        batch_art_file.seek(0)
        art_pil = load_image(batch_art_file)
        art_cv  = preprocess_image(art_pil)

        prog = st.progress(0.0)
        status_box = st.empty()
        batch_res  = []

        for idx, sf in enumerate(batch_scan_files):
            frac = (idx + 1) / len(batch_scan_files)
            prog.progress(frac, text=f"Verifying {sf.name}  ({idx+1}/{len(batch_scan_files)})")
            status_box.markdown(f"""
            <div class="log-entry">
              <span style="color:var(--accent)">⟳</span>
              <span class="log-check">{sf.name}</span>
              <span class="log-detail">Running all checks…</span>
            </div>""", unsafe_allow_html=True)

            scan_pil = load_image(sf)
            scan_cv  = preprocess_image(scan_pil)
            results  = {}; log_entries = []; ts = datetime.datetime.now().strftime("%H:%M:%S")

            if enable_ocr:      r=run_ocr_check(scan_cv,CONFIG);      results["ocr"]=r;      log_entries.append({"time":ts,"check":"OCR","severity":"PASS" if r["passed"] else "FAIL","detail":r["detail"]})
            if enable_barcode:  r=run_barcode_check(scan_cv,CONFIG);   results["barcode"]=r;  log_entries.append({"time":ts,"check":"Barcode","severity":"PASS" if r["passed"] else "FAIL","detail":r["detail"]})
            if enable_dim:      r=run_dimension_check(scan_cv,art_cv,CONFIG); results["dimension"]=r; log_entries.append({"time":ts,"check":"Dim","severity":"PASS" if r["passed"] else "FAIL","detail":r["detail"]})
            if enable_align:    r=run_alignment_check(scan_cv,art_cv,CONFIG); results["alignment"]=r; log_entries.append({"time":ts,"check":"Align","severity":"PASS" if r["passed"] else "WARN","detail":r["detail"]})
            if enable_artifact: r=run_artifact_check(scan_cv,art_cv,CONFIG);  results["artifact"]=r;  log_entries.append({"time":ts,"check":"Artifact","severity":"PASS" if r["passed"] else "FAIL","detail":r["detail"]})

            overall = all(results[k]["passed"] for k in ["ocr","barcode","dimension","alignment","artifact"] if k in results)
            rec = {
                "timestamp":    datetime.datetime.now().isoformat(),
                "product_code": b_pc or "—",
                "sku":          b_sku if b_sku != "— select —" else "—",
                "variant":      b_var or "—",
                "artwork":      batch_art_file.name,
                "scan":         sf.name,
                "verdict":      "PASS" if overall else "FAIL",
                "results":      _clean_results(results), "log": log_entries,
            }
            st.session_state.history.insert(0, rec)
            st.session_state.total += 1
            if overall: st.session_state.passed += 1
            else:       st.session_state.failed += 1
            batch_res.append(rec)
            save_report(rec, CONFIG)

        prog.empty(); status_box.empty()
        bp = sum(1 for r in batch_res if r["verdict"]=="PASS")
        bf = len(batch_res) - bp
        st.markdown(f"""
        <div class="verdict-pass" style="margin-bottom:20px">
          <h2>Batch Complete</h2>
          <p>{len(batch_res)} labels processed &nbsp;·&nbsp;
             <span style="color:var(--pass)">{bp} passed</span> &nbsp;/&nbsp;
             <span style="color:var(--fail)">{bf} failed</span>
          </p>
        </div>""", unsafe_allow_html=True)

        rows = []
        for rec in batch_res:
            fails = [k.upper() for k in ["ocr","barcode","dimension","alignment","artifact"]
                     if k in rec["results"] and not rec["results"][k]["passed"]]
            rows.append({"File": rec["scan"], "Verdict": rec["verdict"],
                         "Failed": ", ".join(fails) if fails else "—"})
        st.dataframe(rows, use_container_width=True)

        buf = io.StringIO()
        wr = csv.DictWriter(buf, fieldnames=["File","Verdict","Failed"])
        wr.writeheader(); wr.writerows(rows)
        st.download_button("⬇️ Download Batch CSV", buf.getvalue(),
                            "LVS_batch.csv", "text/csv")

    elif batch_dis:
        st.markdown("""
        <div class="lvs-card" style="text-align:center;padding:40px;border-style:dashed">
          <div style="font-size:36px;margin-bottom:10px">⬆️</div>
          <p style="color:var(--muted);margin:0">Select an artwork and at least one scan to begin.</p>
        </div>""", unsafe_allow_html=True)
