from conftest import PASSWORD, get_csrf


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_metrics_exposed(client):
    client.get("/health")
    body = client.get("/metrics").get_data(as_text=True)
    assert "webmail_http_requests_total" in body
    assert "webmail_http_request_duration_seconds_bucket" in body


def test_security_headers(client):
    resp = client.get("/login")
    assert "default-src 'self'" in resp.headers["Content-Security-Policy"]
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["Cross-Origin-Embedder-Policy"] == "require-corp"


def test_inbox_requires_login(client):
    resp = client.get("/inbox")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_login_failure(client):
    token = get_csrf(client)
    resp = client.post("/login", data={"username": "alice", "password": "wrong",
                                       "csrf_token": token})
    assert resp.status_code == 401
    assert b"Invalid username or password" in resp.data


def test_login_without_csrf_rejected(client):
    resp = client.post("/login", data={"username": "alice", "password": PASSWORD})
    assert resp.status_code == 400


def test_inbox_lists_seed_messages(logged_in):
    body = logged_in.get("/inbox").get_data(as_text=True)
    assert "Welcome" in body
    assert "Quarterly report" in body


def test_search(logged_in):
    body = logged_in.get("/inbox?q=report").get_data(as_text=True)
    assert "Quarterly report" in body
    assert "Welcome" not in body


def test_search_sql_injection_is_harmless(logged_in):
    resp = logged_in.get("/inbox?q=' OR '1'='1")
    assert resp.status_code == 200
    assert "No messages." in resp.get_data(as_text=True)


def test_compose_and_read(logged_in):
    token = get_csrf(logged_in, "/compose")
    resp = logged_in.post("/compose", data={
        "to": "bob", "subject": "Hello", "body": "<script>alert(1)</script>",
        "csrf_token": token})
    assert resp.status_code == 302
    sent = logged_in.get("/sent").get_data(as_text=True)
    assert "Hello" in sent


def test_xss_is_escaped(logged_in):
    token = get_csrf(logged_in, "/compose")
    logged_in.post("/compose", data={"to": "alice", "subject": "XSS",
                                     "body": "<script>alert(1)</script>",
                                     "csrf_token": token})
    inbox = logged_in.get("/inbox?q=XSS").get_data(as_text=True)
    msg_id = inbox.split("/message/")[1].split('"')[0]
    page = logged_in.get(f"/message/{msg_id}").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


def test_unknown_recipient(logged_in):
    token = get_csrf(logged_in, "/compose")
    resp = logged_in.post("/compose", data={"to": "mallory", "subject": "x",
                                            "body": "x", "csrf_token": token})
    assert resp.status_code == 400


def test_cannot_read_other_users_mail(app, client):
    # bob sends a message to carol; alice must not be able to read it
    with app.app_context():
        from app import db
        db.send_message("bob", "carol", "Private", "secret")
        msg_id = db.list_sent("bob")[0]["id"]
    token = get_csrf(client)
    client.post("/login", data={"username": "alice", "password": PASSWORD,
                                "csrf_token": token})
    assert client.get(f"/message/{msg_id}").status_code == 404


def test_logout(logged_in):
    token = get_csrf(logged_in, "/inbox")
    resp = logged_in.post("/logout", data={"csrf_token": token})
    assert resp.status_code == 302
    assert logged_in.get("/inbox").status_code == 302


def test_mailbox_pages_are_bounded(app, logged_in):
    from app import db
    with app.app_context():
        for i in range(db.PAGE_SIZE + 10):
            db.send_message("bob", "alice", f"bulk {i}", "x")
            db.send_message("alice", "bob", f"out {i}", "x")
    for path in ("/inbox", "/sent", "/inbox?q=bulk"):
        html = logged_in.get(path).get_data(as_text=True)
        assert html.count('href="/message/') == db.PAGE_SIZE, path
        assert f"Showing the latest {db.PAGE_SIZE} messages" in html
    # newest first
    assert f"bulk {db.PAGE_SIZE + 9}" in logged_in.get("/inbox").get_data(as_text=True)


def test_search_wildcards_are_literal(logged_in):
    # "%" must not act as a wildcard that matches every message
    html = logged_in.get("/inbox?q=%25").get_data(as_text=True)
    assert 'href="/message/' not in html
