"""Local DocGuard service registry and one-file package format.

The registry is the service-side source of truth.  Downloaded ``.docguard``
packages deliberately contain only the document payload and an opaque document
ID; manifests, signatures, and visual reference data remain in this database.
"""
from __future__ import annotations

import io
import json
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

import cv2
import numpy as np
from PIL import Image
import qrcode


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ServiceRegistry:
    """Persistent local prototype registry; replace with a service database in deployment."""

    def __init__(self, database: str | Path = "service_data/docguard_registry.sqlite") -> None:
        self.path = Path(database)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as con:
            con.execute(
                """CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    manifest_json TEXT NOT NULL,
                    original_name TEXT NOT NULL,
                    visual_reference BLOB,
                    visual_hash TEXT,
                    owner_id TEXT,
                    owner_name TEXT,
                    created_at TEXT NOT NULL
                )"""
            )
            # Safe migration for registries created before user profiles existed.
            columns = {row[1] for row in con.execute("PRAGMA table_info(documents)")}
            if "owner_id" not in columns:
                con.execute("ALTER TABLE documents ADD COLUMN owner_id TEXT")
            if "owner_name" not in columns:
                con.execute("ALTER TABLE documents ADD COLUMN owner_name TEXT")
            con.execute("CREATE INDEX IF NOT EXISTS documents_owner_id_idx ON documents(owner_id)")
            con.execute(
                """CREATE TABLE IF NOT EXISTS user_profiles (
                    owner_id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL,
                    bio TEXT NOT NULL DEFAULT '',
                    photo BLOB,
                    photo_mime TEXT,
                    updated_at TEXT NOT NULL
                )"""
            )
            con.execute(
                """CREATE TABLE IF NOT EXISTS audit_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    doc_id TEXT,
                    file_name TEXT,
                    outcome TEXT,
                    detail TEXT
                )"""
            )

    def _connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def register(self, manifest: dict[str, Any], original_name: str, visual_reference: bytes | None,
                 owner_id: str | None = None, owner_name: str | None = None) -> None:
        """Store issuer evidence privately under its opaque document ID."""
        visual_hash = average_hash_bytes(visual_reference) if visual_reference else None
        with self._connection() as con:
            con.execute(
                """INSERT OR REPLACE INTO documents
                (doc_id, manifest_json, original_name, visual_reference, visual_hash, owner_id, owner_name, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (manifest["doc_id"], json.dumps(manifest), original_name, visual_reference, visual_hash,
                 owner_id, owner_name, utc_now()),
            )

    def get(self, doc_id: str) -> dict[str, Any] | None:
        with self._connection() as con:
            row = con.execute(
                "SELECT manifest_json, original_name, visual_reference, visual_hash, created_at FROM documents WHERE doc_id=?",
                (doc_id,),
            ).fetchone()
        if row is None:
            return None
        return {"manifest": json.loads(row[0]), "original_name": row[1], "visual_reference": row[2],
                "visual_hash": row[3], "created_at": row[4]}

    def log_event(self, event_type: str, doc_id: str | None = None, file_name: str | None = None,
                  outcome: str | None = None, detail: str | None = None) -> None:
        """Record a non-sensitive local audit event for the owner dashboard."""
        with self._connection() as con:
            con.execute("INSERT INTO audit_events (created_at,event_type,doc_id,file_name,outcome,detail) VALUES (?,?,?,?,?,?)",
                        (utc_now(), event_type, doc_id, file_name, outcome, detail))

    def list_documents(self, limit: int = 100) -> list[dict[str, Any]]:
        """Return owner-facing metadata, not manifests or visual reference bytes."""
        with self._connection() as con:
            rows = con.execute("SELECT doc_id,original_name,created_at,visual_reference FROM documents ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [{"document_id": row[0], "original_name": row[1], "sealed_at": row[2],
                 "visual_reference_kb": round(len(row[3] or b"") / 1024, 1)} for row in rows]

    def list_documents_for_owner(self, owner_id: str, limit: int = 100) -> list[dict[str, Any]]:
        """Return only the issuing user's non-sensitive document metadata."""
        with self._connection() as con:
            rows = con.execute(
                "SELECT doc_id, original_name, created_at FROM documents WHERE owner_id=? ORDER BY created_at DESC LIMIT ?",
                (owner_id, limit),
            ).fetchall()
        return [{"document_id": row[0], "original_name": row[1], "sealed_at": row[2]} for row in rows]

    def get_profile(self, owner_id: str) -> dict[str, Any] | None:
        with self._connection() as con:
            row = con.execute("SELECT display_name,bio,photo,photo_mime,updated_at FROM user_profiles WHERE owner_id=?", (owner_id,)).fetchone()
        if row is None:
            return None
        return {"display_name": row[0], "bio": row[1], "photo": row[2], "photo_mime": row[3], "updated_at": row[4]}

    def save_profile(self, owner_id: str, display_name: str, bio: str, photo: bytes | None = None,
                     photo_mime: str | None = None) -> None:
        """Upsert optional public profile fields for the authenticated issuer."""
        with self._connection() as con:
            previous = con.execute("SELECT photo,photo_mime FROM user_profiles WHERE owner_id=?", (owner_id,)).fetchone()
            if photo is None and previous:
                photo, photo_mime = previous
            con.execute(
                """INSERT INTO user_profiles (owner_id,display_name,bio,photo,photo_mime,updated_at)
                VALUES (?,?,?,?,?,?) ON CONFLICT(owner_id) DO UPDATE SET
                display_name=excluded.display_name,bio=excluded.bio,photo=excluded.photo,
                photo_mime=excluded.photo_mime,updated_at=excluded.updated_at""",
                (owner_id, display_name, bio, photo, photo_mime, utc_now()),
            )

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connection() as con:
            rows = con.execute("SELECT created_at,event_type,doc_id,file_name,outcome,detail FROM audit_events ORDER BY event_id DESC LIMIT ?", (limit,)).fetchall()
        return [{"time": row[0], "event": row[1], "document_id": row[2] or "-", "file_name": row[3] or "-",
                 "outcome": row[4] or "-", "detail": row[5] or "-"} for row in rows]

    def statistics(self) -> dict[str, int]:
        with self._connection() as con:
            documents = int(con.execute("SELECT COUNT(*) FROM documents").fetchone()[0])
            events = int(con.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0])
        return {"documents": documents, "audit_events": events, "database_bytes": self.path.stat().st_size if self.path.exists() else 0}

    def find_by_sha256(self, sha256: str) -> dict[str, Any] | None:
        """Find an unchanged document even when its embedded ID is unavailable."""
        with self._connection() as con:
            row = con.execute("SELECT doc_id FROM documents WHERE json_extract(manifest_json, '$.sha256')=?", (sha256,)).fetchone()
        return self.get(row[0]) if row else None


def create_package(payload: bytes, payload_name: str, doc_id: str) -> bytes:
    """Create a portable one-file package without leaking service-side evidence."""
    package = io.BytesIO()
    ticket = {"format": "docguard-package-v1", "doc_id": doc_id, "payload": payload_name}
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("ticket.json", json.dumps(ticket))
        archive.writestr(f"payload/{Path(payload_name).name}", payload)
    return package.getvalue()


def read_package(package: bytes) -> tuple[dict[str, str], str, bytes]:
    """Read the small ticket and single payload from a user-supplied package."""
    with zipfile.ZipFile(io.BytesIO(package)) as archive:
        ticket = json.loads(archive.read("ticket.json"))
        if ticket.get("format") != "docguard-package-v1" or not ticket.get("doc_id"):
            raise ValueError("This is not a valid DocGuard package.")
        payload_name = Path(str(ticket.get("payload", ""))).name
        if not payload_name:
            raise ValueError("The DocGuard package has no document payload.")
        payload = archive.read(f"payload/{payload_name}")
    return ticket, payload_name, payload


def embed_docx_document_id(source: Path, doc_id: str) -> Path:
    """Add a standard OOXML custom property; Word still opens the normal DOCX."""
    output = source.with_name(f"{source.stem}.sealed.docx")
    custom = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
 <property fmtid="{{D5CDD505-2E9C-101B-9397-08002B2CF9AE}}" pid="2" name="DocGuardDocumentId"><vt:lpwstr>{doc_id}</vt:lpwstr></property>
</Properties>'''.encode()
    with zipfile.ZipFile(source) as incoming, zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as outgoing:
        for item in incoming.infolist():
            if item.filename in {"docProps/custom.xml", "[Content_Types].xml", "_rels/.rels"}: continue
            outgoing.writestr(item, incoming.read(item.filename))
        content = incoming.read("[Content_Types].xml").decode()
        if "custom-properties+xml" not in content:
            content = content.replace("</Types>", '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/></Types>')
        relationships = incoming.read("_rels/.rels").decode()
        if "custom-properties" not in relationships:
            relationships = relationships.replace("</Relationships>", '<Relationship Id="rIdDocGuard" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/></Relationships>')
        outgoing.writestr("[Content_Types].xml", content)
        outgoing.writestr("_rels/.rels", relationships)
        outgoing.writestr("docProps/custom.xml", custom)
    return output


def stamp_image_document_id(source: Path, doc_id: str) -> Path:
    """Place a small QR ID on a normal image so a modified copy can be identified."""
    output = source.with_name(f"{source.stem}.sealed{source.suffix}")
    image = Image.open(source).convert("RGB")
    qr = qrcode.make(doc_id).convert("RGB")
    # UUID QR codes need sufficient modules and a quiet zone to be read after
    # image compression or a PDF render; tiny 40px codes are not dependable.
    size = min(180, max(90, min(image.width, image.height) - 16))
    qr = qr.resize((size, size))
    image.paste(qr, (image.width - size - 8, image.height - size - 8))
    if source.suffix.lower() in {".jpg", ".jpeg"}:
        image.save(output, quality=95)
    else:
        image.save(output)
    return output


def document_id_from_file(path: Path) -> str | None:
    """Read DocGuard's ID from a standard Word property or a QR on page/image."""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        try:
            with zipfile.ZipFile(path) as archive:
                root = ET.fromstring(archive.read("docProps/custom.xml"))
            namespace = "{http://schemas.openxmlformats.org/officeDocument/2006/custom-properties}"
            value_tag = "{http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes}lpwstr"
            for prop in root.findall(f"{namespace}property"):
                if prop.attrib.get("name") == "DocGuardDocumentId":
                    value = prop.find(value_tag)
                    return value.text if value is not None else None
        except (KeyError, zipfile.BadZipFile, ET.ParseError):
            return None
    try:
        if suffix == ".pdf":
            import fitz
            document = fitz.open(path); pix = document[0].get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False); document.close()
            image = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        else:
            image = cv2.imread(str(path))
        value, _, _ = cv2.QRCodeDetector().detectAndDecode(image)
        return value or None
    except Exception:
        return None


def average_hash_bytes(image_bytes: bytes | None) -> str | None:
    """Return a compact visual fingerprint for a rendered document page."""
    if not image_bytes:
        return None
    image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
    if image is None:
        return None
    small = cv2.resize(image, (8, 8), interpolation=cv2.INTER_AREA)
    bits = (small >= small.mean()).astype(np.uint8).flatten()
    return "".join(str(int(bit)) for bit in bits)


def compare_visual_reference(reference: bytes | None, candidate: bytes) -> dict[str, Any]:
    """Compare issued and uploaded visual pages and return localised differences.

    This is a visual-comparison evidence signal, not proof of tampering. The
    neural tamper detector is run separately by the review workflow.
    """
    if not reference:
        return {"available": False, "reason": "No visual reference was stored for this document."}
    first = cv2.imdecode(np.frombuffer(reference, np.uint8), cv2.IMREAD_GRAYSCALE)
    second = cv2.imdecode(np.frombuffer(candidate, np.uint8), cv2.IMREAD_GRAYSCALE)
    if first is None or second is None:
        return {"available": False, "reason": "Unable to read a visual reference image."}
    second = cv2.resize(second, (first.shape[1], first.shape[0]), interpolation=cv2.INTER_AREA)
    first = cv2.GaussianBlur(first, (3, 3), 0); second = cv2.GaussianBlur(second, (3, 3), 0)
    difference = cv2.absdiff(first, second)
    mean_difference = float(difference.mean() / 255.0)
    binary = (difference > 30).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
    regions = [{"bbox": [int(v) for v in stats[index, :4]], "area": int(stats[index, 4])}
               for index in range(1, count) if stats[index, 4] > 120]
    similarity = max(0.0, min(1.0, 1.0 - mean_difference * 3.0))
    return {"available": True, "similarity": similarity, "mean_pixel_difference": mean_difference,
            "regions": regions[:20], "matches_reference": similarity >= 0.90 and len(regions) <= 2}
