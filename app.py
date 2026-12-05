import os
import sqlite3
import uuid
from contextlib import closing

import psycopg
from flask import Flask, abort, redirect, render_template, request, url_for
from psycopg.rows import dict_row
from pypdf import PdfReader

from matcher import match

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB upload limit
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "uploads")
DB_PATH = os.environ.get("DB_PATH", "tracker.db")
DATABASE_URL = os.environ.get("DATABASE_URL")  # set this to use PostgreSQL
STATUSES = ["Applied", "Interview", "Offer", "Rejected"]


def query(sql, params=()):
    """Run one SQL statement, save the change and return any rows."""
    if DATABASE_URL:  # PostgreSQL
        with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
            cur = conn.execute(sql.replace("?", "%s"), params)
            return cur.fetchall() if cur.description else []
    with closing(sqlite3.connect(DB_PATH)) as conn:  # SQLite
        conn.row_factory = sqlite3.Row
        with conn:
            return conn.execute(sql, params).fetchall()


def init_db():
    id_type = ("SERIAL PRIMARY KEY" if DATABASE_URL
               else "INTEGER PRIMARY KEY AUTOINCREMENT")
    query(f"""CREATE TABLE IF NOT EXISTS applications (
        id {id_type},
        company TEXT NOT NULL,
        role TEXT NOT NULL,
        job_description TEXT,
        status TEXT NOT NULL DEFAULT 'Applied',
        applied_on DATE NOT NULL DEFAULT CURRENT_DATE
    )""")
    query("""CREATE TABLE IF NOT EXISTS matches (
        application_id INTEGER PRIMARY KEY,
        resume_file TEXT NOT NULL,
        score INTEGER,
        missing TEXT
    )""")


def read_resume(upload):
    """Return the text of an uploaded PDF, or stop with an error."""
    try:
        text = " ".join(page.extract_text() for page in PdfReader(upload.stream).pages)
    except Exception:
        abort(400, "Could not read that file. Upload a PDF resume.")
    if not text.strip():
        abort(400, "No text found in the PDF. Scanned images are not supported.")
    upload.stream.seek(0)
    return text


@app.get("/")
def home():
    rows = query("""SELECT a.*, m.score, m.missing FROM applications a
                    LEFT JOIN matches m ON m.application_id = a.id
                    ORDER BY a.id DESC""")
    return render_template("index.html", rows=rows, statuses=STATUSES)


@app.post("/add")
def add():
    company = request.form.get("company", "").strip()
    role = request.form.get("role", "").strip()
    if not company or not role:
        abort(400, "Company and role are required")
    job_description = request.form.get("job_description", "")
    upload = request.files.get("resume")
    resume_text = read_resume(upload) if upload and upload.filename else None
    new_id = query("""INSERT INTO applications (company, role, job_description)
                      VALUES (?, ?, ?) RETURNING id""",
                   (company, role, job_description))[0]["id"]
    if resume_text:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        filename = f"{uuid.uuid4().hex}.pdf"  # never trust the user's file name
        upload.save(os.path.join(UPLOAD_DIR, filename))
        score, missing = match(job_description, resume_text)
        query("INSERT INTO matches VALUES (?, ?, ?, ?)",
              (new_id, filename, score, ", ".join(missing)))
    return redirect(url_for("home"))


@app.post("/status/<int:app_id>")
def update_status(app_id):
    status = request.form.get("status")
    if status not in STATUSES:
        abort(400, "Unknown status")
    query("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))
    return redirect(url_for("home"))


@app.get("/health")
def health():
    return {"status": "ok"}


init_db()

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=5000)
