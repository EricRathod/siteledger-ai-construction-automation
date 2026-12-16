# SiteLedger | Construction document review

A single-user portfolio application for checking construction records before publishing them to a document library. Built with Python 3.12, FastAPI, SQLite and plain HTML, CSS and JavaScript. All example records are fictional. No affiliation with any construction firm.

## Start on Windows

1. Install Python 3.12 with the Python launcher. Extract the entire ZIP into a writable folder.
2. Double-click **start.bat**. The first run creates a virtual environment and downloads dependencies. Keep the console open. If the browser opens early, refresh http://127.0.0.1:8000/ after startup.
3. Click **Load samples**. See **User guide** in the app. End the server with Ctrl+C.
4. After changing requirements, reinstall them with `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

Manual start on macOS or Linux

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python launch.py
```

For manual PowerShell setup use `py -3.12 -m venv .venv` and replace python in the last two commands with `.\.venv\Scripts\python.exe`. No activation or execution policy changes required.

## 90-second demo

- Load samples. The six documents include requests for information (RFIs), a change order, submittals and a site report. Filter by Flagged.
- Open RFI-104. Show that an empty owner blocks approval. The source directs the request to Mira Chen. Enter that name and your reviewer name. Approve. Clear the filter and inspect Activity for the original value.
- Open SUB-084. Normalize 29 Jan 2027 to 2027-01-29. Verify and approve. Reject only when the record cannot be resolved. Rejections need a reason.
- Upload samples/West-Pier.pdf. Compare the six fields against the PDF. Try uploading it again to demonstrate duplicate detection.
- Export the register to JSON for a local handoff. SharePoint is a separate, deliberate step. No Microsoft account is needed for this demo.

## Design and constraints

The browser calls app.py, which passes PDF text or UTF-8 to engine.py. Local mode uses label matching, not a trained AI model. It leaves conflicting values blank. Optional Gemini requests use a structured response schema. Neither path can approve a record. Reviewers can edit all six fields. Validation checks completeness, the type list and calendar dates. A plausible but incorrect value can pass validation. Always check the original, especially for unfamiliar layouts, languages or OCR errors. No OCR is included.

SQLite stores original file bytes, a unique SHA-256 digest and JSON containing source text, original and corrected values, timestamps, reviewer labels and publication progress. Review versions prevent stale decisions. Approval is final for these bytes. Use a revised file for a new submission. A new LEDGER_DB path creates an empty workspace. Back up the closed database before changing it.

Browse http://127.0.0.1:8000/docs for request schemas. POST calls require the X-Ledger header with value review. This is a browser guard, not authentication. The UI handles it. Use GET /api/docs to inspect the register. POST endpoints include /api/demo, /api/docs, /api/docs/{id}/review and /api/docs/{id}/publish.

## Evaluate honestly

Run `python -m pytest -q` and `python benchmark.py` in the environment. BENCHMARK.txt records one development run. The six templates and truth.json form a tiny deterministic regression fixture. The parser matched 34/36 fields before review. The benchmark excludes file loading, networking and human time. It cannot establish production accuracy or time savings.

For a timed comparison, manually record all six fields per sample in a blank sheet and time through verification. Separately time Load samples through approval of the same six documents, including corrections. Alternate order across reviewers to reduce practice effects. Export JSON. Run `python benchmark.py path/to/export.json MANUAL_SECONDS ASSISTED_SECONDS` with observed numbers. It reports net changes in exact matches and elapsed time. Keep manual accuracy and reviewer count alongside the results.

Optional UI checks require Playwright and Chromium. Install with `python -m pip install playwright` and `python -m playwright install chromium`. Start a separate server with an unused LEDGER_DB filename and `python -m uvicorn app:app --port 8139`. Run `python smoke.py` from a second terminal in the same environment. This writes test data. BROWSER_BIN optionally selects a local Chromium binary.

## Optional integrations

See INTEGRATIONS.md. Connectors are implemented and exercised with mock HTTP responses. No live cloud validation, tenant setup, Azure deployment or performance claims are included. The Dockerfile and CI workflow are provided for reproducibility and have not been run here.

## Scope and responsible use

Keep this demo on localhost with trusted synthetic files only. No tenant authentication, verified reviewer identities, encrypted database, hardened file sandbox or tamper-proof logging. The entire register loads into memory. Publishing holds a database write lock per stage. A failed request may have reached the provider. Check the destination before retrying. Export includes all source text. No real approvals, personal data, confidential drawings or contractual instructions. Never commit secrets, registers or databases.
