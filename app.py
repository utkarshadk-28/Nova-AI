from pathlib import Path
import sqlite3
from datetime import datetime, timezone

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "nova.db"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="NOVA", description="A private, lightweight productivity workspace")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            content TEXT NOT NULL,
            uploaded_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE_DIR / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "NOVA"}


@app.get("/api/about")
def about():
    return {
        "name": "NOVA",
        "description": "A focused workspace for documents, grounded answers, and tasks.",
        "version": "1.0.0",
        "ai_mode": "extractive search; no external AI API"
    }


def extract_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md", ".csv"}:
        return data.decode("utf-8", errors="replace")
    if suffix == ".pdf":
        try:
            import fitz
            doc = fitz.open(stream=data, filetype="pdf")
            return "\n".join(page.get_text() for page in doc)
        except ImportError:
            raise HTTPException(400, "PDF support requires PyMuPDF. Install requirements.txt.")
        except Exception as exc:
            raise HTTPException(400, f"Could not read PDF: {exc}")
    raise HTTPException(415, "Supported formats: PDF, TXT, MD, CSV.")


@app.post("/api/documents")
async def upload_document(file: UploadFile = File(...)):
    content_bytes = await file.read()
    if len(content_bytes) > 10 * 1024 * 1024:
        raise HTTPException(413, "File too large. Maximum size is 10 MB.")
    text = extract_text(file.filename or "document", content_bytes).strip()
    if not text:
        raise HTTPException(400, "No readable text found in this file.")
    safe_name = Path(file.filename or "document").name
    with connect() as con:
        cur = con.execute(
            "INSERT INTO documents(filename, content, uploaded_at) VALUES (?, ?, ?)",
            (safe_name, text, datetime.now(timezone.utc).isoformat())
        )
        doc_id = cur.lastrowid
    return {"id": doc_id, "filename": safe_name, "characters": len(text)}


@app.get("/api/documents")
def list_documents():
    with connect() as con:
        rows = con.execute(
            "SELECT id, filename, uploaded_at, length(content) AS characters FROM documents ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: int):
    with connect() as con:
        cur = con.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Document not found.")
    return {"deleted": True}


def terms(text: str):
    import re
    stop = {"the","and","for","with","that","this","from","are","was","were","you","your",
            "have","has","had","but","not","can","will","into","about","what","when","where",
            "how","why","who","which","their","they","them","then","than","there","here"}
    return [w for w in re.findall(r"[a-zA-Z0-9]{2,}", text.lower()) if w not in stop]


@app.post("/api/ask")
def ask(payload: dict):
    question = str(payload.get("question", "")).strip()
    if not question:
        raise HTTPException(400, "Enter a question first.")
    q_terms = set(terms(question))
    with connect() as con:
        docs = con.execute("SELECT id, filename, content FROM documents").fetchall()
    scored = []
    for doc in docs:
        paragraphs = [p.strip() for p in doc["content"].replace("\r", "").splitlines() if p.strip()]
        for paragraph in paragraphs:
            p_terms = set(terms(paragraph))
            score = len(q_terms & p_terms)
            if score:
                scored.append((score, doc["id"], doc["filename"], paragraph))
    scored.sort(key=lambda item: item[0], reverse=True)
    results = [
        {"document_id": doc_id, "filename": name, "excerpt": paragraph[:700], "matches": score}
        for score, doc_id, name, paragraph in scored[:5]
    ]
    if not results:
        answer = "I couldn't find a matching passage in your uploaded documents. Try different keywords or upload a relevant file."
    else:
        answer = "Here are the most relevant passages from your documents. NOVA uses keyword matching, so treat these as source excerpts rather than generated conclusions."
    return {"answer": answer, "sources": results, "mode": "keyword retrieval"}


class TaskInput(BaseModel):
    title: str


@app.get("/api/tasks")
def list_tasks():
    with connect() as con:
        rows = con.execute("SELECT * FROM tasks ORDER BY done ASC, id DESC").fetchall()
    return [dict(row) for row in rows]


@app.post("/api/tasks")
def add_task(payload: TaskInput):
    title = payload.title.strip()
    if not title:
        raise HTTPException(400, "Task title cannot be empty.")
    with connect() as con:
        cur = con.execute(
            "INSERT INTO tasks(title, created_at) VALUES (?, ?)",
            (title, datetime.now(timezone.utc).isoformat())
        )
        task_id = cur.lastrowid
    return {"id": task_id, "title": title, "done": 0}


@app.patch("/api/tasks/{task_id}")
def toggle_task(task_id: int):
    with connect() as con:
        row = con.execute("SELECT done FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Task not found.")
        new_value = 0 if row["done"] else 1
        con.execute("UPDATE tasks SET done = ? WHERE id = ?", (new_value, task_id))
    return {"id": task_id, "done": new_value}


@app.delete("/api/tasks/{task_id}")
def remove_task(task_id: int):
    with connect() as con:
        cur = con.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Task not found.")
    return {"deleted": True}


@app.get("/api/analytics")
def analytics():
    with connect() as con:
        docs = con.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        tasks = con.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        completed = con.execute("SELECT COUNT(*) FROM tasks WHERE done = 1").fetchone()[0]
        chars = con.execute("SELECT COALESCE(SUM(length(content)), 0) FROM documents").fetchone()[0]
    return {"documents": docs, "tasks": tasks, "completed_tasks": completed,
            "pending_tasks": tasks - completed, "indexed_characters": chars}
