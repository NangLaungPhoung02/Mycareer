import os
import sqlite3
from datetime import date
from functools import wraps

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-key")
app.config["DATABASE"] = os.path.join(app.instance_path, "mycareer.sqlite3")

os.makedirs(app.instance_path, exist_ok=True)

STATUSES = ("Saved", "Applied", "Interview", "Offer", "Rejected")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Saved',
            applied_date TEXT,
            deadline TEXT,
            job_url TEXT,
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
    """)
    db.commit()


@app.before_request
def prepare_database():
    init_db()
    g.user = None
    user_id = session.get("user_id")
    if user_id:
        g.user = get_db().execute(
            "SELECT id, name, email FROM users WHERE id = ?", (user_id,)
        ).fetchone()


@app.context_processor
def inject_user():
    return {"current_user": getattr(g, "user", None), "statuses": STATUSES}


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login"))
        return view(**kwargs)
    return wrapped_view


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=("GET", "POST"))
def register():
    if g.user:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        error = None
        if not name:
            error = "Please enter your name."
        elif "@" not in email:
            error = "Please enter a valid email address."
        elif len(password) < 8:
            error = "Your password must contain at least 8 characters."
        if error is None:
            try:
                db = get_db()
                cursor = db.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password)),
                )
                db.commit()
                session.clear()
                session["user_id"] = cursor.lastrowid
                flash("Your account is ready. Welcome to MyCareer!", "success")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                error = "An account with that email already exists."
        flash(error, "error")
    return render_template("register.html")


@app.route("/login", methods=("GET", "POST"))
def login():
    if g.user:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("The email or password is incorrect.", "error")
        else:
            session.clear()
            session["user_id"] = user["id"]
            flash("You are signed in.", "success")
            return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    counts = {row["status"]: row["total"] for row in db.execute(
        "SELECT status, COUNT(*) AS total FROM applications WHERE user_id = ? GROUP BY status",
        (g.user["id"],),
    )}
    recent = db.execute(
        "SELECT * FROM applications WHERE user_id = ? ORDER BY COALESCE(applied_date, created_at) DESC, id DESC LIMIT 5",
        (g.user["id"],),
    ).fetchall()
    total = sum(counts.values())
    return render_template("dashboard.html", counts=counts, recent=recent, total=total)


@app.route("/applications")
@login_required
def applications():
    query = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    sql = "SELECT * FROM applications WHERE user_id = ?"
    values = [g.user["id"]]
    if query:
        sql += " AND (company LIKE ? OR role LIKE ?)"
        values.extend((f"%{query}%", f"%{query}%"))
    if status in STATUSES:
        sql += " AND status = ?"
        values.append(status)
    sql += " ORDER BY COALESCE(applied_date, created_at) DESC, id DESC"
    rows = get_db().execute(sql, values).fetchall()
    return render_template("applications.html", applications=rows, query=query, selected_status=status)


@app.route("/applications/new", methods=("GET", "POST"))
@login_required
def add_application():
    if request.method == "POST":
        company = request.form.get("company", "").strip()
        role = request.form.get("role", "").strip()
        status = request.form.get("status", "Saved")
        if not company or not role:
            flash("Company and role are required.", "error")
        elif status not in STATUSES:
            flash("Choose a valid application status.", "error")
        else:
            get_db().execute(
                """INSERT INTO applications
                   (user_id, company, role, status, applied_date, deadline, job_url, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (g.user["id"], company, role, status,
                 request.form.get("applied_date") or None,
                 request.form.get("deadline") or None,
                 request.form.get("job_url", "").strip() or None,
                 request.form.get("notes", "").strip() or None),
            )
            get_db().commit()
            flash("Application added to your tracker.", "success")
            return redirect(url_for("applications"))
    return render_template("add_application.html", today=date.today().isoformat())


@app.post("/applications/<int:application_id>/status")
@login_required
def update_status(application_id):
    status = request.form.get("status", "")
    if status not in STATUSES:
        flash("Choose a valid status.", "error")
    else:
        cursor = get_db().execute(
            "UPDATE applications SET status = ? WHERE id = ? AND user_id = ?",
            (status, application_id, g.user["id"]),
        )
        get_db().commit()
        if cursor.rowcount:
            flash("Application status updated.", "success")
        else:
            flash("That application could not be found.", "error")
    return redirect(request.referrer or url_for("applications"))


@app.post("/applications/<int:application_id>/delete")
@login_required
def delete_application(application_id):
    get_db().execute(
        "DELETE FROM applications WHERE id = ? AND user_id = ?",
        (application_id, g.user["id"]),
    )
    get_db().commit()
    flash("Application removed from your tracker.", "info")
    return redirect(url_for("applications"))


@app.route("/profile", methods=("GET", "POST"))
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        if not name or "@" not in email:
            flash("Enter your name and a valid email address.", "error")
        else:
            try:
                get_db().execute(
                    "UPDATE users SET name = ?, email = ? WHERE id = ?",
                    (name, email, g.user["id"]),
                )
                get_db().commit()
                flash("Your profile has been updated.", "success")
                return redirect(url_for("profile"))
            except sqlite3.IntegrityError:
                flash("That email address is already in use.", "error")
    return render_template("profile.html")


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
