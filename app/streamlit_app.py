"""DocGuard local service: issue normal files; keep security evidence private."""
from __future__ import annotations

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

import fitz
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

from docguard.detect import detect_image
from docguard.explain import explain_regions, probability_overlay
from docguard.policy import decide
from docguard.registry import (ServiceRegistry, compare_visual_reference, document_id_from_file,
                               embed_docx_document_id, stamp_image_document_id)
from docguard.seal import keygen, seal_file, seal_pdf, verify_file
from docguard.verification_report import build_verification_pdf
from docguard.web_evidence import public_web_lookup
from app.auth import render_account_controls, require_authentication
from app.creator_components import (creator_css, creator_view_requested,
                                    render_creator_dashboard, render_creator_strip,
                                    render_how_it_works_strip, render_workflow_dashboard,
                                    workflow_view_requested)

MAX_UPLOAD_MB = 20
SUPPORTED = ["pdf", "docx", "png", "jpg", "jpeg"]
REGISTRY = ServiceRegistry()

st.set_page_config(page_title="DocGuard", page_icon="🛡️", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Manrope',sans-serif;}
.block-container {max-width:1180px; padding-top:1.35rem; padding-bottom:3rem;}
header[data-testid="stHeader"] {background:rgba(0,0,0,0);}
.hero {padding:2.45rem 2.65rem; border-radius:24px; background:radial-gradient(circle at 88% 10%,#19a2aa 0,rgba(25,162,170,0) 30%),linear-gradient(125deg,#071d36,#0c3656 58%,#0e5870); color:white; margin-bottom:1.2rem; box-shadow:0 18px 40px rgba(7,29,54,.18);}
.hero h1 {margin:0; color:#fff; font-size:2.65rem; letter-spacing:-1.6px; font-weight:800;}.hero p {max-width:650px;margin:.55rem 0 0;color:#d6ebf2;font-size:1rem;line-height:1.65;}
.eyebrow {font-family:'DM Mono',monospace;letter-spacing:.08em;text-transform:uppercase;font-size:.72rem;color:#8ee7df;font-weight:500;margin-bottom:.7rem;}
.status-row {display:flex;gap:.55rem;flex-wrap:wrap;margin-top:1.35rem;}.pill {padding:.36rem .65rem;border-radius:999px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);font-size:.75rem;color:#e6f9f7;}
.product-bar{display:flex;justify-content:space-between;align-items:center;margin:0 0 1rem;padding:.3rem .1rem;color:#61798b}.product-brand{font-weight:800;color:#092c4a;letter-spacing:-.3px}.product-brand span{display:inline-grid;place-items:center;background:#0d7f88;color:white;width:25px;height:25px;border-radius:7px;margin-right:.45rem;font-size:.76rem}.product-meta{font-family:'DM Mono',monospace;font-size:.7rem;text-transform:uppercase;letter-spacing:.06em}.platform-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.8rem;margin:1.05rem 0 1.3rem}.platform-card{padding:1rem 1.1rem;border:1px solid #dce8ed;border-radius:15px;background:linear-gradient(150deg,#fff,#f7fbfc)}.platform-card b{display:block;color:#0b2e4b;font-size:.96rem;margin:.4rem 0}.platform-card p{margin:0;color:#62788a;font-size:.82rem;line-height:1.45}.platform-icon{font-family:'DM Mono',monospace;color:#0b8991;font-weight:700;font-size:.75rem;letter-spacing:.06em}.signal-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.6rem;margin-top:1.1rem}.signal{border-left:2px solid #62c5bf;padding-left:.7rem}.signal b{display:block;font-size:.9rem;color:#f4ffff}.signal span{display:block;font-size:.74rem;color:#b8d9df;margin-top:.2rem}@media(max-width:700px){.hero{padding:1.65rem 1.3rem}.hero h1{font-size:2.1rem}.platform-grid{grid-template-columns:1fr}.signal-grid{grid-template-columns:1fr}.product-meta{display:none}}
.help {background:linear-gradient(100deg,#eff9f8,#f5f9fd);padding:1rem 1.2rem;border-radius:13px;border:1px solid #d9ebee;color:#25445b;line-height:1.55;}
.module-kicker {font-family:'DM Mono',monospace; font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:#16868b;font-weight:500;margin-bottom:.35rem;}
.analysis-banner {padding:1.65rem 1.85rem;border-radius:20px;background:linear-gradient(110deg,#f0f8fc,#f5fbf8);border:1px solid #d7e9ec;margin:.7rem 0 1.15rem;}.analysis-banner h2{margin:0;color:#092c4a;font-size:1.65rem;letter-spacing:-.5px;}.analysis-banner p{margin:.45rem 0 0;max-width:760px;color:#526b7c;line-height:1.55;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-color:#dce8ed;border-radius:18px;box-shadow:0 5px 18px rgba(9,44,74,.035);background:rgba(255,255,255,.72);}
div[data-testid="stFileUploader"] {border:1px dashed #a9c7ce;border-radius:12px;padding:.3rem;background:#fbfdfe;}
div.stButton>button,div.stDownloadButton>button {border-radius:10px;font-weight:700;min-height:2.75rem;}
div.stButton>button[kind="primary"],div.stDownloadButton>button[kind="primary"] {background:linear-gradient(100deg,#0c6978,#0a8790);border:0;}
.small {color:#708596;font-size:.82rem;}.stDivider{margin:2.6rem 0 1.4rem;}
</style>""", unsafe_allow_html=True)
st.markdown(creator_css(), unsafe_allow_html=True)
require_authentication()
render_account_controls()

if creator_view_requested():
    render_creator_dashboard()
    st.stop()
if workflow_view_requested():
    render_workflow_dashboard()
    st.stop()


def temporary_path(suffix: str) -> Path:
    handle, filename = tempfile.mkstemp(suffix=suffix); os.close(handle); return Path(filename)


def save_upload(upload: object, suffix: str | None = None) -> Path:
    filename = getattr(upload, "name", "upload.bin")
    output = temporary_path(suffix or Path(filename).suffix)
    output.write_bytes(upload.getvalue())
    return output


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ensure_keys() -> None:
    if not Path("keys/issuer_private.pem").exists(): keygen()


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
        issued = seal_pdf(source, doc_id=doc_id)
        download_name = f"{Path(original_name).stem}.sealed.pdf"
    elif suffix == ".docx":
        issued = embed_docx_document_id(source, doc_id)
        seal_file(issued, doc_id=doc_id)
        download_name = f"{Path(original_name).stem}.sealed.docx"
    else:
        issued = stamp_image_document_id(source, doc_id)
        seal_file(issued, doc_id=doc_id)
        download_name = f"{Path(original_name).stem}.sealed{source.suffix}"
    manifest = json.loads(Path(f"{issued}.seal.json").read_text())
    visual_path, note = page_image(issued)
    REGISTRY.register(manifest, original_name, visual_path.read_bytes())
    REGISTRY.log_event("SEALED", manifest["doc_id"], original_name, "ISSUED", f"Issued normal {issued.suffix.lower()} file")
    return {"document": issued.read_bytes(), "name": download_name, "doc_id": doc_id, "note": note}


def verify_normal_file(upload: object) -> dict[str, object]:
    """Find service-side evidence by embedded ID, then by exact issued hash."""
    received = save_upload(upload)
    doc_id = document_id_from_file(received)
    record = REGISTRY.get(doc_id) if doc_id else None
    if record is None:
        record = REGISTRY.find_by_sha256(sha256_file(received))
        if record: doc_id = record["manifest"]["doc_id"]
    if record is None:
        REGISTRY.log_event("VERIFY", doc_id, getattr(upload, "name", None), "UNKNOWN_DOCUMENT", "No registry record found")
        return {"status": "UNKNOWN_DOCUMENT", "reason": "This file has no recognised DocGuard ID and does not exactly match an issued file in this service registry."}
    Path(f"{received}.seal.json").write_text(json.dumps(record["manifest"]))
    crypto = verify_file(received)
    visual_path, note = page_image(received)
    visual = compare_visual_reference(record["visual_reference"], visual_path.read_bytes())
    detector_regions: list[dict[str, object]] = []
    try: _, _, detector_regions = detect_image(visual_path)
    except FileNotFoundError: pass
    REGISTRY.log_event("VERIFY", doc_id, getattr(upload, "name", None), crypto["status"], crypto["reason"])
    return {"status": crypto["status"], "reason": crypto["reason"], "doc_id": doc_id,
            "decision": decide(crypto["status"], bool(detector_regions) or not visual.get("matches_reference", False), "high"),
            "visual": visual, "detector_regions": detector_regions, "visual_note": note, "seconds": crypto["seconds"]}


owner_stats = REGISTRY.statistics()
st.markdown("""<div class="product-bar"><div class="product-brand"><span>DG</span>DocGuard</div><div class="product-meta">Integrity service · research prototype</div></div>""", unsafe_allow_html=True)
st.markdown(f"""<div class="hero"><div class="eyebrow">Document Integrity Platform</div><h1>Trust the document.<br/>Inspect the evidence.</h1><p>DocGuard seals original documents with cryptographic evidence, validates issued files through a private registry, and investigates unknown documents with explainable AI signals.</p><div class="status-row"><span class="pill">● Service registry online</span><span class="pill">ECDSA P-256 sealing</span><span class="pill">AI visual analysis</span><span class="pill">Human review first</span></div><div class="signal-grid"><div class="signal"><b>{owner_stats['documents']}</b><span>issued documents</span></div><div class="signal"><b>{owner_stats['audit_events']}</b><span>audit events</span></div><div class="signal"><b>3 layers</b><span>crypto · registry · AI</span></div></div></div>""", unsafe_allow_html=True)
st.markdown("""<div class="help"><b>Two ways to build trust:</b> <b>Seal + Verify</b> is for files issued by DocGuard and checks exact cryptographic integrity. <b>Analyze an unverified file</b> is for screenshots, scans, or unknown documents and gives evidence for a reviewer - never a final legal verdict.</div>""", unsafe_allow_html=True)
st.caption("Supported: PDF, Word (.docx), PNG, JPG, JPEG. Your document stays local unless you explicitly enable the optional public-reference lookup.")
st.markdown("""<div class="platform-grid"><div class="platform-card"><div class="platform-icon">01 / ISSUE</div><b>Cryptographic sealing</b><p>Every issued file receives a signed identity. Any byte-level change should break verification.</p></div><div class="platform-card"><div class="platform-icon">02 / VALIDATE</div><b>Private evidence registry</b><p>The service keeps hashes, certificates, visual references, and audit metadata out of the downloaded document.</p></div><div class="platform-card"><div class="platform-icon">03 / INVESTIGATE</div><b>Explainable AI review</b><p>For unsealed files, a calibrated detector maps suspicious local regions for a human to inspect.</p></div></div>""", unsafe_allow_html=True)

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
        if verify_upload and st.button("Verify file", type="primary", use_container_width=True):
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
        certificate = build_verification_pdf(result, getattr(verify_upload, "name", "submitted-file"))
        st.download_button("Download verification certificate (PDF)", certificate,
                           file_name="docguard-verification-certificate.pdf", mime="application/pdf",
                           type="primary", use_container_width=True)
        st.caption("This short certificate explains the cryptographic, registry, visual, and AI checks used for this result.")
        with st.expander("Technical details"): st.json(result)

st.divider()
st.markdown("""<div class="analysis-banner"><div class="module-kicker">Investigation workspace</div><h2>Analyze an unverified file</h2><p>For scans, screenshots, unknown documents, or files not issued by DocGuard. The detector looks for local rendering irregularities, maps areas that need attention, and helps a person decide what to check next.</p></div>""", unsafe_allow_html=True)
review_left, review_right = st.columns([3, 2], gap="large")
with review_left:
    with st.container(border=True):
        st.markdown("<div class='module-kicker'>AI and document forensics</div>", unsafe_allow_html=True)
        review_upload = st.file_uploader("Choose an unverified PDF, Word document, or image", type=SUPPORTED, key="review_upload")
        risk = st.radio("Document sensitivity", ["low", "high"], horizontal=True, help="High sensitivity keeps the result conservative and directs clean files to human review.")
        if too_large(review_upload): st.error(f"Choose a file smaller than {MAX_UPLOAD_MB} MB.")
        elif review_upload and st.button("Analyze unverified file", type="primary", use_container_width=True):
            try:
                raw_path = save_upload(review_upload); visual_path, note = page_image(raw_path); probability, _, regions = detect_image(visual_path)
                overlay = temporary_path(".png"); evidence = explain_regions(visual_path, regions)
                probability_overlay(visual_path, probability, regions, overlay)
                st.session_state["review"] = {"original": visual_path.read_bytes(), "overlay": overlay.read_bytes(), "note": note, "evidence": evidence, "decision": decide("ABSENT", bool(regions), risk), "name": review_upload.name,
                                              "max_probability": float(probability.max()), "review_regions": len(regions), "public_text": extract_public_text(raw_path)}
                st.session_state.pop("web_evidence", None)
            except FileNotFoundError: st.error("The trained detector is missing. Run `python -m docguard.cli all --quick` first.")
            except Exception as error: st.error(f"DocGuard could not analyze this file: {error}")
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
            if not web["performed"]: st.warning(web["reason"])
            else:
                st.caption(f"Search query sent: {web['query']}")
                if web["results"]:
                    for item in web["results"]:
                        st.markdown(f"- [{item['title']}]({item['url']})")
                else: st.info("No matching public references were found. This does not prove the document is false.")
                st.caption("Use these links as leads for a reviewer only. A match does not prove authenticity; no match does not prove fraud.")

if review:
    with review_left:
        if review["note"]: st.info(review["note"])
        before, after = st.columns(2); before.image(review["original"], caption="Page used for analysis", use_container_width=True); after.image(review["overlay"], caption="AI probability heatmap and accepted review regions", use_container_width=True)
        st.caption(f"Model maximum tamper probability: {review['max_probability']:.1%}. Accepted local review regions: {review['review_regions']}. Blue/green is lower model probability; yellow/red is higher probability. Only red boxes are regions accepted for review.")
        assessment_title, assessment_detail = ai_assessment(review["review_regions"], review["max_probability"])
        if review["review_regions"]: st.warning(f"{assessment_title}. {assessment_detail}")
        else: st.info(f"{assessment_title}. {assessment_detail}")
        if review["decision"] == "ACCEPT": st.success("Decision: ACCEPT at this prototype threshold.")
        else: st.warning("Decision: HUMAN REVIEW — inspect the evidence before accepting this document.")
        report = {"tool": "DocGuard synthetic research prototype", "input_file": review["name"], "decision": review["decision"], "evidence": review["evidence"], "limitation": "AI evidence supports human review; it does not prove forgery."}
        st.download_button("Download review report (JSON)", json.dumps(report, indent=2), file_name="docguard-review-report.json", mime="application/json")

st.markdown("<p class='small'>Prototype storage: <code>service_data/docguard_registry.sqlite</code>. Back up this service database; it holds the private records used to verify issued files.</p>", unsafe_allow_html=True)
render_how_it_works_strip()
render_creator_strip()
