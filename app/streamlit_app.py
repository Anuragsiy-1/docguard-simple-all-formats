"""DocGuard local service: issue normal files; keep security evidence private."""
from __future__ import annotations

import base64
import html
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

# Streamlit Cloud runs this entry file from app/, while the DocGuard package
# lives at the repository root. Keep imports deterministic locally and in cloud.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from app.auth import current_user_profile, require_authentication
from app.creator_components import (creator_css, creator_view_requested,
                                    render_creator_dashboard, render_creator_strip,
                                    render_how_it_works_strip,
                                    render_workflow_dashboard, workflow_view_requested)

MAX_UPLOAD_MB = 20
SUPPORTED = ["pdf", "docx", "png", "jpg", "jpeg"]
SERVICE_DATA_DIR = Path(os.getenv("DOCGUARD_SERVICE_DATA_DIR", "service_data"))
KEYS_DIR = Path(os.getenv("DOCGUARD_KEYS_DIR", "keys"))

st.set_page_config(page_title="DocGuard", page_icon="🛡️", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Manrope',sans-serif;}
[data-testid="stAppViewContainer"] {background:radial-gradient(circle at 8% 4%,rgba(45,212,191,.10),transparent 36%),radial-gradient(circle at 92% 6%,rgba(129,140,248,.11),transparent 38%),radial-gradient(circle at 82% 88%,rgba(251,113,133,.08),transparent 36%),linear-gradient(180deg,#f8fbfd 0%,#f5f8fc 52%,#f8fafc 100%);}
.block-container {max-width:1180px; padding-top:1.35rem; padding-bottom:3rem;}
header[data-testid="stHeader"] {background:rgba(0,0,0,0);}
.hero {padding:2.55rem 2.7rem; border-radius:26px; background:radial-gradient(circle at 88% 12%,rgba(45,212,191,.36) 0,rgba(45,212,191,0) 36%),radial-gradient(circle at 12% 92%,rgba(129,140,248,.34) 0,rgba(129,140,248,0) 38%),radial-gradient(circle at 72% 95%,rgba(244,63,94,.20) 0,rgba(244,63,94,0) 34%),linear-gradient(128deg,#0a192f 0%,#0f304f 52%,#1c2c5b 100%); color:white; margin-bottom:1.25rem; box-shadow:0 22px 46px rgba(10,25,47,.20); border:1px solid rgba(255,255,255,.10);}
.hero h1 {margin:0; color:#fff; font-size:2.68rem; letter-spacing:-1.6px; font-weight:800;}.hero p {max-width:650px;margin:.6rem 0 0;color:#dbeafe;font-size:1rem;line-height:1.68;}
.eyebrow {font-family:'DM Mono',monospace;letter-spacing:.09em;text-transform:uppercase;font-size:.72rem;color:#7dd3fc;font-weight:500;margin-bottom:.7rem;}
.status-row {display:flex;gap:.55rem;flex-wrap:wrap;margin-top:1.35rem;}.pill {padding:.36rem .72rem;border-radius:999px;background:rgba(255,255,255,.11);border:1px solid rgba(165,243,252,.28);font-size:.75rem;color:#ecfeff;backdrop-filter:blur(6px);}
.product-bar{display:flex;justify-content:space-between;align-items:center;margin:0 0 1rem;padding:.3rem .1rem;color:#61798b}.platform-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.8rem;margin:1.05rem 0 1.3rem}.platform-card{padding:1rem 1.1rem;border:1px solid #dce8ed;border-radius:15px;background:linear-gradient(150deg,#fff,#f7fbfc)}.platform-card b{display:block;color:#0b2e4b;font-size:.96rem;margin:.4rem 0}.platform-card p{margin:0;color:#62788a;font-size:.82rem;line-height:1.45}.platform-icon{font-family:'DM Mono',monospace;color:#0b8991;font-weight:700;font-size:.75rem;letter-spacing:.06em}.signal-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.65rem;margin-top:1.25rem}.signal{border-left:2.5px solid #5eead4;padding-left:.75rem}.signal:nth-child(2){border-left-color:#a5b4fc}.signal:nth-child(3){border-left-color:#fda4af}.signal b{display:block;font-size:.96rem;color:#f8fafc}.signal span{display:block;font-size:.74rem;color:#cbd5e1;margin-top:.2rem}@media(max-width:700px){.hero{padding:1.65rem 1.3rem}.hero h1{font-size:2.1rem}.platform-grid{grid-template-columns:1fr}.signal-grid{grid-template-columns:1fr}.product-meta{display:none}}
.help {background:linear-gradient(105deg,rgba(240,253,250,.95),rgba(238,242,255,.92) 55%,rgba(255,241,242,.88));padding:1.05rem 1.25rem;border-radius:15px;border:1px solid #d7e4ef;color:#1e3a52;line-height:1.58;box-shadow:0 6px 18px rgba(15,23,42,.035);}
.module-kicker {font-family:'DM Mono',monospace; font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:#0f766e;font-weight:600;margin-bottom:.35rem;}
.analysis-banner {padding:1.75rem 1.95rem;border-radius:22px;background:radial-gradient(circle at 92% 15%,rgba(244,63,94,.12),transparent 40%),radial-gradient(circle at 10% 85%,rgba(99,102,241,.10),transparent 42%),linear-gradient(120deg,#f8fafc,#eef2ff 52%,#fff1f2);border:1px solid #e2e8f0;margin:.7rem 0 1.2rem;box-shadow:0 10px 26px rgba(15,23,42,.04);}.analysis-banner h2{margin:0;color:#0f172a;font-size:1.7rem;letter-spacing:-.5px;}.analysis-banner p{margin:.48rem 0 0;max-width:760px;color:#475569;line-height:1.6;}
/* Lock light color scheme across desktop and mobile browsers (prevents Android/iOS dark mode inversion) */
:root, html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stApp"] {color-scheme:light !important;forced-color-adjust:none !important;}
[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stVerticalBlockBorderWrapper"] {border:1px solid #c8dce6 !important;border-radius:20px;box-shadow:0 10px 28px rgba(15,23,42,.07);background:#ffffff !important;background-image:linear-gradient(160deg,#ffffff 0%,#f7fbfd 100%) !important;transition:box-shadow .2s ease,border-color .2s ease;color:#163f57 !important;}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {border-color:#b8d5e0 !important;box-shadow:0 14px 34px rgba(13,127,136,.08);}
div[data-testid="stVerticalBlockBorderWrapper"] h1,
div[data-testid="stVerticalBlockBorderWrapper"] h2,
div[data-testid="stVerticalBlockBorderWrapper"] h3,
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stHeading"] *,
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stHeadingWithActionElements"] *,
div[data-testid="stVerticalBlockBorderWrapper"] .stSubheader * {color:#082f49 !important;-webkit-text-fill-color:#082f49 !important;opacity:1 !important;text-shadow:none !important;}
div[data-testid="stVerticalBlockBorderWrapper"] p,
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"],
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"] p,
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"] li,
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"] span {color:#163f57 !important;-webkit-text-fill-color:#163f57 !important;opacity:1 !important;text-shadow:none !important;}
div[data-testid="stVerticalBlockBorderWrapper"] .module-kicker {color:#0f766e !important;-webkit-text-fill-color:#0f766e !important;}
div[data-testid="stVerticalBlockBorderWrapper"] label,
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stWidgetLabel"],
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stWidgetLabel"] p,
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stWidgetLabel"] * {color:#12384f !important;-webkit-text-fill-color:#12384f !important;font-weight:700 !important;opacity:1 !important;}
div[data-testid="stVerticalBlockBorderWrapper"] small {color:#36566b !important;-webkit-text-fill-color:#36566b !important;opacity:1 !important;}
div[data-testid="stFileUploader"],
[data-testid="stFileUploader"] {border:1.5px dashed #5c9fab !important;border-radius:14px;padding:.35rem;background:#f4fbfd !important;color:#102f43 !important;color-scheme:light !important;}
div[data-testid="stFileUploader"] [data-testid="stFileUploaderDropzone"],
[data-testid="stFileUploaderDropzone"],
div[data-testid="stFileUploader"] section {background:#e8f6fa !important;border:1px solid #6babb5 !important;color:#12384f !important;}
div[data-testid="stFileUploader"] [data-testid="stFileUploaderDropzone"] *,
[data-testid="stFileUploaderDropzone"] *,
[data-testid="stFileUploaderDropzoneInstructions"] *,
div[data-testid="stFileUploader"] section * {color:#12384f !important;-webkit-text-fill-color:#12384f !important;opacity:1 !important;}
div[data-testid="stFileUploader"] [data-testid="stFileUploaderDropzone"] svg,
[data-testid="stFileUploaderDropzone"] svg {fill:#075c67 !important;color:#075c67 !important;}
div[data-testid="stFileUploader"] button,
[data-testid="stFileUploaderDropzone"] button,
[data-testid="stFileUploader"] button[data-testid="stBaseButton-secondary"] {background:#ffffff !important;border:1.5px solid #4f98a5 !important;box-shadow:none !important;color:#075c67 !important;-webkit-text-fill-color:#075c67 !important;}
div[data-testid="stFileUploader"] button *,
[data-testid="stFileUploaderDropzone"] button * {color:#075c67 !important;-webkit-text-fill-color:#075c67 !important;font-weight:800 !important;opacity:1 !important;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {color:#3d5668 !important;-webkit-text-fill-color:#3d5668 !important;}
@media (max-width:768px){
  :root, html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {color-scheme:light !important;forced-color-adjust:none !important;}
  div[data-testid="stVerticalBlockBorderWrapper"] {background:#ffffff !important;border-color:#94b9c7 !important;}
  div[data-testid="stFileUploader"] [data-testid="stFileUploaderDropzone"],
  [data-testid="stFileUploaderDropzone"],
  div[data-testid="stFileUploader"] section {background:#e8f6fa !important;border-color:#4f98a5 !important;}
  div[data-testid="stFileUploader"] button,
  [data-testid="stFileUploaderDropzone"] button {background:#ffffff !important;border:1.5px solid #3c8694 !important;}
}
div.stButton>button,div.stDownloadButton>button {border-radius:12px;font-weight:700;min-height:2.8rem;transition:transform .16s ease,box-shadow .16s ease;}
div.stButton>button[kind="primary"],div.stDownloadButton>button[kind="primary"] {background:linear-gradient(110deg,#0f766e 0%,#0e7490 52%,#4338ca 100%);border:0;box-shadow:0 8px 20px rgba(14,116,144,.22);color:#ffffff !important;-webkit-text-fill-color:#ffffff !important;}
div.stButton>button[kind="primary"]:hover,div.stDownloadButton>button[kind="primary"]:hover {transform:translateY(-1px);box-shadow:0 12px 24px rgba(67,56,202,.26);}
.small {color:#3d5668;font-size:.82rem;}.stDivider{margin:2.6rem 0 1.4rem;}
</style>""", unsafe_allow_html=True)
st.markdown(creator_css(), unsafe_allow_html=True)
require_authentication()

if creator_view_requested():
    render_creator_dashboard()
    st.stop()
if workflow_view_requested():
    render_workflow_dashboard()
    st.stop()

# The Creator and How-it-works routes above are intentionally independent of
# the AI/document stack. Avoid importing PyTorch, OpenCV, and the SQLite
# registry when the visitor only opens a static project-information page.
import fitz
from PIL import Image, ImageDraw, ImageFont

from docguard.detect import detect_image
from docguard.explain import explain_regions, probability_overlay
from docguard.policy import decide
from docguard.registry import (ServiceRegistry, compare_visual_reference, document_id_from_file,
                               embed_docx_document_id, stamp_image_document_id)
from docguard.seal import keygen, seal_file, seal_pdf, verify_file
from docguard.verification_report import build_verification_pdf
from docguard.web_evidence import public_web_lookup
from app.profile_components import attach_document_owner, render_profile_dashboard

REGISTRY = ServiceRegistry(SERVICE_DATA_DIR / "docguard_registry.sqlite")
CURRENT_USER = current_user_profile()


def render_application_navigation(active: str = "home") -> None:
    """Render navigation locally so deployment remains independent of optional UI modules."""
    forensics = ("<a class='dg-nav-primary' href='?view=analyze' target='_self'>AI Forensics →</a>"
                 if active != "analyze"
                 else "<a class='dg-nav-primary' href='?view=home' target='_self'>← Seal &amp; Verify</a>")
    st.markdown("""<style>
    .dg-top-nav{display:flex;align-items:center;justify-content:space-between;gap:1rem;margin:.15rem 0 1.15rem;padding:.66rem .8rem .66rem 1rem;border:1px solid rgba(14,102,126,.16);border-radius:16px;background:rgba(255,255,255,.65);box-shadow:0 8px 24px rgba(8,41,65,.05);backdrop-filter:blur(14px)}.dg-brand{display:inline-flex;align-items:center;gap:.5rem;color:#092c4a;text-decoration:none;font-weight:800;font-size:1rem}.dg-logo{display:grid;place-items:center;width:27px;height:27px;border-radius:8px;background:linear-gradient(135deg,#0c7582,#0d466a);color:#fff;font:700 .63rem 'DM Mono',monospace}.dg-nav-actions{display:flex;align-items:center;gap:.8rem}.dg-nav-primary{padding:.48rem .78rem;border:1px solid rgba(13,123,133,.28);border-radius:10px;background:linear-gradient(120deg,#0b6d7a,#0c8790);color:#fff!important;text-decoration:none;font-size:.78rem;font-weight:800;box-shadow:0 5px 13px rgba(10,105,120,.16)}.dg-nav-primary:hover{filter:brightness(1.08);transform:translateY(-1px)}.dg-nav-link{color:#176878!important;text-decoration:none;font-size:.78rem;font-weight:800}.dg-nav-link:hover{text-decoration:underline;text-underline-offset:4px}.dg-avatar-link{display:grid;place-items:center;width:38px;height:38px;border-radius:50%;overflow:hidden;background:linear-gradient(135deg,#0f766e,#4338ca);border:2px solid #fff;box-shadow:0 3px 10px rgba(9,44,74,.22);color:#fff!important;text-decoration:none!important;font-weight:800;font-size:.92rem;flex-shrink:0;transition:transform .18s ease,box-shadow .18s ease}.dg-avatar-link:hover,.dg-avatar-link:focus-visible{transform:scale(1.08);box-shadow:0 5px 16px rgba(9,44,74,.30);outline:2px solid #0d7f88;outline-offset:2px}.dg-avatar-link img{width:100%;height:100%;object-fit:cover}@media(max-width:620px){.dg-top-nav{align-items:flex-start;flex-direction:column}.dg-nav-actions{width:100%;justify-content:space-between}}
    </style>""", unsafe_allow_html=True)
    profile = REGISTRY.get_profile(CURRENT_USER["id"]) if hasattr(REGISTRY, "get_profile") else None
    avatar = html.escape((profile or {}).get("display_name") or CURRENT_USER["name"])[0:1].upper()
    if profile and profile.get("photo"):
        photo_type = html.escape(profile.get("photo_mime") or "image/png")
        encoded = base64.b64encode(profile["photo"]).decode("ascii")
        avatar = f"<img src='data:{photo_type};base64,{encoded}' alt='Open profile'>"
    st.markdown(
        f"<nav class='dg-top-nav' aria-label='DocGuard navigation'><a class='dg-brand' href='?view=home' target='_self'><span class='dg-logo'>DG</span>AI-Powered Document Forgery and Tampering Detection System</a><div class='dg-nav-actions'>{forensics}<a class='dg-nav-link' href='?view=creators' target='_self'>Creators</a><a class='dg-nav-link' href='?view=how-it-works' target='_self'>How it works</a><a class='dg-avatar-link' href='?view=profile' target='_self' aria-label='Open your profile' title='Open your profile'>{avatar}</a></div></nav>",
        unsafe_allow_html=True,
    )


def temporary_path(suffix: str) -> Path:
    handle, filename = tempfile.mkstemp(suffix=suffix); os.close(handle); return Path(filename)


def save_upload(upload: object, suffix: str | None = None) -> Path:
    filename = getattr(upload, "name", "upload.bin")
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in SUPPORTED:
        raise ValueError("Unsupported file type. Choose PDF, DOCX, PNG, JPG, or JPEG.")
    if too_large(upload):
        raise ValueError(f"Choose a file smaller than {MAX_UPLOAD_MB} MB.")
    output = temporary_path(suffix or Path(filename).suffix)
    output.write_bytes(upload.getvalue())
    return output


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ensure_keys() -> None:
    if not (KEYS_DIR / "issuer_private.pem").exists():
        keygen(KEYS_DIR)


def docx_preview(path: Path) -> Path:
    """Basic DOCX preview for visual comparison; original DOCX is never replaced by it."""
    with zipfile.ZipFile(path) as document_zip:
        xml = ET.fromstring(document_zip.read("word/document.xml"))
    text = "\n".join(node.text or "" for node in xml.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
    preview = Image.new("RGB", (1000, 1400), "white"); draw = ImageDraw.Draw(preview); font = ImageFont.load_default(); y = 60
    for paragraph in text.splitlines() or [text]:
        while len(paragraph) > 88:
            cut = paragraph.rfind(" ", 0, 88); cut = cut if cut > 0 else 88
            draw.text((60, y), paragraph[:cut], fill="black", font=font); y += 16; paragraph = paragraph[cut:].lstrip()
        draw.text((60, y), paragraph, fill="black", font=font); y += 16
        if y > 1340: break
    output = temporary_path(".png"); preview.save(output); return output


def page_image(path: Path) -> tuple[Path, str | None]:
    suffix = path.suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg"}: return path, None
    if suffix == ".pdf":
        document = fitz.open(path); pixmap = document[0].get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
        output = temporary_path(".png"); pixmap.save(str(output)); document.close()
        return output, "The first PDF page was used for visual comparison."
    if suffix == ".docx":
        return docx_preview(path), "DOCX text was rendered into a basic preview; fine formatting comparison is limited in this prototype."
    raise ValueError("Unsupported document type")


def too_large(upload: object) -> bool:
    return bool(upload and getattr(upload, "size", 0) > MAX_UPLOAD_MB * 1024 * 1024)


def extract_public_text(path: Path) -> str:
    """Extract a short text candidate for an explicitly approved public lookup."""
    if path.suffix.lower() == ".pdf":
        document = fitz.open(path)
        text = "\n".join(page.get_text() for page in document[:2]); document.close(); return text
    if path.suffix.lower() == ".docx":
        with zipfile.ZipFile(path) as archive:
            root = ET.fromstring(archive.read("word/document.xml"))
        return " ".join(node.text or "" for node in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
    try:
        import pytesseract
        return pytesseract.image_to_string(str(path))
    except Exception:
        return ""


def ai_assessment(region_count: int, maximum_probability: float) -> tuple[str, str]:
    """Give an appropriately cautious human-readable AI-only assessment."""
    if region_count:
        return "AI assessment: requires review", "The detector found compact suspicious region(s). Inspect the heatmap and the original document."
    if maximum_probability < .65:
        return "AI assessment: reasonably consistent", "The detector found no compact suspicious region at its calibrated threshold. This is not proof of authenticity."
    return "AI assessment: uncertain - review recommended", "The model saw elevated pixels, but no reliable compact region. Check the document manually."


def issue_normal_file(upload: object) -> dict[str, object]:
    """Return a normal sealed document; private evidence stays in the registry."""
    import uuid
    ensure_keys(); source = save_upload(upload); original_name = getattr(upload, "name", source.name); doc_id = str(uuid.uuid4())
    suffix = source.suffix.lower()
    if suffix == ".pdf":
        issued = seal_pdf(source, key_path=KEYS_DIR / "issuer_private.pem", cert_path=KEYS_DIR / "issuer_cert.pem", doc_id=doc_id)
        download_name = f"{Path(original_name).stem}.sealed.pdf"
    elif suffix == ".docx":
        issued = embed_docx_document_id(source, doc_id)
        seal_file(issued, key_path=KEYS_DIR / "issuer_private.pem", cert_path=KEYS_DIR / "issuer_cert.pem", doc_id=doc_id)
        download_name = f"{Path(original_name).stem}.sealed.docx"
    else:
        # Images remain visually unchanged: exact-byte verification uses the
        # signed registry hash rather than putting a visible QR watermark on
        # the picture.
        issued = source
        seal_file(issued, key_path=KEYS_DIR / "issuer_private.pem", cert_path=KEYS_DIR / "issuer_cert.pem", doc_id=doc_id)
        download_name = f"{Path(original_name).stem}.sealed{source.suffix}"
    manifest = json.loads(Path(f"{issued}.seal.json").read_text())
    visual_path, note = page_image(issued)
    try:
        REGISTRY.register(manifest, original_name, visual_path.read_bytes(), CURRENT_USER["id"], CURRENT_USER["name"])
    except TypeError:
        # Compatibility with a previous ServiceRegistry class held during a
        # Streamlit Cloud hot reload. Owner metadata is attached directly.
        REGISTRY.register(manifest, original_name, visual_path.read_bytes())
        attach_document_owner(REGISTRY, manifest["doc_id"], CURRENT_USER["id"], CURRENT_USER["name"])
    REGISTRY.log_event("SEALED", manifest["doc_id"], original_name, "ISSUED", f"Issued normal {issued.suffix.lower()} file")
    return {"document": issued.read_bytes(), "name": download_name, "doc_id": doc_id, "note": note}


def verify_normal_file(upload: object) -> dict[str, object]:
    """Find service-side evidence by embedded ID, then by exact issued hash."""
    received = save_upload(upload)
    submitted_name = getattr(upload, "name", received.name)
    submitted_size = getattr(upload, "size", received.stat().st_size)
    submitted_sha = sha256_file(received)
    file_type = received.suffix.upper().lstrip(".") or "FILE"
    doc_id = document_id_from_file(received)
    record = REGISTRY.get(doc_id) if doc_id else None
    if record is None:
        record = REGISTRY.find_by_sha256(submitted_sha)
        if record: doc_id = record["manifest"]["doc_id"]
    if record is None:
        REGISTRY.log_event("VERIFY", doc_id, submitted_name, "UNKNOWN_DOCUMENT", "No registry record found")
        visual_bytes = None
        try:
            vp, _ = page_image(received)
            visual_bytes = vp.read_bytes()
        except Exception:
            pass
        return {
            "status": "UNKNOWN_DOCUMENT",
            "reason": "This file has no recognised DocGuard ID and does not exactly match an issued file in this service registry.",
            "submitted_name": submitted_name,
            "file_size_bytes": submitted_size,
            "file_type": file_type,
            "submitted_sha256": submitted_sha,
            "submitted_preview": visual_bytes,
        }
    Path(f"{received}.seal.json").write_text(json.dumps(record["manifest"]))
    crypto = verify_file(received)
    visual_path, note = page_image(received)
    submitted_visual = visual_path.read_bytes()
    visual = compare_visual_reference(record["visual_reference"], submitted_visual)
    detector_regions: list[dict[str, object]] = []
    try: _, _, detector_regions = detect_image(visual_path)
    except FileNotFoundError: pass
    REGISTRY.log_event("VERIFY", doc_id, submitted_name, crypto["status"], crypto["reason"])
    return {
        "status": crypto["status"],
        "reason": crypto["reason"],
        "doc_id": doc_id,
        "submitted_name": submitted_name,
        "original_name": record.get("original_name") or record["manifest"].get("original_name"),
        "file_size_bytes": submitted_size,
        "file_type": file_type,
        "submitted_sha256": submitted_sha,
        "issued_sha256": record["manifest"].get("sha256"),
        "decision": decide(crypto["status"], bool(detector_regions) or not visual.get("matches_reference", False), "high"),
        "visual": visual,
        "detector_regions": detector_regions,
        "visual_note": note,
        "seconds": crypto["seconds"],
        "submitted_preview": submitted_visual,
        "reference_preview": record.get("visual_reference"),
    }


def render_analyze_page() -> None:
    """Dedicated third section: AI Forensics & Unverified Document Investigation."""
    render_application_navigation(active="analyze")
    st.markdown(
        "<nav aria-label='Analyze navigation'><a class='creator-back' href='?view=home' target='_self'>← Back to Seal &amp; Verify</a></nav>",
        unsafe_allow_html=True,
    )
    st.markdown(
        """<div class="analysis-banner"><div class="module-kicker">Investigation workspace</div><h2>Analyze an unverified file</h2><p>For scans, screenshots, unknown documents, or files not issued by DocGuard. The detector looks for local rendering irregularities, maps areas that need attention, and helps a person decide what to check next.</p></div>""",
        unsafe_allow_html=True,
    )
    review_left, review_right = st.columns([3, 2], gap="large")
    with review_left:
        with st.container(border=True):
            st.markdown("<div class='module-kicker'>AI and document forensics</div>", unsafe_allow_html=True)
            review_upload = st.file_uploader("Choose an unverified PDF, Word document, or image", type=SUPPORTED, key="review_upload")
            risk = st.radio("Document sensitivity", ["low", "high"], horizontal=True, help="High sensitivity keeps the result conservative and directs clean files to human review.")
            if too_large(review_upload):
                st.error(f"Choose a file smaller than {MAX_UPLOAD_MB} MB.")
            elif review_upload and st.button("Analyze unverified file", type="primary", use_container_width=True):
                try:
                    raw_path = save_upload(review_upload)
                    visual_path, note = page_image(raw_path)
                    probability, _, regions = detect_image(visual_path)
                    overlay = temporary_path(".png")
                    evidence = explain_regions(visual_path, regions)
                    probability_overlay(visual_path, probability, regions, overlay)
                    st.session_state["review"] = {
                        "original": visual_path.read_bytes(),
                        "overlay": overlay.read_bytes(),
                        "note": note,
                        "evidence": evidence,
                        "decision": decide("ABSENT", bool(regions), risk),
                        "name": review_upload.name,
                        "max_probability": float(probability.max()),
                        "review_regions": len(regions),
                        "public_text": extract_public_text(raw_path),
                    }
                    st.session_state.pop("web_evidence", None)
                except FileNotFoundError:
                    st.error("The trained detector is missing. Run `python -m docguard.cli all --quick` first.")
                except Exception as error:
                    st.error(f"DocGuard could not analyze this file: {error}")
    review = st.session_state.get("review")
    with review_right:
        with st.container(border=True):
            st.markdown("<div class='module-kicker'>Optional corroboration</div>", unsafe_allow_html=True)
            st.subheader("Public evidence lookup")
            st.write("Search for possible public references using a short readable text snippet. The document file itself is never uploaded to the web.")
            public_ok = st.checkbox("I understand and allow a short extracted text snippet to be searched on the public internet.", key="public_ok")
            if review and public_ok and st.button("Find possible public references", use_container_width=True):
                st.session_state["web_evidence"] = public_web_lookup(str(review.get("public_text", "")))
            web = st.session_state.get("web_evidence")
            if web:
                if not web["performed"]:
                    st.warning(web["reason"])
                else:
                    st.caption(f"Search query sent: {web['query']}")
                    if web["results"]:
                        for item in web["results"]:
                            st.markdown(f"- [{item['title']}]({item['url']})")
                    else:
                        st.info("No matching public references were found. This does not prove the document is false.")
                    st.caption("Use these links as leads for a reviewer only. A match does not prove authenticity; no match does not prove fraud.")

    if review:
        with review_left:
            if review["note"]:
                st.info(review["note"])
            before, after = st.columns(2)
            before.image(review["original"], caption="Page used for analysis", use_container_width=True)
            after.image(review["overlay"], caption="AI probability heatmap and accepted review regions", use_container_width=True)
            st.caption(f"Model maximum tamper probability: {review['max_probability']:.1%}. Accepted local review regions: {review['review_regions']}. Blue/green is lower model probability; yellow/red is higher probability. Only red boxes are regions accepted for review.")
            assessment_title, assessment_detail = ai_assessment(review["review_regions"], review["max_probability"])
            if review["review_regions"]:
                st.warning(f"{assessment_title}. {assessment_detail}")
            else:
                st.info(f"{assessment_title}. {assessment_detail}")
            if review["decision"] == "ACCEPT":
                st.success("Decision: ACCEPT at this prototype threshold.")
            else:
                st.warning("Decision: HUMAN REVIEW — inspect the evidence before accepting this document.")
            report = {
                "tool": "DocGuard synthetic research prototype",
                "input_file": review["name"],
                "decision": review["decision"],
                "evidence": review["evidence"],
                "limitation": "AI evidence supports human review; it does not prove forgery.",
            }
            st.download_button("Download review report (JSON)", json.dumps(report, indent=2), file_name="docguard-review-report.json", mime="application/json")
    render_how_it_works_strip()
    render_creator_strip()


if st.query_params.get("view") == "profile":
    render_application_navigation(active="profile")
    render_profile_dashboard(REGISTRY, CURRENT_USER)
    render_creator_strip()
    st.stop()

if st.query_params.get("view") == "analyze":
    render_analyze_page()
    st.stop()


owner_stats = REGISTRY.statistics()
render_application_navigation(active="home")

seal_panel, verify_panel = st.columns(2, gap="large")
with seal_panel:
    with st.container(border=True):
        st.markdown("<div class='module-kicker'>Issue</div>", unsafe_allow_html=True)
        st.subheader("Seal the file")
        st.write("Upload the original document. DocGuard signs it, stores verification evidence privately, and returns a normal file you can open and share.")
        seal_upload = st.file_uploader("Original PDF, Word file, or image", type=SUPPORTED, key="seal_upload")
        if too_large(seal_upload): st.error(f"Choose a file smaller than {MAX_UPLOAD_MB} MB.")
        elif seal_upload and st.button("Seal file", type="primary", use_container_width=True):
            try: st.session_state["issued"] = issue_normal_file(seal_upload)
            except Exception as error: st.error(f"DocGuard could not seal this file: {error}")
        issued = st.session_state.get("issued")
        if issued:
            st.success("Sealed file ready. Download it and open it normally.")
            st.download_button("Download sealed document", issued["document"], file_name=issued["name"], type="primary", use_container_width=True)
            st.caption("No manifest download is needed. The private registry keeps the technical evidence.")
            with st.expander("Issuer-only details"): st.code(f"Document ID: {issued['doc_id']}")

with verify_panel:
    with st.container(border=True):
        st.markdown("<div class='module-kicker'>Validate</div>", unsafe_allow_html=True)
        st.subheader("Verify the file")
        st.write("Upload a document previously sealed by DocGuard. The service finds its private record automatically - no JSON or special package is needed.")
        verify_upload = st.file_uploader("Sealed PDF, Word file, or image", type=SUPPORTED, key="verify_upload")
        if too_large(verify_upload): st.error(f"Choose a file smaller than {MAX_UPLOAD_MB} MB.")
        elif verify_upload and st.button("Verify file", type="primary", use_container_width=True):
            try: st.session_state["verification"] = verify_normal_file(verify_upload)
            except Exception as error: st.session_state["verification"] = {"status": "VERIFICATION_ERROR", "reason": str(error)}
        result = st.session_state.get("verification")
    if result:
        if result["status"] == "VALID": st.success("VALID — this is exactly the sealed document issued by this DocGuard service.")
        elif result["status"] == "INVALID": st.error("INVALID — this document has changed since it was sealed.")
        else: st.warning(f"{result['status']} — {result['reason']}")
        if "visual" in result:
            visual = result["visual"]
            if visual.get("available"):
                st.metric("Visual similarity to issued reference", f"{visual['similarity']:.1%}")
                if visual["matches_reference"]: st.info("AI visual comparison: the submitted page looks consistent with the issued page.")
                else: st.warning("AI visual comparison: this page differs from the issued reference. Inspect the evidence before trusting it.")
                if visual["regions"]: st.json({"different_regions": visual["regions"]})
            else: st.info(visual["reason"])
            if result.get("detector_regions"): st.warning("The tamper detector also found region(s) for human review.")
        certificate = build_verification_pdf(result, result.get("submitted_name") or getattr(verify_upload, "name", "submitted-file"))
        st.download_button("Download verification certificate (PDF)", certificate,
                           file_name="docguard-verification-certificate.pdf", mime="application/pdf",
                           type="primary", use_container_width=True)
        st.caption("This certificate includes document metadata, SHA-256 verification status (hashes kept private), side-by-side page previews, and all verification checks.")
        with st.expander("Technical details"):
            hidden = {"submitted_preview", "reference_preview", "submitted_sha256", "issued_sha256"}
            safe_details = {k: v for k, v in result.items() if k not in hidden}
            if result.get("submitted_sha256") and result.get("issued_sha256"):
                safe_details["sha_verification"] = (
                    "SHA issued and your file SHA matches well."
                    if result["submitted_sha256"] == result["issued_sha256"]
                    else "SHA issued does not match your file SHA."
                )
            st.json(safe_details)

st.markdown(f"""<div class="hero"><div class="eyebrow">Document Integrity Platform</div><h1>Trust the document.<br/>Inspect the evidence.</h1><p>DocGuard seals original documents with cryptographic evidence, validates issued files through a private registry, and investigates unknown documents with explainable AI signals.</p><div class="status-row"><span class="pill">● Service registry online</span><span class="pill">ECDSA P-256 sealing</span><span class="pill">Private SQLite registry</span><span class="pill">Explainable AI forensics</span></div><div class="signal-grid"><div class="signal"><b>{owner_stats['documents']}</b><span>issued documents</span></div><div class="signal"><b>{owner_stats['audit_events']}</b><span>audit events</span></div><div class="signal"><b>3 layers</b><span>crypto · registry · AI</span></div></div></div>""", unsafe_allow_html=True)
st.markdown("""<div class="help"><b>Need deeper inspection?</b> Use <b>AI Forensics →</b> in the top bar for scans, screenshots, and documents not issued by DocGuard. It provides explainable review signals, not a final fraud decision.</div>""", unsafe_allow_html=True)
st.caption("Supported: PDF, Word (.docx), PNG, JPG, JPEG (up to 20 MB). Your document stays local unless you explicitly enable optional public-reference lookup in AI Forensics.")
st.markdown("<p class='small'>Prototype storage: <code>service_data/docguard_registry.sqlite</code>. Back up this service database; it holds the private records used to verify issued files.</p>", unsafe_allow_html=True)
render_how_it_works_strip()
render_creator_strip()
