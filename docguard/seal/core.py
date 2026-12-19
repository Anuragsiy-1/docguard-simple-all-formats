"""ECDSA P-256 PDF sealing and verification; cryptography performs all crypto."""
from __future__ import annotations
import base64, hashlib, json, time, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import cv2
import fitz
import numpy as np
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

def _utc() -> str: return datetime.now(timezone.utc).isoformat()
def _sha(path: Path) -> bytes: return hashlib.sha256(path.read_bytes()).digest()
def _registry(path: Path) -> Path: return path.parent / "registry.json"


def _certificate_fingerprint(certificate: x509.Certificate) -> bytes:
    """Use the stable SHA-256 certificate fingerprint for issuer trust checks."""
    return certificate.fingerprint(hashes.SHA256())

def keygen(keys_dir: str | Path = "keys", issuer: str = "DocGuard Issuer") -> tuple[Path, Path]:
    d = Path(keys_dir); d.mkdir(parents=True, exist_ok=True)
    private = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, issuer)])
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(private.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(datetime.now(timezone.utc))
        .not_valid_after(datetime(2036, 1, 1, tzinfo=timezone.utc)).sign(private, hashes.SHA256()))
    key_path, cert_path = d / "issuer_private.pem", d / "issuer_cert.pem"
    key_path.write_bytes(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return key_path, cert_path

def _qr_png(doc_id: str) -> bytes:
    try:
        import qrcode
        from io import BytesIO
        bio=BytesIO(); qrcode.make(doc_id).save(bio, format="PNG"); return bio.getvalue()
    except ImportError:
        # readable marker fallback, useful in constrained environments
        img=np.full((120,120,3),255,np.uint8); cv2.putText(img, doc_id[:8], (4,62), cv2.FONT_HERSHEY_SIMPLEX,.35,(0,0,0),1)
        return cv2.imencode('.png',img)[1].tobytes()

def seal_pdf(pdf: str | Path, key_path: str | Path="keys/issuer_private.pem", cert_path: str | Path="keys/issuer_cert.pem", issuer: str="DocGuard Issuer", doc_id: str | None = None) -> Path:
    pdf=Path(pdf); doc_id=doc_id or str(uuid.uuid4()); doc=fitz.open(pdf)
    page=doc[0]; rect=fitz.Rect(page.rect.width-54, page.rect.height-54, page.rect.width-6, page.rect.height-6)
    page.insert_image(rect, stream=_qr_png(doc_id)); doc.save(pdf.with_suffix(".sealed.pdf"), garbage=4, deflate=True); doc.close()
    out=pdf.with_suffix(".sealed.pdf"); private=serialization.load_pem_private_key(Path(key_path).read_bytes(), password=None)
    digest=_sha(out); signature=private.sign(digest, ec.ECDSA(hashes.SHA256()))
    manifest={"version":"1.0","doc_id":doc_id,"issuer":issuer,"issuer_certificate":Path(cert_path).read_text(),"algorithm":"ECDSA-P256-SHA256","sha256":digest.hex(),"signature":base64.b64encode(signature).decode(),"timestamp":_utc()}
    mp=Path(str(out)+".seal.json"); mp.write_text(json.dumps(manifest,indent=2))
    reg=_registry(out); data=json.loads(reg.read_text()) if reg.exists() else {}; data[doc_id]=manifest; reg.write_text(json.dumps(data,indent=2))
    return out

def seal_file(file: str | Path, key_path: str | Path="keys/issuer_private.pem", cert_path: str | Path="keys/issuer_cert.pem", issuer: str="DocGuard Issuer", doc_id: str | None = None) -> Path:
    """Create a detached ECDSA seal for an arbitrary file.

    PDFs use :func:`seal_pdf` because they can also carry a QR code. Word
    documents and images retain their original bytes and receive a companion
    manifest instead, so they can still be verified without altering them.
    """
    file = Path(file)
    private = serialization.load_pem_private_key(Path(key_path).read_bytes(), password=None)
    digest = _sha(file)
    signature = private.sign(digest, ec.ECDSA(hashes.SHA256()))
    manifest = {
        "version": "1.0", "doc_id": doc_id or str(uuid.uuid4()), "issuer": issuer,
        "issuer_certificate": Path(cert_path).read_text(), "algorithm": "ECDSA-P256-SHA256",
        "sha256": digest.hex(), "signature": base64.b64encode(signature).decode(),
        "timestamp": _utc(), "seal_type": "detached_file_manifest",
    }
    manifest_path = Path(str(file) + ".seal.json")
    manifest_path.write_text(json.dumps(manifest, indent=2))
    registry_path = _registry(file)
    registry_data = json.loads(registry_path.read_text()) if registry_path.exists() else {}
    registry_data[manifest["doc_id"]] = manifest
    registry_path.write_text(json.dumps(registry_data, indent=2))
    return manifest_path

def _read_qr(path: Path) -> str | None:
    img=cv2.imread(str(path));
    if img is None: return None
    value, _, _=cv2.QRCodeDetector().detectAndDecode(img); return value or None

def verify_file(file: str | Path, registry: str | Path | None=None, known_cert: str | Path | None=None) -> dict[str, Any]:
    start=time.perf_counter(); path=Path(file); mp=Path(str(path)+".seal.json")
    if not mp.exists():
        doc_id=_read_qr(path)
        if doc_id:
            reg=Path(registry) if registry else _registry(path); found=reg.exists() and doc_id in json.loads(reg.read_text())
            return {"status":"RECAPTURED_SEAL_FOUND" if found else "ABSENT", "reason":"QR seal found; byte-level verification is impossible for a recaptured image. Run detector." if found else "No readable registered seal.","seconds":time.perf_counter()-start}
        return {"status":"ABSENT","reason":"No manifest found and no readable QR.","seconds":time.perf_counter()-start}
    try:
        m=json.loads(mp.read_text()); digest=_sha(path)
        if digest.hex()!=m["sha256"]: raise ValueError("Content hash differs from sealed hash")
        cert=x509.load_pem_x509_certificate(m["issuer_certificate"].encode())
        if known_cert:
            trusted_cert = x509.load_pem_x509_certificate(Path(known_cert).read_bytes())
            if _certificate_fingerprint(trusted_cert) != _certificate_fingerprint(cert):
                raise ValueError("Unknown issuer certificate")
        cert.public_key().verify(base64.b64decode(m["signature"]),digest,ec.ECDSA(hashes.SHA256()))
        return {"status":"VALID","reason":"Hash and ECDSA signature verify.","seconds":time.perf_counter()-start,"issuer":m["issuer"]}
    except Exception as e:
        return {"status":"INVALID","reason":str(e),"seconds":time.perf_counter()-start}
