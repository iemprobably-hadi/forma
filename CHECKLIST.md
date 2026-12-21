# Testing Forma

Use Python 3.12 or later for the local service and Node.js 22 or later for browser tests. From the project root, run `npm install --no-save playwright pdf-lib jszip` and `npx playwright install chromium`.

## Browser edition

Serve `web/` on port 8155. In a second terminal run the following commands.

```sh
node tests/web.mjs
node tests/web-office.mjs
```

The first suite checks layout, file imports, downloads, tool switching and cloud disclosure before upload. The second generates a two-page PDF, opens the exported Office archives and checks the page images, slide count and editable text.

## All 29 tools

The [container workflow](.github/workflows/forma-image.yml) builds the native engines and runs both the desktop and owner-only fixtures. It generates a synthetic PDF, a WAV and a short video, then starts [the isolated harness](tests/api-harness.py) on loopback. The harness checks rejection of unsigned requests and the hour, day and month limits before substituting a test identity and an in-memory counter.

- [Browser interaction tests](tests/public.mjs) submit files and inspect downloads for each tool, including PDF protection and reopening, OCR, compression, XLSX conversion, media and archives.
- [Office tests](tests/web-office.mjs) inspect the contents of the exported documents and confirm that text survives the editable path.
- Never deploy the test harness. Production uses `backend/gateway.py` with a verified service identity and a persistent counter.

## Live release checks

1. Open the public site without an account. Confirm the browser and cloud labels appear before selecting Convert.
2. Use synthetic samples only. Confirm a browser edit works without a conversion request. Open the result and check the expected page order.
3. Submit a cloud conversion through the public site. Confirm the file opens in its target application and check its contents. A successful readiness response alone cannot establish this.
4. Space requests out, respect the five-attempt hourly limit and stop on HTTP 429. Failed jobs can consume allowance.
5. Check that direct requests without the service identity return HTTP 403. Check quota exhaustion and storage failure in an isolated environment to preserve visitor capacity.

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
