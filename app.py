import os
import sqlite3
from contextlib import closing

from flask import Flask, abort, redirect, render_template, request, url_for

app = Flask(__name__)
DB_PATH = os.environ.get("DB_PATH", "tracker.db")
STATUSES = ["Applied", "Interview", "Offer", "Rejected"]


def query(sql, params=()):
    """Run one SQL statement, save the change and return any rows."""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        with conn:
            return conn.execute(sql, params).fetchall()


def init_db():
    query("""CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT NOT NULL,
        role TEXT NOT NULL,
        job_description TEXT,
        status TEXT NOT NULL DEFAULT 'Applied',
        applied_on TEXT NOT NULL DEFAULT CURRENT_DATE
    )""")


@app.get("/")
def home():
    rows = query("SELECT * FROM applications ORDER BY id DESC")
    return render_template("index.html", rows=rows, statuses=STATUSES)


@app.post("/add")
def add():
    company = request.form.get("company", "").strip()
    role = request.form.get("role", "").strip()
    if not company or not role:
        abort(400, "Company and role are required")
    query("INSERT INTO applications (company, role, job_description) VALUES (?, ?, ?)",
          (company, role, request.form.get("job_description", "")))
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
