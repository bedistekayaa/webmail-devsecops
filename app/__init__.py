"""Secure Webmail - a deliberately small webmail used as the target of the
DevSecOps + Observability platform.

Features: login/logout, inbox with search, read message, compose/send,
sent folder, /health and /metrics endpoints.
"""
import os
import secrets
import time

from flask import (Flask, abort, flash, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash

from . import db
from .observability import (EMAILS_SENT, LOGIN_ATTEMPTS, get_logger,
                            init_observability)

log = get_logger()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.environ.get("DATABASE_PATH", "/data/webmail.db"),
        DEMO_PASSWORD=os.environ.get("DEMO_PASSWORD", ""),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false") == "true",
        MAX_CONTENT_LENGTH=1 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    init_observability(app)

    # ------------------------------------------------------------------ helpers
    def current_user():
        return session.get("user")

    def login_required():
        if not current_user():
            abort(redirect(url_for("login")))

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not secrets.compare_digest(sent, expected):
                log.warning("csrf_rejected", extra={"path": request.path})
                abort(400, "Invalid CSRF token")

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; "
            "base-uri 'self'"
        )
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        resp.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
        resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        resp.headers["Cache-Control"] = "no-store"
        resp.headers.pop("Server", None)
        return resp

    # ------------------------------------------------------------------- routes
    @app.get("/health")
    def health():
        db.get_db().execute("SELECT 1").fetchone()
        return {"status": "ok"}

    @app.get("/")
    def index():
        return redirect(url_for("inbox" if current_user() else "login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            user = db.get_user(username)
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user"] = username
                LOGIN_ATTEMPTS.labels(result="success").inc()
                log.info("login_success", extra={"user": username})
                return redirect(url_for("inbox"))
            LOGIN_ATTEMPTS.labels(result="failure").inc()
            log.warning("login_failed", extra={"user": username,
                                                "client_ip": request.remote_addr})
            time.sleep(0.2)  # slow down brute force a little
            flash("Invalid username or password.")
            return render_template("login.html"), 401
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        log.info("logout", extra={"user": current_user()})
        session.clear()
        return redirect(url_for("login"))

    @app.get("/inbox")
    def inbox():
        login_required()
        query = request.args.get("q", "").strip()[:100]
        messages = db.search_inbox(current_user(), query)
        return render_template("inbox.html", messages=messages, query=query,
                               folder="Inbox", page_size=db.PAGE_SIZE)

    @app.get("/sent")
    def sent():
        login_required()
        messages = db.list_sent(current_user())
        return render_template("inbox.html", messages=messages, query="",
                               folder="Sent", page_size=db.PAGE_SIZE)

    @app.get("/message/<int:message_id>")
    def message(message_id):
        login_required()
        msg = db.get_message(message_id)
        # Access control: only the sender or the recipient may read a message
        if msg is None or current_user() not in (msg["sender"], msg["recipient"]):
            log.warning("message_access_denied",
                        extra={"user": current_user(), "message_id": message_id})
            abort(404)
        return render_template("message.html", msg=msg)

    @app.route("/compose", methods=["GET", "POST"])
    def compose():
        login_required()
        if request.method == "POST":
            recipient = request.form.get("to", "").strip().lower()
            subject = request.form.get("subject", "").strip()[:200]
            body = request.form.get("body", "")[:10000]
            if not db.get_user(recipient):
                flash("Unknown recipient.")
                return render_template("compose.html"), 400
            db.send_message(current_user(), recipient, subject, body)
            EMAILS_SENT.inc()
            log.info("email_sent", extra={"user": current_user(),
                                          "recipient": recipient})
            flash("Message sent.")
            return redirect(url_for("sent"))
        return render_template("compose.html")

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404,
                               message="Not found"), 404

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400,
                               message=getattr(e, "description", "Bad request")), 400

    @app.errorhandler(500)
    def server_error(_e):
        log.error("internal_error", extra={"path": request.path})
        return render_template("error.html", code=500,
                               message="Internal error"), 500

    @app.context_processor
    def inject_user():
        return {"user": current_user()}

    return app
