"""
zenki's world — CTF Challenge Application
Author: Challenge Designer
Difficulty: Medium/Hard

ORGANIZER NOTES:
This app intentionally contains the following vulnerabilities:
  1. robots.txt + backup route reveals session secret and hidden endpoints
  2. Weak/predictable Flask SECRET_KEY enables session cookie forgery
  3. Client-controlled 'role' field in session trusted for authorization
  4. Admin "lore preview" feature uses render_template_string() → Jinja2 SSTI
  5. SSTI can read /flag.txt and achieve RCE

DO NOT deploy this in any production or internet-facing environment.
"""

import os
import sqlite3
import json
from flask import (
    Flask, render_template, render_template_string,
    request, redirect, url_for, session, g, abort
)

# ---------------------------------------------------------------
# VULNERABILITY #1 (ORGANIZER): The SECRET_KEY is weak and
# predictable. It is also leaked via the /dev-notes route and
# the /backup.zip static file. This allows session forgery.
# ---------------------------------------------------------------
app = Flask(__name__)
app.secret_key = "zenkiw0rld_s3cr3t"   # intentionally weak & leaked

DATABASE = os.path.join(os.path.dirname(__file__), "data", "zenki.db")
FLAG_PATH = "/flag.txt"


# ── Database helpers ────────────────────────────────────────────

def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


# ── Static / discovery endpoints ────────────────────────────────

@app.route("/robots.txt")
def robots():
    """
    VULNERABILITY HINT #1 (ORGANIZER):
    robots.txt intentionally discloses /dev-notes and /backup.zip.
    Standard CTF enumeration should surface this immediately.
    """
    return app.response_class(
        response="""User-agent: *
Disallow: /admin
Disallow: /dev-notes
Disallow: /backup.zip
Disallow: /lore/hidden

# zenki told me to hide these. good luck :)
""",
        status=200,
        mimetype="text/plain",
    )


@app.route("/sitemap.xml")
def sitemap():
    return app.response_class(
        response="""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>/</loc></url>
  <url><loc>/lore</loc></url>
  <url><loc>/blog</loc></url>
  <url><loc>/login</loc></url>
</urlset>""",
        status=200,
        mimetype="application/xml",
    )


@app.route("/dev-notes")
def dev_notes():
    """
    VULNERABILITY #2 (ORGANIZER):
    This route is meant to be 'internal only' but is exposed.
    It reveals the SECRET_KEY, session cookie format, and the
    hidden admin route. Players must read this carefully.
    """
    notes = """
==============================================
  zenki's world — dev notes (INTERNAL ONLY)
==============================================

[2024-03-14] zk
  - Deployed Flask app. Using session cookies signed with
    SECRET_KEY = "zenkiw0rld_s3cr3t"
  - Session cookie stores: {username, role}
  - role = "admin" grants access to /admin panel
  - TODO: move secret to env var before prod launch

[2024-03-10] zk
  - Added lore preview renderer in admin panel.
    Uses render_template_string for dynamic content.
    ~~ should be safe since only admins can use it ~~

[2024-03-08] zk
  - Backup of initial config at /backup.zip
  - Hidden lore page at /lore/hidden (admin-seeded)

==============================================
"""
    return app.response_class(response=notes, status=200, mimetype="text/plain")


# ── Public pages ─────────────────────────────────────────────────

@app.route("/")
def index():
    posts = query_db("SELECT * FROM posts ORDER BY created_at DESC LIMIT 3")
    return render_template("index.html", posts=posts, user=session.get("username"))


@app.route("/blog")
def blog():
    posts = query_db("SELECT * FROM posts ORDER BY created_at DESC")
    return render_template("blog.html", posts=posts, user=session.get("username"))


@app.route("/blog/<int:post_id>")
def blog_post(post_id):
    post = query_db("SELECT * FROM posts WHERE id = ?", [post_id], one=True)
    if not post:
        abort(404)
    return render_template("post.html", post=post, user=session.get("username"))


@app.route("/lore")
def lore():
    lore_pages = query_db("SELECT * FROM lore WHERE hidden = 0")
    return render_template("lore.html", pages=lore_pages, user=session.get("username"))


@app.route("/lore/hidden")
def lore_hidden():
    """Only accessible after discovering the route via dev-notes/robots.txt"""
    if session.get("role") != "admin":
        # Gives a small hint that this page exists but is restricted
        return render_template("restricted.html",
                               hint="This realm is sealed. Only zenki's kin may enter.",
                               user=session.get("username")), 403
    page = query_db("SELECT * FROM lore WHERE hidden = 1", one=True)
    return render_template("lore_hidden.html", page=page, user=session.get("username"))


# ── Authentication ───────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = query_db(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            [username, password],
            one=True,
        )
        if user:
            # VULNERABILITY #3 (ORGANIZER):
            # The role is stored directly in the session cookie.
            # Because the SECRET_KEY is known (leaked via /dev-notes),
            # an attacker can forge a session with role="admin".
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("index"))
        else:
            error = "Invalid credentials. The spirits reject you."

    return render_template("login.html", error=error, user=session.get("username"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/register", methods=["GET", "POST"])
def register():
    """
    Registration is open but always creates 'user' role accounts.
    Players cannot self-promote to admin through normal registration.
    """
    error = None
    success = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if not username or not password:
            error = "All fields required."
        else:
            existing = query_db("SELECT id FROM users WHERE username = ?", [username], one=True)
            if existing:
                error = "That name is already claimed by another spirit."
            else:
                get_db().execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, 'user')",
                    [username, password],
                )
                get_db().commit()
                success = "Account created. You may now enter zenki's world."
    return render_template("register.html", error=error, success=success, user=session.get("username"))


# ── Admin panel ──────────────────────────────────────────────────

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        # VULNERABILITY #4 (ORGANIZER):
        # Authorization check trusts the 'role' value from the session cookie.
        # Since the cookie is signed with a weak/known key, forging role="admin"
        # grants full admin access. There is no server-side role verification.
        if session.get("role") != "admin":
            abort(403)
        return f(*args, **kwargs)
    return decorated


@app.route("/admin")
@admin_required
def admin_panel():
    users = query_db("SELECT id, username, role FROM users")
    posts = query_db("SELECT * FROM posts ORDER BY created_at DESC")
    return render_template("admin.html", users=users, posts=posts,
                           username=session.get("username"))


@app.route("/admin/preview", methods=["GET", "POST"])
@admin_required
def admin_preview():
    """
    VULNERABILITY #5 (ORGANIZER) — JINJA2 SSTI:
    The lore preview feature passes user-controlled input directly into
    render_template_string(). This allows full Server-Side Template Injection.
    An attacker with admin access can use SSTI to read /flag.txt.

    FIX: Never use render_template_string() with user input. Use
    jinja2.sandbox.SandboxedEnvironment or escape all user content.
    """
    rendered = None
    raw = ""
    if request.method == "POST":
        raw = request.form.get("lore_content", "")
        # !! INTENTIONALLY VULNERABLE — DO NOT USE IN PRODUCTION !!
        try:
            rendered = render_template_string(raw)
        except Exception as e:
            rendered = f"[Render error: {e}]"

    return render_template("admin_preview.html",
                           rendered=rendered,
                           raw=raw,
                           username=session.get("username"))


@app.route("/admin/flag")
@admin_required
def admin_flag():
    """
    The flag is gated behind admin access AND requires SSTI to read.
    Direct navigation here only reveals a tease — the flag file itself
    must be exfiltrated via the SSTI in /admin/preview.
    """
    return render_template("admin_flag_hint.html", username=session.get("username"))


# ── Error handlers ───────────────────────────────────────────────

@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403,
                           msg="These lands are forbidden to you.",
                           user=session.get("username")), 403


@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404,
                           msg="This realm does not exist… or does it?",
                           user=session.get("username")), 404


# ── Entry point ──────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
