# Forma verification • 21 December 2026

Generated fixtures and Chromium. A pass covers a representative workflow, not all possible inputs or codecs.

| Tool | Test environment | Result |
|---|---|---|
| Merge PDF | Browser | Pass |
| Split PDF | Browser | Pass |
| Compress PDF | Local service | Pass |
| Convert image | Browser | Pass |
| Organize PDF | Browser | Pass |
| Extract pages | Browser | Pass |
| Remove pages | Browser | Pass |
| Rotate PDF | Browser | Pass |
| Images to PDF | Browser | Pass |
| PDF to images | Browser | Pass |
| Office to PDF | Local service | Pass |
| PDF to Office | Local service | Pass |
| Convert document | Local service | Pass |
| PDF to text | Local service | Pass |
| Convert data | Browser | Pass |
| OCR searchable PDF | Local service | Pass |
| Repair PDF | Local service | Pass |
| Crop PDF | Browser | Pass |
| Page numbers | Browser | Pass |
| Watermark PDF | Browser | Pass |
| Add text to PDF | Browser | Pass |
| Place signature | Browser | Pass |
| Redact exact text | Local service | Pass |
| Protect PDF | Local service | Pass |
| Open with password | Local service | Pass |
| Convert audio | Local service | Pass |
| Convert video | Local service | Pass |
| Create ZIP | Browser | Pass |
| Extract ZIP | Browser | Pass |

## Output checks

* PDF passed. Opened generated PDFs with PyMuPDF including LibreOffice conversions. Checked wrong password rejection, correct unlock and OCR.
* Word passed. Text mode lost the table layout. Added a facsimile option. Verified the title, table and artwork after rendering in LibreOffice. Editable mode keeps flowing text only.
* PowerPoint passed. Reopened with python-pptx and LibreOffice. Checked the slide count, aspect ratio and rendered page. One image per slide. Actual Google Slides import remains unverified.
* UI passed search, filtering, queue, history, batch, cancellation, theme and reduced motion tests.

| Source | Word facsimile | PPTX |
|---|---|---|
| ![Original](proofs/original.webp) | ![Word](proofs/facsimile.webp) | ![Slides](proofs/pptx.webp) |
