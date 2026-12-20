# DocGuard

DocGuard is a CPU-friendly **synthetic-data research prototype** for the paper *Two-Layer Document Integrity: Cryptographic Sealing and Explainable Detection of Generative-AI Edits*. It combines an ECDSA P-256 seal with a small dual-stream pixel tamper detector. It is not a production fraud decision system.

## Setup and quick reproduction

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate ; macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m docguard.cli all --quick
# or run_all.bat on Windows / ./run_all.sh elsewhere
streamlit run app/streamlit_app.py
```

The quick run generates local synthetic documents, trains for two epochs, evaluates the saved best checkpoint, and writes real measurements to `results/`. Full mode is `python -m docguard.cli all` (default configuration: 3,000/500/500 documents and 12 epochs). The source generator package lives in `docguard/data/`; only the generated root `/data/` output is ignored.

Commands: `keygen`, `make-data`, `seal FILE`, `verify FILE`, `train`, `detect FILE`, `evaluate`, and `pipeline FILE --risk low|high`; each supports `--help`. The command-line `seal` command writes a separate manifest for development use. The Streamlit service is the recommended workflow: it keeps the manifest in its private registry and gives recipients one `.docguard` package instead.

Tesseract is optional: install it with `winget install UB-Mannheim.TesseractOCR` (Windows), `brew install tesseract` (macOS), or `sudo apt install tesseract-ocr` (Ubuntu). If absent, OCR evidence reports a clear fallback warning.

## Authentication: Google sign-in

DocGuard uses Google sign-in on both the public application and the owner console. It uses Streamlit OIDC with a signed identity cookie; DocGuard never receives a Google password.

Authentication becomes mandatory when a provider is configured, or when `DOCGUARD_REQUIRE_AUTH=true`. For local development, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, then fill in the real values. The actual `secrets.toml` is ignored by Git.

For Google, create a Google OAuth web client and add the exact callback URL shown below as an authorized redirect URI:

```toml
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "a-long-random-value"

[auth.google]
client_id = "your-google-client-id"
client_secret = "your-google-client-secret"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

For a deployed Streamlit app, replace `redirect_uri` with `https://YOUR-APP.streamlit.app/oauth2callback` in both the secrets and Google OAuth settings. On Streamlit Community Cloud, add the same TOML values through **App settings → Secrets**. Streamlit's Google/OIDC setup is documented at [Streamlit Google authentication](https://docs.streamlit.io/develop/tutorials/authentication/google).


## Normal-file service workflow

The Streamlit app returns a normal sealed PDF, Word document, or image that the recipient can open in the usual application. The recipient does not download a manifest, signature, or special package. PDFs carry a small QR document ID; Word files carry the same ID in a standard internal document property. Images are deliberately left visually unchanged and are verified by their exact signed hash against the private registry. The local DocGuard service keeps the signed manifest, hash, certificate, and rendered visual reference privately in `service_data/docguard_registry.sqlite`. Upload the same normal file in the **Verify** tab and DocGuard retrieves its record automatically.

This local registry is a prototype. Back it up: verification needs the registry record from the issuing DocGuard service. Configure `DOCGUARD_SERVICE_DATA_DIR` and `DOCGUARD_KEYS_DIR` to durable, access-controlled locations when hosting on a platform that provides a persistent volume. Streamlit Community Cloud has ephemeral local disk: it is suitable for a demonstration but not for issuing documents that must remain verifiable after a reboot or redeploy. A production deployment needs an authenticated managed database, encrypted backups, access controls, and hardware-backed or managed private-key storage.

## Design and threat model

Layer 1 signs SHA-256 bytes of a QR-stamped PDF using `cryptography` ECDSA P-256. A byte change returns `INVALID`; a captured image with readable QR is `RECAPTURED_SEAL_FOUND`, never valid. Layer 2 is used only for absent/recaptured seals: RGB features are fused with downsampled grayscale frequency features and decoded into a pixel map. Synthetic edit families cover copy-move, clean re-rendered total changes, and a held-out rendering/noise regime. The policy never averages seal and detector scores: valid accepts, invalid rejects, and unsealed suspicious documents go to human review.

The detector calibrates its probability threshold on the validation split rather than assuming a fixed 0.50 cutoff. It ignores tiny isolated JPEG/scan specks and whole-page uncertain maps, then shows a heatmap plus only compact accepted regions. The quick configuration includes JPEG, downscaling, blur, and noise augmentation during training so it better handles degraded scans and screenshots.

## Prototype limitations and deployment notes

- The AI detector is trained on synthetic documents. Its output is explainable supporting evidence for human review, not proof of forgery or authenticity, and it must not be treated as a real-world fraud classifier without external validation.
- The included issuer certificate is self-signed and the prototype private key is locally stored without a passphrase. This is deliberate for reproducible development only; production must use an externally managed, protected signing key and an independently trusted certificate chain.
- The CLI supports detached development manifests (`.seal.json`) while the Streamlit service keeps its evidence in the private registry and distributes normal files. Use the Streamlit workflow for the intended recipient experience.
- Optional public-reference lookup is disabled unless the reviewer explicitly checks the consent box. It sends only a short extracted text query and its results are leads, not authenticity proof.


# GitHub safety

This repository is safe to publish only after checking that no local secrets or service records are staged. The `.gitignore` excludes `keys/`, `service_data/`, `.env`, generated root data, results, and local samples. It intentionally includes `docguard/data/` source code and the compact reviewed `models/best.pt` checkpoint needed by the cloud demonstration.

Before every push, run:

```powershell
git status
git diff --cached
```

Do not commit `keys/issuer_private.pem`, `service_data/docguard_registry.sqlite`, or a real `.env` file. Use `.env.example` only as a configuration template.

