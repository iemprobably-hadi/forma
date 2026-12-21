# Forma

[Live Forma](https://forma-hadi.vercel.app/)

Vercel serves web/. The hosted edition also generates Word and PowerPoint files in the browser. Desktop-only operations offer the downloadable kit. The root index.html pairs with the Python service. See [test results](CHECKLIST.md).

A file studio by Hadi. The browser edition is a standalone HTML page. The optional Python service runs on your computer for conversions that need more than a browser.

## Get started

- **Browser edition** — Open `index.html` in a modern browser. PDF and ZIP operations load pinned versions of pdf-lib, PDF.js and fflate from jsDelivr when needed. These tools need a connection to load their libraries.
- **Windows** — Extract the complete folder. Install 64-bit Python 3.12 or newer with pip, then open `Start Forma.cmd`. First launch creates a virtual environment and installs the Python packages. Keep the terminal open while using [Forma](http://127.0.0.1:8765). Press Ctrl+C there to stop it. Install LibreOffice for Office input, Tesseract with English language data on PATH for OCR and FFmpeg on PATH for full codec support. The packaged fallback FFmpeg build may support fewer codecs.
- **Docker Desktop** — From the extracted directory run `docker compose up --build`, then open [Forma](http://127.0.0.1:8765). The image includes LibreOffice, FFmpeg and Tesseract. Stop it with `docker compose down`.
- **Linux or macOS** — Install the same applications. Run the commands below inside the Forma folder.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements.txt
python backend/server.py --open
```

## Publish the source on GitHub

Create an empty repository and upload the contents of this folder with index.html at the repository root. Exclude .venv, private files and any generated results. GitHub Pages can serve the browser edition from the main branch root. Advanced conversions need a local copy and the service. This package does not include a public conversion server.

## Tools and boundaries

| Area | Operations |
| --- | --- |
| PDF in the browser | Merge, split, reorganize, remove or extract pages, rotate, crop, number, add a watermark or line of text, place a signature image, render pages to images and combine images |
| PDF service | Compress, attempt repair, OCR, password protection, open using the correct password, redact matched text, extract text or export to Office |
| Images | Resize, adjust lossy quality and convert JPG, PNG, WebP, AVIF, BMP, TIFF and HEIC. Only the first frame of animated inputs is used |
| Documents | Convert common Office formats and local HTML files to PDF with LibreOffice. Export text documents to DOCX, ODT, RTF, TXT or HTML |
| Data | Flat records in CSV, TSV, JSON, NDJSON, XML and XLSX. The service reads the active worksheet and cached formula values. XML uses a root containing one element per record |
| Media | Extract audio, transcode MP3, WAV, FLAC, AAC and OGG, or export MP4, WebM, MOV and GIF |
| Archives | ZIP creation and extraction. Extraction flattens directory names, with a limit of 500 entries and 150 MB declared uncompressed data |

Choose a tool, select files and adjust settings. Arrows change input order. A comma-separated PDF selection accepts individual pages, reversed ranges and repeated page numbers. Positions and crop margins use PDF points from the bottom left. Page numbers start at one. The save button remembers reusable tool settings in this browser. Source documents, passwords, signatures and annotation text are excluded from history. Reopen a recent tool to repeat a job. During a batch the progress indicator counts completed inputs or pages. Cancel stops waiting and skips subsequent files. A native conversion already running may finish before cleanup. Individual downloads and Download all appear after completion.

## Data handling and limitations

Use with your own trusted files. Run the service only on your computer. It has no accounts or public service hardening. Local jobs use a temporary directory and accept up to 180 MiB per request. Large batches can exhaust browser memory. Do not open untrusted HTML or spreadsheet exports. Review all output before discarding originals.

DOCX offers page images or editable flowing text, XLSX extracts detected tables and PPTX creates one image per slide. Expect changes to complex layouts. Markdown output includes page headings and text. OCR recognizes English and rasterizes the pages. A visible signature is an image. Crop hides margins. Neither feature sanitizes a PDF. Text redaction may miss scans, alternate layers or split words. Verify any sensitive output before sharing. Only use password operations on documents you may access. Compression may decline a job that cannot produce a smaller file.

## Verification and dependencies

Run `python verify.py` in the activated environment. It exercises generated documents, images, data and media. LibreOffice and Tesseract tests require those tools on PATH. For browser checks, start the local service, then use Node 22+, `npm install --no-save playwright`, `npx playwright install chromium` and `node tests/browser.mjs`. Tests create sample downloads and screenshots inside the test environment.

This source uses third-party libraries and command-line tools with their own terms, including PyMuPDF (AGPL or commercial) and the installed FFmpeg codecs. Review those licenses before redistributing or hosting a service.

For extra browser UI checks run `node tests/interface.mjs` with the server running. See [CHECKLIST.md](CHECKLIST.md) for tested workflows.

## Hosted edition tests

Run `python -m http.server 8155 -d web`. In another terminal install `npm install --no-save playwright pdf-lib jszip` and `npx playwright install chromium`. Run `node tests/web.mjs` and `node tests/web-office.mjs`. The latter writes test files to the current directory. The [sample deck](https://forma-hadi.vercel.app/forma-slides-check.pptx) came from the browser converter. Both slides are images. Native Google Slides import is a separate manual check.
