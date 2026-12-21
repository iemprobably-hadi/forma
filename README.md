# Forma

[Open Forma](https://forma-hadi.vercel.app/) · [Download the desktop kit](https://forma-hadi.vercel.app/Forma.zip) · [My portfolio](https://hadi-jelly-portfolio.vercel.app/)

I built Forma for the small jobs that usually send me looking for a file converter. I can combine lecture notes, turn a PDF into slides or clean up a spreadsheet without uploading the file to a conversion server.

## What runs where

| Task | Browser | Desktop kit |
|---|---|---|
| PDFs | Merge, split, reorder, extract, remove, rotate, crop, number, watermark, annotate and place a signature | Also compress, repair, redact exact text, set or remove a password and run English OCR |
| Documents | PDF to Word, PowerPoint, TXT, HTML or Markdown | Also Office to PDF, PDF tables to Excel and document conversion |
| Images | Common image formats, images to PDF and PDF to images | Also HEIC, TIFF and extra codecs |
| Data and archives | CSV, TSV, JSON, NDJSON, XML and ZIP | Also Excel workbooks |
| Audio and video | Requires the desktop kit | FFmpeg conversion |

**Choosing an export** — Word can keep the page appearance as an image or extract editable text. PowerPoint uses one image per page. Scanned pages need OCR for editable text. A signature image is visual only. Check redactions before sharing a file.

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
