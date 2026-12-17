"""Compact, plain-language PDF certificate for a DocGuard verification result."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _value(result: dict[str, Any], key: str, default: str = "Not available") -> str:
    value = result.get(key, default)
    return str(value) if value is not None else default


def build_verification_pdf(result: dict[str, Any], filename: str) -> bytes:
    """Create a one-page explanation of cryptographic and visual checks.

    The report deliberately states evidence and limitations; it does not claim
    that AI can prove a document is genuine or forged.
    """
    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=15*mm, bottomMargin=15*mm)
    styles = getSampleStyleSheet()
    body = styles["BodyText"]; body.fontName = "Helvetica"; body.fontSize = 9; body.leading = 12
    title = styles["Title"]; title.fontName = "Helvetica-Bold"; title.fontSize = 19; title.textColor = colors.HexColor("#092341")
    heading = styles["Heading2"]; heading.fontName = "Helvetica-Bold"; heading.fontSize = 11; heading.textColor = colors.HexColor("#176b87")
    status = _value(result, "status")
    status_color = colors.HexColor("#147A43") if status == "VALID" else colors.HexColor("#B42318")
    visual = result.get("visual", {}) if isinstance(result.get("visual"), dict) else {}
    similarity = f"{float(visual['similarity']):.1%}" if visual.get("available") and "similarity" in visual else "Not available"
    regions = visual.get("regions", []) if isinstance(visual.get("regions"), list) else []
    detector = result.get("detector_regions", []) if isinstance(result.get("detector_regions"), list) else []
    story = [Paragraph("DocGuard verification certificate", title), Spacer(1, 3*mm)]
    story.append(Paragraph(f"<b>Result: <font color='{status_color.hexval()}'>{status}</font></b> - {_value(result, 'reason')}", body))
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph("File and record", heading))
    cell = styles["BodyText"]; cell.fontName = "Helvetica"; cell.fontSize = 8.5; cell.leading = 10.5
    label = styles["BodyText"]; label.fontName = "Helvetica-Bold"; label.fontSize = 8.5; label.leading = 10.5
    record_rows = [[Paragraph("Submitted file", label), Paragraph(filename, cell)], [Paragraph("Document ID", label), Paragraph(_value(result, "doc_id"), cell)],
                   [Paragraph("Verification time", label), Paragraph(f"{float(result.get('seconds', 0)):.3f} seconds", cell)],
                   [Paragraph("Certificate generated", label), Paragraph(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), cell)]]
    table = Table(record_rows, colWidths=[43*mm, 130*mm])
    table.setStyle(TableStyle([("BACKGROUND", (0,0), (0,-1), colors.HexColor("#EDF5F8")), ("TEXTCOLOR", (0,0), (0,-1), colors.HexColor("#092341")), ("FONTNAME", (0,0), (0,-1), "Helvetica-Bold"), ("FONTNAME", (1,0), (1,-1), "Helvetica"), ("FONTSIZE", (0,0), (-1,-1), 8.5), ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#CDD6DD")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
    story.extend([table, Spacer(1, 4*mm), Paragraph("What DocGuard checked", heading)])
    checks = [
        [Paragraph("1. Cryptographic integrity", label), Paragraph("SHA-256 was recalculated and the ECDSA P-256 signature from the private service registry was verified. A valid result means the submitted file bytes match the issued sealed bytes.", cell)],
        [Paragraph("2. Issuer record", label), Paragraph("The document ID was read from the sealed file and matched to the private DocGuard registry record.", cell)],
        [Paragraph("3. Visual reference", label), Paragraph(f"The current rendered page was compared with the stored issued page. Visual similarity: {similarity}. Difference regions: {len(regions)}.", cell)],
        [Paragraph("4. AI tamper review", label), Paragraph(f"The neural tamper detector found {len(detector)} region(s) above its configured review threshold.", cell)],
    ]
    check_table = Table(checks, colWidths=[43*mm, 130*mm])
    check_table.setStyle(TableStyle([("BACKGROUND", (0,0), (0,-1), colors.HexColor("#F7FAFC")), ("FONTNAME", (0,0), (0,-1), "Helvetica-Bold"), ("FONTNAME", (1,0), (1,-1), "Helvetica"), ("FONTSIZE", (0,0), (-1,-1), 8.3), ("LEADING", (0,0), (-1,-1), 10.5), ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#CDD6DD")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
    story.extend([check_table, Spacer(1, 4*mm), Paragraph("How to interpret this certificate", heading)])
    decision = _value(result, "decision", "Not applicable")
    story.append(Paragraph(f"DocGuard decision: <b>{decision}</b>. Cryptographic verification is decisive for the original digital file. Visual and AI checks provide supporting evidence for scans, screenshots, or visible changes. AI findings require human review and are not proof of forgery or authenticity.", body))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph("Prototype notice: this certificate was generated by a local research prototype using a local service registry. Use trusted certificates, protected private keys, server-side access control, and audit logging before operational deployment.", body))
    document.build(story)
    return buffer.getvalue()
