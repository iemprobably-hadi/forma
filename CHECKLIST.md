# Testing Forma

Use Python 3.12 or later for the local service and Node.js 22 or later for browser tests. From the project root, run `npm install --no-save playwright pdf-lib jszip` and `npx playwright install chromium`.

## Browser edition

Serve `web/` on port 8155. In a second terminal run the following commands.

```sh
node tests/web.mjs
node tests/web-office.mjs
```

The first suite checks layout, file imports, downloads, tool switching and desktop-only actions. The second generates a two-page PDF, opens the exported Office archives and checks the page images, slide count and editable text.

## Desktop edition

Install the Python requirements and run `python verify.py --full`. This requires LibreOffice and Tesseract on PATH. For a partial run, omit `--full`. The script reports missing dependencies.

Start the service on port 8765 and run the following commands.

```sh
node tests/browser.mjs
node tests/interface.mjs
```

These cover downloads, file ordering, history, batch processing and cancellation. The fixtures represent a selection of inputs. They cannot cover every file or codec.

## Layout reference

| Source PDF | Word page image | PowerPoint slide |
|---|---|---|
| ![Source](proofs/original.webp) | ![Word](proofs/facsimile.webp) | ![Slide](proofs/pptx.webp) |
