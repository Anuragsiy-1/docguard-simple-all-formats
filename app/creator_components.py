"""Reusable creator navigation and profile view for DocGuard Streamlit pages."""
from __future__ import annotations

import html
import os

import streamlit as st

PRIMARY_NAME = "Anurag Yadav"
PRIMARY_ROLE = "Creator & Developer"
PRIMARY_GITHUB = "https://github.com/Anuragsiy-1"
PRIMARY_LINKEDIN = "https://www.linkedin.com/in/anurag-yadav-87755a275/"
PRIMARY_INSTAGRAM = "https://www.instagram.com/anuragsiy/"
CO_CREATOR_NAME = "Ankit Kumar"
CO_CREATOR_LINKEDIN = "https://www.linkedin.com/in/codewithankit45?utm_source=share_via&utm_content=profile&utm_medium=member_android"
CO_CREATOR_GITHUB = "https://share.google/ObMuUaC2jpodKKr8g"


def creator_css() -> str:
    """CSS intentionally aligned to the public site's navy, teal, and mono visual system."""
    return """
    <style>
    .creator-strip{margin:3.2rem -2.6rem -3rem;padding:1rem 2.65rem;background:#071d36;color:#d6ebf2;display:flex;justify-content:space-between;align-items:center;gap:1rem;font-size:.83rem}.creator-strip a{display:inline-flex;align-items:center;gap:.45rem;color:#fff;text-decoration:none;font-weight:700}.creator-strip a:hover,.creator-strip a:focus-visible{color:#8ee7df;text-decoration:underline;text-underline-offset:4px;outline:none}.creator-arrow{transition:transform .18s ease}.creator-strip a:hover .creator-arrow,.creator-strip a:focus-visible .creator-arrow{transform:translateX(4px)}
    .how-strip{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:1.1rem 1.35rem;border:1px solid #cce4e7;border-radius:16px;background:linear-gradient(105deg,#effbfa,#eef6fb);color:#173d55;text-decoration:none;margin:2.5rem 0 -2.15rem;transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}.how-strip:hover,.how-strip:focus-visible{transform:translateY(-2px);border-color:#5bbab9;box-shadow:0 12px 24px rgba(9,85,101,.10);outline:none}.how-strip .how-copy{display:block}.how-strip .how-title{display:block;color:#092c4a;font-size:1rem;font-weight:800;font-family:'Manrope',sans-serif}.how-strip .how-meta{display:block;font-family:'DM Mono',monospace;color:#0a7e87;font-size:.75rem;letter-spacing:.04em;margin-top:.18rem}.how-strip .how-arrow{font-size:1.25rem;color:#0b7f87;transition:transform .18s ease}.how-strip:hover .how-arrow,.how-strip:focus-visible .how-arrow{transform:translateX(5px)}
    .creator-back{display:inline-flex;align-items:center;gap:.45rem;color:#0b6878;text-decoration:none;font-family:'DM Mono',monospace;font-size:.76rem;text-transform:uppercase;letter-spacing:.06em;margin-bottom:1rem}.creator-back:hover,.creator-back:focus-visible{text-decoration:underline;text-underline-offset:4px}.creator-grid{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(260px,.8fr);gap:1rem;margin:1.25rem 0}.creator-card{padding:1.5rem;border:1px solid #dce8ed;border-radius:18px;background:linear-gradient(145deg,#fff,#f5fbfc);box-shadow:0 5px 18px rgba(9,44,74,.035)}.creator-card h2{color:#092c4a;margin:.2rem 0 .25rem;font-size:1.35rem;letter-spacing:-.4px}.creator-role{font-family:'DM Mono',monospace;color:#0b8991;text-transform:uppercase;letter-spacing:.07em;font-size:.72rem}.creator-card p{color:#526b7c;line-height:1.58;margin:.8rem 0}.creator-links{display:flex;flex-wrap:wrap;gap:.55rem;margin-top:1rem}.creator-links a{padding:.48rem .7rem;border:1px solid #cfe1e5;border-radius:9px;color:#0b6878;background:#fff;text-decoration:none;font-weight:700;font-size:.8rem}.creator-links a:hover,.creator-links a:focus-visible{background:#eaf8f7;border-color:#76c8c4;outline:2px solid transparent}.creator-muted{color:#708596;font-size:.84rem}.creator-note{padding:1rem 1.15rem;border-radius:13px;background:linear-gradient(100deg,#eff9f8,#f5f9fd);border:1px solid #d9ebee;color:#25445b;line-height:1.55}
    .workflow-map{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;margin:1.2rem 0}.workflow-step{position:relative;padding:1.25rem;border:1px solid #d8e8eb;border-radius:17px;background:linear-gradient(145deg,#fff,#f4fbfb);min-height:190px}.workflow-step:after{content:'→';position:absolute;right:-.78rem;top:43%;z-index:2;width:1.5rem;height:1.5rem;display:grid;place-items:center;border-radius:50%;background:#0c7b84;color:#fff;font-weight:800}.workflow-step:last-child:after{display:none}.workflow-num{font-family:'DM Mono',monospace;color:#0a8790;font-size:.72rem;letter-spacing:.07em}.workflow-step h2{font-size:1.08rem;color:#092c4a;margin:.45rem 0}.workflow-step p{color:#567080;font-size:.84rem;line-height:1.55;margin:0}.stack-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.75rem;margin:.95rem 0}.stack-item{padding:1rem;border:1px solid #dce8ed;border-radius:14px;background:#fff}.stack-item b{display:block;color:#0b2e4b;font-size:.9rem}.stack-item span{display:block;color:#637b8d;font-size:.78rem;line-height:1.45;margin-top:.35rem}.workflow-summary{margin-top:.9rem;color:#5c7485;line-height:1.6}.workflow-links{display:flex;gap:.65rem;flex-wrap:wrap;margin-top:1.1rem}.workflow-links a{color:#0a7780;font-weight:700;text-decoration:none}.workflow-links a:hover,.workflow-links a:focus-visible{text-decoration:underline;text-underline-offset:4px}
    @media(max-width:700px){.creator-strip{margin-left:-1rem;margin-right:-1rem;padding:1rem;align-items:flex-start;flex-direction:column}.creator-grid,.workflow-map,.stack-grid{grid-template-columns:1fr}.creator-card{padding:1.2rem}.workflow-step:after{content:'↓';right:auto;left:calc(50% - .75rem);top:auto;bottom:-.82rem}.how-strip{margin-bottom:-1.5rem}}
    </style>
    """


def _creator_email() -> str | None:
    """Email is not rendered as a broken mailto link when it has not been provided."""
    value = os.getenv("DOCGUARD_CREATOR_EMAIL", "").strip()
    return value if "@" in value else None


def _co_creator_name() -> str | None:
    """Allow an environment override while showing the confirmed project co-creator by default."""
    return os.getenv("DOCGUARD_CO_CREATOR_NAME", CO_CREATOR_NAME).strip() or CO_CREATOR_NAME


def render_creator_strip() -> None:
    """Render a keyboard-accessible bottom credit strip without fake collaborator details."""
    co_creator = _co_creator_name()
    credit = f"Created by {PRIMARY_NAME}" + (f" &amp; {html.escape(co_creator)}" if co_creator else "")
    st.markdown(
        f"<footer class='creator-strip' aria-label='Creator information'>"
        f"<span>{credit}</span>"
        f"<a href='?view=creators' target='_self' aria-label='Open the creator dashboard'>"
        f"Meet the creators <span class='creator-arrow' aria-hidden='true'>→</span></a></footer>",
        unsafe_allow_html=True,
    )


def render_how_it_works_strip() -> None:
    """A full-width, keyboard accessible call-to-action for the technical overview."""
    st.markdown(
        "<a class='how-strip' href='?view=how-it-works' target='_self' aria-label='Open the How DocGuard works page'>"
        "<span class='how-copy'><span class='how-title'>How DocGuard works</span><span class='how-meta'>PROCESS MAP · TECHNOLOGY STACK · TRUST FLOW</span></span>"
        "<span class='how-arrow' aria-hidden='true'>→</span></a>",
        unsafe_allow_html=True,
    )


def creator_view_requested() -> bool:
    return st.query_params.get("view") == "creators"


def workflow_view_requested() -> bool:
    return st.query_params.get("view") == "how-it-works"


def render_workflow_dashboard() -> None:
    """Show the project process mind map and the real technologies used in DocGuard."""
    st.markdown(creator_css(), unsafe_allow_html=True)
    st.markdown("<nav aria-label='How it works navigation'><a class='creator-back' href='?view=home' target='_self' aria-label='Return to the DocGuard main site'>← Back to DocGuard</a></nav>", unsafe_allow_html=True)
    st.markdown("<main><section class='hero'><div class='eyebrow'>System overview</div><h1>How DocGuard works</h1><p>One workflow joins cryptographic sealing, a private verification registry, and AI-assisted document review.</p></section>", unsafe_allow_html=True)
    st.markdown("<div class='module-kicker'>Process mind map</div><section class='workflow-map' aria-label='DocGuard process mind map'><article class='workflow-step'><div class='workflow-num'>01 / ISSUE</div><h2>Seal the original</h2><p>SHA-256 fingerprints the file. ECDSA P-256 signs its manifest. A document ID is embedded in the normal PDF, DOCX, or image output.</p></article><article class='workflow-step'><div class='workflow-num'>02 / STORE</div><h2>Keep private evidence</h2><p>SQLite stores the manifest, signature, hashes, visual baseline, and audit event. Recipients download only the sealed file.</p></article><article class='workflow-step'><div class='workflow-num'>03 / INSPECT</div><h2>Verify or analyze</h2><p>DocGuard checks the signature, hash, and baseline. The DocGuard Detector flags compact suspicious regions for human review.</p></article></section>", unsafe_allow_html=True)
    st.markdown("<div class='module-kicker'>Technology stack</div><section class='stack-grid' aria-label='Technologies used'><article class='stack-item'><b>Experience</b><span>Streamlit, HTML, CSS, Manrope, DM Mono</span></article><article class='stack-item'><b>Service and data</b><span>Python, SQLite, JSON, pytest</span></article><article class='stack-item'><b>Cryptographic trust</b><span>SHA-256, ECDSA P-256, cryptography</span></article><article class='stack-item'><b>Document processing</b><span>PyMuPDF, python-docx, OOXML, qrcode</span></article><article class='stack-item'><b>Visual analysis</b><span>Pillow, OpenCV, SSIM, Tesseract OCR</span></article><article class='stack-item'><b>AI and reports</b><span>PyTorch, torchvision, ReportLab</span></article></section>", unsafe_allow_html=True)
    st.markdown("<p class='workflow-summary'><b>Result:</b> a valid signature and matching registry record support an issuance claim. Visual comparison and the DocGuard Detector explain what needs review when a document changes or arrives without a record.</p><div class='workflow-links'><a href='?view=home' target='_self'>Return to dashboard →</a><a href='?view=creators' target='_self'>Meet the creators →</a></div></main>", unsafe_allow_html=True)
    render_creator_strip()


def render_creator_dashboard() -> None:
    """Render the dedicated view on the same Streamlit route family as the public dashboard."""
    email = _creator_email()
    co_creator = _co_creator_name()
    st.markdown(creator_css(), unsafe_allow_html=True)
    st.markdown("<nav aria-label='Creator dashboard navigation'><a class='creator-back' href='?view=home' target='_self' aria-label='Return to the DocGuard main site'>← Back to DocGuard</a></nav>", unsafe_allow_html=True)
    st.markdown("<main><section class='hero'><div class='eyebrow'>Project team</div><h1>Creator dashboard</h1><p>Meet the people building the AI-Powered Document Forgery and Tampering Detection System.</p></section>", unsafe_allow_html=True)

    email_markup = (f"<a href='mailto:{html.escape(email)}' aria-label='Email {PRIMARY_NAME}'>Email</a>" if email
                    else "<span class='creator-muted'>Email is kept private.</span>")
    co_card = (f"<article class='creator-card'><div class='creator-role'>Co-Creator</div><h2>{html.escape(co_creator)}</h2>"
               f"<div class='creator-links'><a href='{CO_CREATOR_GITHUB}' target='_blank' rel='noopener noreferrer' aria-label='Open Ankit Kumar GitHub profile in a new tab'>GitHub ↗</a>"
               f"<a href='{CO_CREATOR_LINKEDIN}' target='_blank' rel='noopener noreferrer' aria-label='Open Ankit Kumar LinkedIn profile in a new tab'>LinkedIn ↗</a></div></article>" if co_creator
               else "")
    st.markdown(
        f"<section class='creator-grid' aria-label='Creator profiles'>"
        f"<article class='creator-card'><div class='creator-role'>{PRIMARY_ROLE}</div><h2>{PRIMARY_NAME}</h2>"
        f"<p>Creator of DocGuard and developer of its document sealing, verification, registry, and AI review workflow.</p>"
        f"<div class='creator-links'>{email_markup}"
        f"<a href='{PRIMARY_GITHUB}' target='_blank' rel='noopener noreferrer' aria-label='Open Anurag Yadav GitHub profile in a new tab'>GitHub ↗</a>"
        f"<a href='{PRIMARY_LINKEDIN}' target='_blank' rel='noopener noreferrer' aria-label='Open Anurag Yadav LinkedIn profile in a new tab'>LinkedIn ↗</a>"
        f"<a href='{PRIMARY_INSTAGRAM}' target='_blank' rel='noopener noreferrer' aria-label='Open Anurag Yadav Instagram profile in a new tab'>Instagram @anuragsiy ↗</a>"
        f"</div></article>{co_card}</section>"
        f"<p class='creator-note'>DocGuard is a research prototype for transparent document verification and AI-assisted review.</p></main>",
        unsafe_allow_html=True,
    )
    render_creator_strip()
