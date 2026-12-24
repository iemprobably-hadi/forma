# Forma

**A 29-tool file studio by [Muhammad Hadi](https://github.com/iemprobably-hadi)**

[Open Forma](https://forma-hadi.vercel.app/) · [My portfolio](https://hadi-jelly-portfolio.vercel.app/) · [Test guide](CHECKLIST.md) · [Desktop kit](https://forma-hadi.vercel.app/Forma.zip)

## About Forma

I built Forma around a familiar problem. My lecture notes are spread across several PDFs, a diagram is buried on one page, and I need a slide deck by the end of the day. Getting there can mean opening three websites and handing each one a copy of the same document.

In Forma I can merge the notes, pick out the pages I need, then turn them into slides. Those steps run in the browser. For jobs that need a native application, I built a separate Python service and a gateway for hosted conversions.

> **Using Forma online** · No Forma account, service password or desktop installation is required. Check the processing label before you convert. Browser jobs stay in the tab. Cloud jobs send files through Vercel to Azure in Germany. Choose the optional desktop kit for sensitive files or larger jobs. Opening a protected PDF still requires its document password.

## What you can do

- **Prepare a submission.** Combine PDFs in the right order, remove duplicate pages, rotate scans and add page numbers.
- **Reuse a lecture.** Turn pages into slides or Word page images, extract editable text, or export a diagram as a PNG.
- **Work with scans.** Run English OCR to make a scan searchable. Review names and numbers against the original before relying on the text.
- **Clean up data.** Convert a spreadsheet or delimited file into records. Check that a value like `001` keeps its leading zeroes.
- **Prepare media.** Convert a recording to another audio format or make a GIF from a short clip.
- **Package the result.** Create a ZIP or extract individual files from an archive.

## How I built it

### 1. Getting the first workflow right

The first version paired a browser interface with a local conversion service. The awkward part was moving between tasks. If I picked a PDF and then changed tools, asking for the file again interrupted the whole workflow. I changed the tool switcher to keep compatible files and drop incompatible ones. A PDF can follow me from **Organize** to **Extract**, while a video stays out of the PDF queue.

[First implementation](https://github.com/iemprobably-hadi/forma/commit/18038e3) · [File selection fix](https://github.com/iemprobably-hadi/forma/commit/41aa280)

### 2. What should a converted page look like?

A page with a diagram, two columns and a caption can look perfect in Word if I render it as an image. That makes the paragraph impossible to edit. Extracting the text gives me editable words, but the original layout can change. I kept both choices in Forma.

| Original PDF | Word with page images | PowerPoint |
|---|---|---|
| ![Original PDF page](proofs/original.webp) | ![Word page preserving the layout](proofs/facsimile.webp) | ![Slide showing the same page](proofs/pptx.webp) |

- **Word** offers page images or editable text. Scans without a text layer need OCR first.
- **PowerPoint** uses one image per slide. Individual shapes and labels are part of that image.
- **Excel** depends on table detection. Check the headers and row boundaries before using the exported data.

The [Office test](tests/web-office.mjs) builds a two-page PDF and opens the resulting archives. It checks slide count, embedded images and editable text. A download can succeed even when a page is missing.

### 3. Taking installation out of the workflow

I needed LibreOffice for Office documents, Tesseract for OCR and FFmpeg for media. Installing all three just to convert one file is a lot to ask. I packaged the engines in a [Docker image](Dockerfile) so I could test a consistent environment and use the same build for deployment.

The [first Azure setup](deploy/azure.sh) protects a private, single-owner instance with a password. Public access presented a different problem. Visitors should be able to request a conversion without knowing anything about my Azure account. The [Vercel function](api/convert.js) forwards eligible jobs with a service identity. The [gateway](backend/gateway.py) checks the project, team and environment before admitting work.

### 4. Putting a budget around expensive work

Reordering two pages and transcoding a video have very different costs. Browser operations stay outside the cloud allowance. The gateway implements the following limits for hosted work.

| Control | Scope in the code |
|---|---|
| 5 attempts | Per connection per UTC hour |
| 30 attempts | Shared across the service per UTC day |
| 500 attempts | Shared across the service per UTC month |
| 4 MB result | Per conversion, with a 4.1 MB multipart request ceiling |
| 32 seconds | Worker timeout per conversion |
| One active job | Per gateway process |

The gateway reserves an attempt in Azure Blob Storage before starting a worker. A failed job can count. If the meter cannot be read or updated, the job stops. These are application limits, and actual Azure charges still depend on resource use. A live test reached the hourly limit and returned HTTP 429. The daily and monthly thresholds are tested with an isolated counter so those tests leave the public allowance available.

### 5. Finding failures before release

The first automated browser run stopped before it opened Forma. Docker tried to create a mount point inside a read-only tests directory. I gave the web files their own mount. Then Flask rejected a route because the test client had already sent its first request. I moved route registration ahead of the checks.

The [integration suite](tests/public.mjs) exercises all 29 tools with generated files. The [test harness](tests/api-harness.py) substitutes a local meter and test identity for Azure. That lets me test file processing without consuming the public quota. A live upload through Vercel is still needed to verify the deployed connection.

### Test results · 21 December 2026

- **[All 29 tools passed in Chromium](https://github.com/iemprobably-hadi/forma/actions/runs/50800227950)** against the container test environment. This run also checked desktop conversions, authentication, quota thresholds and six Office and text export modes.
- **[The versioned container](https://github.com/iemprobably-hadi/forma/releases/tag/cloud-50800227950)** came from that successful run. The pipeline skips publication when a required test fails.
- **Production rollout.** A readiness check returned success while the first real upload returned HTTP 404. The website was still serving the desktop-era interface and Azure only had the owner instance. I [deployed a separate gateway](deploy/gateway.sh), registered the storage provider for the quota meter and verified that the API rejected an unsigned request. Then I sent a synthetic PDF through Vercel and reopened the compressed result before publishing the updated interface.
- **After deployment.** I ran 19 browser workflows in Chromium using a copy of the production HTML and cached conversion libraries. I also submitted synthetic files through the public Vercel API for all 10 cloud-only tools and the Excel option of PDF to Office. I reopened the Word-to-PDF and password round trips and checked that redaction removed the selected phrase while preserving adjacent text. Both minute and hourly limits returned HTTP 429, and conversions resumed after the respective resets.
- **Limits seen in testing.** A larger OCR request returned HTTP 502. A smaller sample produced a searchable PDF. If a scan fails, split it into smaller page ranges and check the text before sharing.

## Where processing happens

| Task | Browser | Cloud or optional desktop kit |
|---|---|---|
| PDFs | Merge, split, reorder, extract, remove, rotate, crop, number, watermark, annotate and place a signature | Also compress, repair, redact exact text, set or remove a password and run English OCR |
| Documents | PDF to Word, PowerPoint, TXT, HTML or Markdown | Also Office to PDF, PDF tables to Excel and document conversion |
| Images | Common image formats, images to PDF and PDF to images | Also HEIC, TIFF and extra codecs |
| Data and archives | CSV, TSV, JSON, NDJSON, XML and ZIP | Also Excel workbooks |
| Audio and video | Choose a cloud conversion | FFmpeg conversion |

**Choosing an export** — Word can keep the page appearance as an image or extract editable text. PowerPoint uses one image per page. Scanned pages need OCR for editable text. A signature image is visual only. Check redactions before sharing a file.

## Operating the cloud service

- The Vercel function also applies per-instance burst limits of four requests per connection and twelve total per minute.
- The [deployment script](deploy/gateway.sh) targets my existing Azure environment. It checks the student spending limit, verifies the published image digest, and scopes the quota identity to the meter container. It stops if the API already exists.
- To pause cloud conversions in an emergency, stop the **forma-api** app in Azure Container Apps. Browser conversions remain available. Restart the app to resume service and verify a small upload.
- The [private owner instance](deploy/azure.sh) is separate. Its password is never required by the public site.

## Optional desktop setup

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

## Project author

Designed and developed by **[Muhammad Hadi](https://github.com/iemprobably-hadi)**. Third-party components retain their own licenses.

## License

Copyright (C) 2026 Muhammad Hadi.

Forma's original source code is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0-only). Third-party components retain their respective licenses. The source code for Forma is available in this repository.
