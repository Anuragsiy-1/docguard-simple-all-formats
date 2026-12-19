"""Compact, plain-language PDF certificate for a DocGuard verification result."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _value(result: dict[str, Any], key: str, default: str = "Not available") -> str:
    value = result.get(key, default)
    return str(value) if value is not None else default


def _format_size(num_bytes: Any) -> str:
    if not isinstance(num_bytes, (int, float)) or num_bytes < 0:
        return "Not available"
    if num_bytes < 1024:
        return f"{int(num_bytes)} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _make_preview(raw_bytes: Any, max_w_mm: float = 78, max_h_mm: float = 62) -> RLImage | None:
    if not isinstance(raw_bytes, (bytes, bytearray)) or not raw_bytes:
        return None
    try:
        with PILImage.open(io.BytesIO(raw_bytes)) as img:
            w, h = img.size
        if w <= 0 or h <= 0:
            return None
        max_w, max_h = max_w_mm * mm, max_h_mm * mm
        scale = min(max_w / w, max_h / h)
        return RLImage(io.BytesIO(raw_bytes), width=w * scale, height=h * scale)
    except Exception:
        return None


def build_verification_pdf(result: dict[str, Any], filename: str) -> bytes:
    """Create a detailed PDF certificate with metadata, hashes, and visual previews.

    The report deliberately states evidence and limitations; it does not claim
    that AI can prove a document is genuine or forged.
    """
    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=16*mm, leftMargin=16*mm, topMargin=14*mm, bottomMargin=14*mm)
    styles = getSampleStyleSheet()
    body = styles["BodyText"]; body.fontName = "Helvetica"; body.fontSize = 8.6; body.leading = 11.5
    title = styles["Title"]; title.fontName = "Helvetica-Bold"; title.fontSize = 18; title.textColor = colors.HexColor("#092341")
    heading = styles["Heading2"]; heading.fontName = "Helvetica-Bold"; heading.fontSize = 10.5; heading.textColor = colors.HexColor("#176b87")
    status = _value(result, "status")
    status_color = colors.HexColor("#147A43") if status == "VALID" else colors.HexColor("#B42318")
    visual = result.get("visual", {}) if isinstance(result.get("visual"), dict) else {}
    similarity = f"{float(visual['similarity']):.1%}" if visual.get("available") and "similarity" in visual else "Not available"
    regions = visual.get("regions", []) if isinstance(visual.get("regions"), list) else []
    detector = result.get("detector_regions", []) if isinstance(result.get("detector_regions"), list) else []

    scanned_name = _value(result, "submitted_name", filename) if result.get("submitted_name") else filename
    original_name = _value(result, "original_name", "Not recorded")
    file_type = _value(result, "file_type", "Not available")
    file_size = _format_size(result.get("file_size_bytes"))
    submitted_sha = _value(result, "submitted_sha256", "Not available")
    issued_sha = _value(result, "issued_sha256", "Not available")
    hash_match = (
        "EXACT MATCH" if submitted_sha != "Not available" and issued_sha != "Not available" and submitted_sha == issued_sha
        else ("MISMATCH" if submitted_sha != "Not available" and issued_sha != "Not available" else "Not compared")
    )

    story = [Paragraph("DocGuard Verification Certificate", title), Spacer(1, 2.5*mm)]
    story.append(Paragraph(f"<b>Result: <font color='{status_color.hexval()}'>{escape(status)}</font></b> — {escape(_value(result, 'reason'))}", body))
    story.append(Spacer(1, 3.5*mm))
    story.append(Paragraph("Document and verification record", heading))
    cell = styles["BodyText"]; cell.fontName = "Helvetica"; cell.fontSize = 8; cell.leading = 10
    label = styles["BodyText"]; label.fontName = "Helvetica-Bold"; label.fontSize = 8; label.leading = 10
    record_rows = [
        [Paragraph("Current scanned filename", label), Paragraph(escape(scanned_name), cell)],
        [Paragraph("Original issued filename", label), Paragraph(escape(original_name), cell)],
        [Paragraph("Document ID", label), Paragraph(escape(_value(result, "doc_id")), cell)],
        [Paragraph("File type &amp; size", label), Paragraph(escape(f"{file_type} · {file_size}"), cell)],
        [Paragraph("Scanned SHA-256", label), Paragraph(f"<font face='Courier' size='6.8'>{escape(submitted_sha)}</font>", cell)],
        [Paragraph("Issued SHA-256", label), Paragraph(f"<font face='Courier' size='6.8'>{escape(issued_sha)}</font>  (<b>{escape(hash_match)}</b>)", cell)],
        [Paragraph("Verification time", label), Paragraph(f"{float(result.get('seconds', 0)):.3f} seconds", cell)],
        [Paragraph("Certificate generated", label), Paragraph(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), cell)],
    ]
    table = Table(record_rows, colWidths=[45*mm, 133*mm])
    table.setStyle(TableStyle([("BACKGROUND", (0,0), (0,-1), colors.HexColor("#EDF5F8")), ("TEXTCOLOR", (0,0), (0,-1), colors.HexColor("#092341")), ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#CDD6DD")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]))
    story.extend([table, Spacer(1, 3.5*mm), Paragraph("What DocGuard checked", heading)])
    checks = [
        [Paragraph("1. Cryptographic integrity", label), Paragraph("SHA-256 was recalculated and the ECDSA P-256 signature from the private service registry was verified. A valid result means the submitted file bytes match the issued sealed bytes.", cell)],
        [Paragraph("2. Issuer record", label), Paragraph("The document ID was read from the sealed file and matched to the private DocGuard registry record.", cell)],
        [Paragraph("3. Visual reference", label), Paragraph(f"The current rendered page was compared with the stored issued page. Visual similarity: {escape(similarity)}. Difference regions: {len(regions)}.", cell)],
        [Paragraph("4. AI tamper review", label), Paragraph(f"The neural tamper detector found {len(detector)} region(s) above its configured review threshold.", cell)],
    ]
    check_table = Table(checks, colWidths=[45*mm, 133*mm])
    check_table.setStyle(TableStyle([("BACKGROUND", (0,0), (0,-1), colors.HexColor("#F7FAFC")), ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#CDD6DD")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]))
    story.extend([check_table])

    submitted_img = _make_preview(result.get("submitted_preview"))
    reference_img = _make_preview(result.get("reference_preview"))
    if submitted_img or reference_img:
        story.extend([Spacer(1, 3.5*mm), Paragraph("Visual document preview", heading)])
        left_cell: list[Any] = [Paragraph("<b>Submitted document (scanned now)</b>", cell), Spacer(1, 1.5*mm)]
        left_cell.append(submitted_img if submitted_img else Paragraph("Preview unavailable", cell))
        right_cell: list[Any] = [Paragraph("<b>Issued reference (stored in registry)</b>", cell), Spacer(1, 1.5*mm)]
        right_cell.append(reference_img if reference_img else Paragraph("Reference unavailable", cell))
        preview_table = Table([[left_cell, right_cell]], colWidths=[89*mm, 89*mm])
        preview_table.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .4, colors.HexColor("#CDD6DD")), ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#FAFCFD")), ("ALIGN", (0,0), (-1,-1), "CENTER"), ("VALIGN", (0,0), (-1,-1), "TOP"), ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
        story.append(preview_table)

    story.extend([Spacer(1, 3.5*mm), Paragraph("How to interpret this certificate", heading)])
    decision = _value(result, "decision", "Not applicable")
    story.append(Paragraph(f"DocGuard decision: <b>{escape(decision)}</b>. Cryptographic verification is decisive for the original digital file. Visual and AI checks provide supporting evidence for scans, screenshots, or visible changes. AI findings require human review and are not proof of forgery or authenticity.", body))
    story.append(Spacer(1, 2.5*mm))
    story.append(Paragraph("Prototype notice: this certificate was generated by a local research prototype using a local service registry. Use trusted certificates, protected private keys, server-side access control, and audit logging before operational deployment.", body))
    document.build(story)
    return buffer.getvalue()
