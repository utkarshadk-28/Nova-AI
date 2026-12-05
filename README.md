# NOVA — Your focused workspace

NOVA is a lightweight productivity workspace that brings document storage, source-grounded keyword search, task management, and simple productivity analytics into one responsive interface.

> **Honest AI note:** The current MVP does not call a generative AI model. Its assistant uses transparent keyword matching and returns excerpts from uploaded files. This keeps the project free to run and makes every answer traceable to a source.

## Features
- Upload PDF, TXT, Markdown, and CSV files (10 MB limit).
- Extract PDF text with PyMuPDF; read text formats directly.
- Search uploaded document paragraphs and return matching excerpts with filenames.
- Create, complete, and delete tasks.
- View document totals, task counts, and indexed character count.
- Responsive desktop/mobile interface.
- SQLite storage; no paid API or external AI dependency.

## Tech stack
Python, FastAPI, SQLite, HTML, CSS, vanilla JavaScript, PyMuPDF.

## Run locally
Requires Python 3.10+.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app:app --reload
```
Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.

## Deploy a public demo on Render

This repository includes a `render.yaml` Blueprint. To publish NOVA:

1. Sign in to Render and choose **New → Blueprint**.
2. Connect the GitHub repository `utkarshadk-28/Nova-AI`.
3. Select the repository's `main` branch and apply the Blueprint.
4. Choose the free web-service plan if prompted, then wait for the first deploy.
5. Open the public `onrender.com` URL shown by Render.

The service uses Uvicorn and the `/api/health` endpoint for health checks.

**Demo limitation:** the free Render filesystem is ephemeral. The local SQLite database and uploaded files can be lost when the service sleeps, restarts, or redeploys. Do not upload private or confidential documents. Persistent storage requires a separate database/storage setup.

## Project structure
- app.py — FastAPI backend and SQLite persistence
- static/ — responsive frontend
- requirements.txt — Python dependencies

## API
GET /api/health, GET /api/about, POST/GET/DELETE /api/documents, POST /api/ask, GET/POST/PATCH/DELETE /api/tasks, GET /api/analytics.

## Limitations and next milestones
This is a working MVP, not a production-ready enterprise product. Next: automated tests, improved ranking and optional local embeddings, authentication and per-user isolation, secure hosted storage/PostgreSQL, accessibility checks, and deployment automation.

## Security
No authentication is included. Run locally or in a secured environment. Do not upload confidential documents to an untrusted deployment. Document text is stored in nova.db and is not sent to an external AI provider.

MIT License — see LICENSE.
