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

The quick run generates local synthetic documents, trains for two epochs, evaluates the saved best checkpoint, and writes real measurements to `results/`. Full mode is `python -m docguard.cli all` (default configuration: 3,000/500/500 documents and 12 epochs).

Commands: `keygen`, `make-data`, `seal FILE`, `verify FILE`, `train`, `detect FILE`, `evaluate`, and `pipeline FILE --risk low|high`; each supports `--help`. The command-line `seal` command writes a separate manifest for development use. The Streamlit service is the recommended workflow: it keeps the manifest in its private registry and gives recipients one `.docguard` package instead.

Tesseract is optional: install it with `winget install UB-Mannheim.TesseractOCR` (Windows), `brew install tesseract` (macOS), or `sudo apt install tesseract-ocr` (Ubuntu). If absent, OCR evidence reports a clear fallback warning.

## Normal-file service workflow

The Streamlit app returns a normal sealed PDF, Word document, or image that the recipient can open in the usual application. The recipient does not download a manifest, signature, or special package. PDFs and images carry a small QR document ID; Word files carry the same ID in a standard internal document property. The local DocGuard service keeps the signed manifest, hash, certificate, and rendered visual reference privately in `service_data/docguard_registry.sqlite`. Upload the same normal file in the **Verify** tab and DocGuard retrieves its record automatically.

This local registry is a prototype. Back it up: verification needs the registry record from the issuing DocGuard service. In a deployed system, replace the local SQLite file with authenticated server storage, encrypted backups, access controls, and protected private-key storage.

## Design and threat model

Layer 1 signs SHA-256 bytes of a QR-stamped PDF using `cryptography` ECDSA P-256. A byte change returns `INVALID`; a captured image with readable QR is `RECAPTURED_SEAL_FOUND`, never valid. Layer 2 is used only for absent/recaptured seals: RGB features are fused with downsampled grayscale frequency features and decoded into a pixel map. Synthetic edit families cover copy-move, clean re-rendered total changes, and a held-out rendering/noise regime. The policy never averages seal and detector scores: valid accepts, invalid rejects, and unsealed suspicious documents go to human review.

The detector calibrates its probability threshold on the validation split rather than assuming a fixed 0.50 cutoff. It ignores tiny isolated JPEG/scan specks and whole-page uncertain maps, then shows a heatmap plus only compact accepted regions. The quick configuration includes JPEG, downscaling, blur, and noise augmentation during training so it better handles degraded scans and screenshots.

## How to explain it in a viva

The key design choice is defence in depth. Cryptographic sealing prevents undetected changes when issuance is controlled; the detector gives evidence for unsealed, scanned, or screenshot-laundered documents. Frequency features look for rendering/compression traces that RGB features may miss, while connected regions drive simple font and numerical-consistency explanations. Results are reproducible because the generator, splits, seeds, settings, and run outputs are stored locally. Limitations: all supplied evaluation data is synthetic; performance must be independently validated on consented real documents before operational use.
# GitHub safety

This repository is safe to publish only after checking that no local secrets or service records are staged. The `.gitignore` excludes `keys/`, `service_data/`, `.env`, model checkpoints, generated data, results, and local samples.

Before every push, run:

```powershell
git status
git diff --cached
```

Do not commit `keys/issuer_private.pem`, `service_data/docguard_registry.sqlite`, or a real `.env` file. Use `.env.example` only as a configuration template.

