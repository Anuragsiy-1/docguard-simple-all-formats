"""Owner dashboard for the local DocGuard prototype.

Start locally with: python -m streamlit run app/owner_dashboard.py
Set DOCGUARD_OWNER_PASSWORD before deployment to protect the view.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys

# Keep the repository-root DocGuard package importable on Streamlit Cloud.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
import streamlit as st

from docguard.registry import ServiceRegistry
from app.auth import render_account_controls, require_authentication
from app.creator_components import (creator_css, creator_view_requested,
                                    render_creator_dashboard, render_creator_strip,
                                    render_how_it_works_strip, render_workflow_dashboard,
                                    workflow_view_requested)

SERVICE_DATA_DIR = Path(os.getenv("DOCGUARD_SERVICE_DATA_DIR", "service_data"))
KEYS_DIR = Path(os.getenv("DOCGUARD_KEYS_DIR", "keys"))
REGISTRY = ServiceRegistry(SERVICE_DATA_DIR / "docguard_registry.sqlite")
DATABASE_PATH = SERVICE_DATA_DIR / "docguard_registry.sqlite"
KEY_PATH = KEYS_DIR / "issuer_private.pem"
CERT_PATH = KEYS_DIR / "issuer_cert.pem"
MODEL_PATH = Path("models/best.pt")

st.set_page_config(page_title="DocGuard Owner Console", page_icon="🔐", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'Manrope',sans-serif}.block-container{max-width:1200px;padding-top:1.4rem}.hero{padding:2.2rem 2.5rem;border-radius:22px;background:linear-gradient(125deg,#10182a,#243867 62%,#187584);color:#fff;margin-bottom:1.2rem}.hero h1{margin:0;font-size:2.25rem;letter-spacing:-1px}.hero p{margin:.5rem 0 0;color:#dce9ff;max-width:700px;line-height:1.6}.eyebrow{font-family:'DM Mono',monospace;text-transform:uppercase;font-size:.72rem;letter-spacing:.08em;color:#8fe9e2;margin-bottom:.65rem}.notice{background:#fff8e5;border:1px solid #f1daa1;border-radius:12px;padding:.9rem 1rem;color:#6a4b00}.small{color:#6b7f91;font-size:.84rem}div[data-testid="stVerticalBlockBorderWrapper"]{border-color:#dce7f0;border-radius:16px;box-shadow:0 4px 16px rgba(10,37,72,.035)}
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


def format_bytes(value: int) -> str:
    if value < 1024 * 1024: return f"{value / 1024:.1f} KB"
    return f"{value / (1024 * 1024):.2f} MB"


def file_status(path: Path, label: str, sensitive: bool = False) -> dict[str, str]:
    if not path.exists(): return {"component": label, "status": "Missing", "location": str(path), "note": "Create or restore this component."}
    note = "Never share, copy, or upload this private key." if sensitive else "Available for the local DocGuard service."
    return {"component": label, "status": "Available", "location": str(path), "note": note}


expected_password = os.getenv("DOCGUARD_OWNER_PASSWORD")
if expected_password:
    supplied_password = st.sidebar.text_input("Owner password", type="password")
    if supplied_password != expected_password:
        st.sidebar.info("Enter the configured owner password to open this console.")
        st.stop()

st.markdown("""<div class="hero"><div class="eyebrow">Restricted local console</div><h1>DocGuard owner dashboard</h1><p>Monitor the private registry, issued documents, storage locations, and local audit trail. This console does not reveal signing keys or full private manifests.</p></div>""", unsafe_allow_html=True)
if not expected_password:
    st.markdown("<div class='notice'><b>Local-development mode:</b> no owner password is set. This is acceptable only when Streamlit is bound to your own computer. Before sharing or deploying this dashboard, set the <code>DOCGUARD_OWNER_PASSWORD</code> environment variable and use a real authentication system.</div>", unsafe_allow_html=True)

stats = REGISTRY.statistics()
metric_a, metric_b, metric_c, metric_d = st.columns(4)
metric_a.metric("Issued documents", stats["documents"])
metric_b.metric("Audit events", stats["audit_events"])
metric_c.metric("Registry database", format_bytes(stats["database_bytes"]))
metric_d.metric("Detector checkpoint", "Ready" if MODEL_PATH.exists() else "Missing")

st.divider()
st.subheader("Private service storage")
st.caption("These locations are on this computer. Back up the registry database and certificate, but never distribute the private signing key.")
storage = pd.DataFrame([
    file_status(DATABASE_PATH, "Registry database"),
    file_status(MODEL_PATH, "AI detector checkpoint"),
    file_status(CERT_PATH, "Issuer certificate"),
    file_status(KEY_PATH, "Issuer private key", sensitive=True),
])
st.dataframe(storage, hide_index=True, use_container_width=True)

documents_tab, audit_tab, guidance_tab = st.tabs(["Issued documents", "Audit trail", "Owner guidance"])
with documents_tab:
    st.write("Each row is one file sealed by this local DocGuard service. The dashboard shows only owner metadata; signed manifests and stored visual baselines remain private.")
    documents = REGISTRY.list_documents()
    if documents: st.dataframe(pd.DataFrame(documents), hide_index=True, use_container_width=True)
    else: st.info("No documents have been sealed yet. Use the main DocGuard app to issue your first file.")
with audit_tab:
    st.write("Audit events record attempts to seal or verify files. This is a prototype local log, not a compliance-grade tamper-proof audit system.")
    events = REGISTRY.list_events()
    if events: st.dataframe(pd.DataFrame(events), hide_index=True, use_container_width=True)
    else: st.info("No events have been recorded yet.")
with guidance_tab:
    st.markdown("""### What the owner should protect

- **Registry database**: maps DocGuard document IDs to signed records and visual references. Back it up.
- **Issuer certificate**: can be shared for public verification in a future deployed service.
- **Private key**: signs documents. Never email it, upload it, or place it in a public repository.
- **AI model checkpoint**: controls the review/detection behavior; replace it only after validating a new model.

### Prototype-to-production path

Move the SQLite registry to a protected server database, use authenticated accounts and role-based access, protect keys in a hardware-backed store or managed key vault, and create append-only audit logging with secure backups.
""")

st.markdown("<p class='small'>Owner console location: app/owner_dashboard.py. This dashboard is intentionally separate from the public review interface.</p>", unsafe_allow_html=True)
render_how_it_works_strip()
render_creator_strip()
