# Forma — a practical file-processing workspace

**A personal software project by Muhammad Hadi.**

[Open Forma](https://forma-hadi.vercel.app/) · [Download the desktop kit](https://forma-hadi.vercel.app/Forma.zip) · [My portfolio](https://hadi-jelly-portfolio.vercel.app/)

I built Forma for the small jobs that usually send me looking for a file converter. I can combine lecture notes, turn a PDF into slides or clean up a spreadsheet without uploading the file to a conversion server.

## Project overview

Forma brings everyday document, image, data and media operations into a single workspace. My goal is to reduce the friction of switching between separate conversion websites while retaining local processing wherever practical.

The architecture separates lightweight browser operations from native conversion engines. The browser edition is hosted on Vercel; the Python/Flask service can run locally or in a container. An Azure Container Apps backend has also been provisioned as part of the transition toward optional online processing for advanced tools.

## Engineering challenges and decisions

| Challenge | Approach and current state |
|---|---|
| Privacy of uploaded documents | Prefer browser-local processing for supported operations; cloud processing is a separate trust boundary. |
| Native dependencies | LibreOffice, Tesseract and FFmpeg support operations that cannot reliably be implemented with browser libraries alone. The Docker image packages these dependencies. |
| Document fidelity | Offer page-image exports for visual fidelity and text extraction for editability; neither is a universal replacement for the original document. |
| Scanned documents | OCR is required when pages contain images rather than extractable text. |
| Desktop installation friction | A cloud backend has been provisioned to reduce reliance on the desktop kit. Public integration remains to be verified. |
| Cloud authentication | The Azure service is password-protected; the intended public architecture keeps credentials on the server rather than exposing them to visitors. |
| Resource abuse and operating costs | Persistent quotas, concurrency limits, upload restrictions and an emergency processing switch are planned release safeguards, not verified active controls. |
| Deployment versus functionality | A successful Vercel deployment does not establish that every conversion works end to end. Each tool needs representative input and output validation. |

## What runs where

| Task | Browser | Desktop kit |
|---|---|---|
| PDFs | Merge, split, reorder, extract, remove, rotate, crop, number, watermark, annotate and place a signature | Also compress, repair, redact exact text, set or remove a password and run English OCR |
| Documents | PDF to Word, PowerPoint, TXT, HTML or Markdown | Also Office to PDF, PDF tables to Excel and document conversion |
| Images | Common image formats, images to PDF and PDF to images | Also HEIC, TIFF and extra codecs |
| Data and archives | CSV, TSV, JSON, NDJSON, XML and ZIP | Also Excel workbooks |
| Audio and video | Requires the desktop kit | FFmpeg conversion |

**Choosing an export** — Word can keep the page appearance as an image or extract editable text. PowerPoint uses one image per page. Scanned pages need OCR for editable text. A signature image is visual only. Check redactions before sharing a file.

## Production status and release criteria

The Vercel production deployment is ready at the hosting level. The full 29-tool online workflow, anonymous access to advanced processing and enforcement of cloud usage limits have not yet been independently verified. The desktop kit remains an available route for native conversions.

Before declaring the cloud edition production-ready, validate every tool with representative files, check output integrity, exercise invalid inputs and cancellation, verify credential isolation, and confirm that quotas cannot be bypassed by concurrent requests. Proposed starting limits are five cloud jobs per IP per hour, thirty per day and five hundred globally per month, subject to actual processing costs.

## Desktop setup

On Windows, extract the kit, install Python 3.12 with pip and open `Start Forma.cmd`. For Office input, OCR and media support, install LibreOffice, Tesseract with English data and FFmpeg.

With Docker, run `docker compose up --build` and open [localhost:8765](http://127.0.0.1:8765). The image includes the conversion tools. Stop it with `docker compose down`.

On macOS or Linux without Docker, use Python 3.12 or later.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements.txt
python backend/server.py --open
```

## Development (GitHub checkout)

Vercel serves `web/`. Run `python -m http.server 8155 -d web` from a repository checkout to preview it. The root `index.html` connects to the local Flask service. Keep that service on localhost and use trusted documents. The browser loads conversion libraries from jsDelivr.

[Tests and sample outputs](CHECKLIST.md) · [Python dependencies](backend/requirements.txt)

PyMuPDF is available under the AGPL or a commercial license. FFmpeg licensing depends on the build and codecs.

## Ownership and attribution

Forma is my personal project. Product direction, design decisions and project ownership belong to **Muhammad Hadi** ([iemprobably-hadi](https://github.com/iemprobably-hadi)). Third-party libraries and conversion engines retain their respective licenses and attribution.
