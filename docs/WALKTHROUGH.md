# Integrated DevSecOps & Observability Platform: Complete Walkthrough

**Project:** Integrated platform for application security, user-experience monitoring and performance supervision
**Courses:** Application Security · Experience Monitoring & Performance Supervision
**Target application:** *Secure Webmail* (a simplified webmail written in Flask, built for this project)

This document is the single guide for the project. It:

1. summarises the requirements document (*cahier des charges*), translated into English ([Part 1](#part-1--what-the-requirements-document-asks-for));
2. proposes the architecture and toolchain, and justifies each choice ([Part 2](#part-2--architecture-and-toolchain));
3. walks through the implementation step by step, with every command and every file ([Part 3](#part-3--implementation-walkthrough));
4. says for each step how to verify it and which evidence to collect for the deliverables;
5. maps every requirement to the step that covers it ([Part 4](#part-4--requirement-traceability-matrix)).

All the files shown here are the exact contents of the `webmail-devsecops/` repository next to this document.

> **Conventions.** `host$` = command on your Windows/Linux PC, `vm$` = command on the Ubuntu test VM,
> `repo$` = command run from the root of the `webmail-devsecops/` repository (on either machine).
> Commands are written for bash (Git Bash on Windows works too).

---

## Part 1: What the requirements document asks for

### 1.1 Context and problem (translated)

Web applications are increasingly complex, distributed and interdependent. They span several
technology layers: hardware infrastructure, network, operating systems, software components,
application services and user interfaces. Each layer has its own vulnerabilities and constraints, so
securing, monitoring, maintaining them and managing incidents is hard, both **during development** and
**in operation after deployment**.

Traditional security, based on one-off audits and manual work, is no longer enough. Security must be
**automated across the whole Secure Software Development Life Cycle (SSDLC)**. At the same time, a
**monitoring infrastructure** must continuously track the health, performance and user experience of the
application.

The project therefore has to address two problems in **one integrated platform**:

* **Application Security**: automated detection and prevention of vulnerabilities in the CI/CD chain.
* **Experience monitoring & performance supervision**: watch the application at run time, measure its
  performance and detect anomalies that degrade the user experience.

The aim is to bring **DevSecOps, Application Security and Observability** together in one coherent,
automated chain.

### 1.2 General objective

Design and implement an integrated platform that **secures and monitors a web application**, built around
a **CI/CD pipeline**. The solution must make it possible to:

| # | Objective (translated) |
|---|---|
| O1 | Automate security controls during the software development cycle |
| O2 | Detect vulnerabilities in the **source code**, the **dependencies** and the **deployed application** |
| O3 | Continuously monitor the application after deployment |
| O4 | Collect and analyse technical and application metrics |
| O5 | Measure the user experience and the performance of the application |
| O6 | Detect anomalies and raise alerts when an incident occurs |
| O7 | Apply **blocking and risk-management policies** according to the criticality of the vulnerabilities found |

### 1.3 Target application

A **webmail** is the case study because it exposes several security- and performance-sensitive features
(authentication, user content, search, messaging). Students may write a simplified webmail or use an
existing one (Roundcube, SnappyMail, Proton Mail).
**Choice made here:** a purpose-built simplified webmail (Flask). We own its code, so we can
instrument it (metrics, logs, traces) and **deliberately inject vulnerabilities** for the demo. That is much
harder with Roundcube or SnappyMail (PHP code we don't maintain, with no metrics endpoint).

### 1.4 Functional architecture required

Three blocks:

| Block | Content required |
|---|---|
| B1: Development & source-code management | SAST, DAST, SCA, secret scanning, automated tests, containerisation, deployment |
| B2: Webmail running in a *test production* environment | metrics, logs, traces |
| B3: Analysis, visualisation & alerting | dashboards, anomaly detection, reports |

The chain must be **triggered automatically by changes to the Git repository**, in particular **commits,
Pull Requests and updates of the `main` branch**.

### 1.5 Functional requirements

| ID | Requirement (translated) |
|---|---|
| F1 | Integration with the source-code repository |
| F2 | Static analysis of the source code (SAST) |
| F3 | Software dependency analysis (SCA) |
| F4 | Secret detection (secret scanning) |
| F5 | Dynamic analysis of the application (DAST) |
| F6 | Vulnerability and risk management |
| F7 | Automatic decision rules |
| F8 | Infrastructure supervision |
| F9 | Application monitoring |
| F10 | Log centralisation and analysis |
| F11 | Supervision dashboards |
| F12 | Alerting and incident management |
| F13 | Both modules must work in one coherent, automated environment |

### 1.6 Validation and demonstration scenario (must be shown live)

| ID | Step |
|---|---|
| S1 | Deliberately introduce a vulnerability in the webmail source code |
| S2 | Commit it to the Git repository |
| S3 | The pipeline is triggered automatically |
| S4 | The SAST analysis runs |
| S5 | The vulnerability is detected and classified |
| S6 | A report is generated and the defined blocking policy is applied |
| S7 | The application is deployed to a test environment |
| S8 | A DAST scan is run with **OWASP ZAP** |
| S9 | The webmail is deployed and an artificial load is generated with **k6 or JMeter** |
| S10 | CPU, RAM and response-time metrics are observed and visualised in **Grafana** |

### 1.7 Expected deliverables

| ID | Deliverable |
|---|---|
| D1 | Technical architecture (+ justification) |
| D2 | Pipeline configuration files and tool integration |
| D3 | SAST, DAST, SCA and secret-scanning configuration |
| D4 | Configuration of the collectors, metrics, logs and traces |
| D5 | Security, availability and performance dashboards |
| D6 | Triggering (alert) rules and a demonstration of the notifications |
| D7 | Documentation of the architecture, choices, configurations and results |
| D8 | Practical presentation of the validation scenarios |

> **Important (from the document):** the two parts (security and monitoring) **must be integrated in a
> common architecture**. They must not be two independent projects.

### 1.8 Grading

The requirements document **does not state any grading scheme or weighting**. Treat every deliverable
D1–D8 and the full validation scenario S1–S10 as mandatory, and make the integration between the two
parts visible: Part 2 explains how this design does that.

---

## Part 2: Architecture and toolchain

### 2.1 Overview

```
 Developer ──git push / PR──▶ GitHub repository (main protected)
                                   │ triggers
                                   ▼
 ┌──────────────────────── GitHub Actions: DevSecOps pipeline ──────────────────────────┐
 │  GitHub-hosted runners (every push and PR)                                            │
 │   tests (pytest) ─┐                                                                   │
 │   Gitleaks ───────┤                                                                   │
 │   Semgrep (SAST) ─┼──▶ security/gate.sh "code"  ──▶ PASS / BLOCK + report + PR comment│
 │   Trivy fs (SCA,  │        (blocking policy by severity)                               │
 │   IaC, SBOM) ─────┘                                                                   │
 │  Self-hosted runner on the test VM (main only)                                        │
 │   docker build ─▶ Trivy image ─▶ gate "image" ─▶ docker compose up (test env)          │
 │   ─▶ OWASP ZAP baseline ─▶ gate "dast" ─▶ k6 load test (performance gate)              │
 │   always: push security metrics ─────────────────────────────┐                        │
 └──────────────────────────────────────────────────────────────┼────────────────────────┘
                                                                 ▼
 ┌──────────────────────────── Test VM: Docker Compose "webmail" ────────────────────────┐
 │  webmail (Flask+gunicorn) ── /metrics ──▶ Prometheus ◀── node-exporter (host)         │
 │      │  JSON logs (stdout)                   ▲  ▲  ◀── cAdvisor (containers)           │
 │      │  OTLP traces ──▶ Tempo                │  └── blackbox-exporter (availability)   │
 │      ▼                                       │  ◀── Pushgateway ◀── CI security results│
 │  Alloy ──▶ Loki                              │  ◀── k6 (remote write, load tests)      │
 │                                              ▼                                         │
 │                    Grafana (Security / Availability / Performance dashboards)          │
 │                    Prometheus rules ──▶ Alertmanager ──▶ e-mail ──▶ Mailpit            │
 └────────────────────────────────────────────────────────────────────────────────────────┘
```

**How the two parts are integrated:** the scanners' results go through the *same* metrics pipeline
(Pushgateway → Prometheus), the *same* dashboards (Grafana "Security") and the *same* alerting path
(Alertmanager → e-mail) as the run-time monitoring. A blocked pipeline and a brute-force attack on the
login page both reach the security team by the same route.

### 2.2 Toolchain and justification

| Need | Tool chosen | Why this tool | Alternatives considered |
|---|---|---|---|
| Source repo & trigger (F1) | **GitHub** + **GitHub Actions** | Free and hosted. Triggers on push, PR and `main` natively. Branch protection turns the gate into a merge blocker. Free hosted runners for the scans, plus a self-hosted runner for the test environment | GitLab CI (needs a self-hosted GitLab or SaaS quota), Jenkins (more set-up work) |
| Target app | **Flask webmail** (Python) | Small enough to understand fully, easy to instrument, and easy to inject classic flaws into (SQLi, XSS, secrets) | Roundcube, SnappyMail (PHP; no built-in metrics or traces) |
| Unit tests | **pytest + pytest-cov** | Standard in Python. The tests also check security behaviour (CSRF, XSS escaping, access control, SQLi) | unittest |
| SAST (F2) | **Semgrep** + **custom rules** | Fast, free, readable YAML rules. We write webmail-specific rules (SQLi, SSTI, hard-coded key...) and add the `p/python`, `p/flask` and `p/owasp-top-ten` rulesets. JSON and SARIF output | SonarQube (heavy server), Bandit (Python only, no custom pattern language), CodeQL (slow, private repos need GHAS) |
| SCA (F3) | **Trivy** (`fs` mode) | Finds CVEs in `requirements.txt`. The same tool also scans the Dockerfile and compose file (IaC misconfigurations), the built image (OS packages), and generates a CycloneDX **SBOM** | OWASP Dependency-Check (slow, Java), pip-audit (Python only), Snyk (account needed) |
| Secret scanning (F4) | **Gitleaks** | Scans the **entire Git history**, not only HEAD. Large default rule set, allow-list file | TruffleHog, GitHub secret scanning (only on public repos/GHAS) |
| DAST (F5) | **OWASP ZAP** (baseline scan) | Required by the document. Runs in Docker against the deployed test environment. Outputs JSON and HTML | Burp Suite (commercial), Nikto |
| Risk management & decision rules (F6, F7) | **`security/gate.sh`** + `.trivyignore.yaml` | One normalised severity scale (critical/high/medium/low) across 4 tools. An explicit, versioned blocking policy. Accepted risks are documented with a justification. Writes a Markdown report and metrics | DefectDojo (good, but another big server to run) |
| Containerisation | **Docker**, **Docker Compose** | Same artefact from CI to test. Compose describes the whole test environment as code | Kubernetes (overkill for one VM) |
| Infrastructure supervision (F8) | **node-exporter**, **cAdvisor** | Host CPU, RAM, disk and network, plus per-container CPU and RAM (what S10 asks for) | Zabbix, Netdata |
| Application monitoring (F9) | **prometheus_client** in the app, **Prometheus**, **blackbox-exporter** | RED metrics (Rate, Errors, Duration) as histograms, so we get p95/p99. Business and security counters (logins, e-mails). Black-box probes measure availability as users see it | Datadog, New Relic (SaaS, paid) |
| Traces (B2) | **OpenTelemetry SDK** → **Tempo** | Vendor-neutral standard. Automatic Flask instrumentation. Trace IDs are written in the logs, so you can jump from logs to traces | Jaeger (also fine; Tempo integrates natively with Grafana and Loki) |
| Logs (F10) | **Grafana Alloy** → **Loki** | Alloy collects every container's stdout via the Docker API. The app logs JSON, so `level` and `event` become searchable labels. Promtail is end-of-life, and Alloy is its successor | ELK/OpenSearch (much more RAM) |
| Dashboards (F11, D5) | **Grafana** (provisioned as code) | One UI for metrics, logs, traces and security results. Data sources and dashboards are versioned in Git | Kibana |
| Alerting (F12, D6) | **Prometheus rules** → **Alertmanager** → e-mail → **Mailpit** | Thresholds, anomaly detection (z-score) and security alerts. Routing by team, grouping, inhibition. Mailpit captures the e-mails locally, so the notification demo works with no external account | Grafana alerting, Slack/Discord webhooks (easy to add as another receiver) |
| Load testing (S9) | **k6** | Scripted in JS, with pass/fail thresholds (it acts as a performance gate). Streams metrics to Prometheus, so the load shows up in Grafana next to CPU and RAM | JMeter (heavier, GUI-based) |

### 2.3 Security policy (decision rules)

The policy lives in `security/gate.sh` and is applied at three stages:

| Stage | When | Inputs |
|---|---|---|
| `code` | every push and every PR | Gitleaks, Semgrep, Trivy fs |
| `image` | `main`, after `docker build` | Trivy image |
| `dast` | `main`, after deployment | OWASP ZAP |

| Normalised severity | Gitleaks | Semgrep | Trivy | ZAP | Decision |
|---|---|---|---|---|---|
| **critical** | any secret | `CRITICAL` | `CRITICAL` | — | **BLOCK** |
| **high** | — | `ERROR` / `HIGH` | `HIGH` *with a fixed version* | High (riskcode 3) | **BLOCK** |
| **medium** | — | `WARNING` / `MEDIUM` | `MEDIUM`, and `HIGH` *without a fix* (accepted risk) | Medium | WARN (report, dashboard) |
| **low** | — | `INFO` / `LOW` | `LOW` / `UNKNOWN` | Low | WARN |

* Thresholds can be changed without editing code: `MAX_CRITICAL`, `MAX_HIGH`, `BLOCK_ON_SECRETS`, and
  `GATE_MODE=audit` (report only).
* **Risk acceptance:** a CVE that has no fix cannot be patched, so it does not block, but it stays visible
  and counted. A specific CVE can be accepted in `.trivyignore.yaml`, with a justification and a review date.
* **Enforcement:** on PRs, the `Security gate (code)` check is *required* by branch protection, so a
  vulnerable PR **cannot be merged**. On `main`, a failed gate stops the job before deployment.
* **Visibility:** every run produces a report in the job summary, a PR comment, downloadable artefacts,
  and metrics for Grafana. A `SecurityGateBlocked` alert e-mails the security team.

### 2.4 Environments and ports

| Machine | Role |
|---|---|
| Your PC | Git client, browser (and optionally a local copy of the stack via Docker Desktop) |
| **Test VM**: Ubuntu Server 24.04, 4 vCPU, 8 GB RAM, 40 GB disk | Docker + self-hosted GitHub runner + test environment |

| Service | Port (on the VM) | Exposure |
|---|---|---|
| Webmail | 8000 | `APP_BIND` (default 0.0.0.0) |
| Grafana | 3000 | `ADMIN_BIND` (default 127.0.0.1) |
| Mailpit UI | 8025 | `ADMIN_BIND` |
| Prometheus | 9090 | 127.0.0.1 only |
| Alertmanager | 9093 | 127.0.0.1 only |
| Pushgateway | 9091 | 127.0.0.1 only (the runner pushes locally) |
| Loki, Tempo, Alloy, exporters | — | internal Docker network `webmail-net` only |

Reach the 127.0.0.1 ports from your PC with an SSH tunnel:
`host$ ssh -L 3000:localhost:3000 -L 9090:localhost:9090 -L 9093:localhost:9093 -L 8025:localhost:8025 user@VM_IP`.
On an isolated host-only lab network you may instead set `ADMIN_BIND=0.0.0.0`.

### 2.5 Repository layout

```
webmail-devsecops/
├── app/                         Flask webmail
│   ├── __init__.py              routes, CSRF, security headers
│   ├── db.py                    SQLite, parameterized queries
│   ├── observability.py         Prometheus metrics, JSON logs, OpenTelemetry
│   ├── templates/*.html
│   └── static/style.css
├── tests/                       pytest suite (functional + security tests)
├── wsgi.py  requirements*.txt  pytest.ini
├── Dockerfile  .dockerignore  docker-compose.yml
├── monitoring/
│   ├── prometheus/{prometheus.yml, alert.rules.yml}
│   ├── alertmanager/alertmanager.yml
│   ├── blackbox/blackbox.yml
│   ├── loki/loki-config.yml
│   ├── alloy/config.alloy
│   ├── tempo/tempo.yml
│   └── grafana/{provisioning/…, dashboards/*.json}
├── security/
│   ├── gate.sh                  blocking policy
│   ├── semgrep/webmail-rules.yml
│   └── zap/zap-rules.tsv
├── .gitleaks.toml  .trivyignore.yaml  .semgrepignore
├── .github/workflows/devsecops.yml  .github/actionlint.yaml
├── load/k6-load.js
├── docs/evidence/               screenshots & reports for the deliverables
├── .env.example  .gitignore  .gitattributes  README.md
```

---

## Part 3: Implementation walkthrough

### Step 0: Prerequisites

| On | Install |
|---|---|
| PC | Git, a GitHub account, a browser, an SSH client. Optional: Python 3.12+, Docker Desktop (to test locally) |
| VM | Ubuntu Server 24.04 LTS (installed in step 1) |

**Verify:** `host$ git --version` and `host$ ssh -V` print versions.

### Step 1: Prepare the test VM

1. Create a VM (VirtualBox, VMware or Hyper-V) with **4 vCPU, 8 GB RAM, 40 GB disk**, Ubuntu Server
   24.04. Use a *bridged* or *host-only + NAT* network so your PC can reach it, and enable OpenSSH
   during installation. Write down its IP (`ip -4 a`).
2. Install Docker Engine, the Compose plugin and the tools the pipeline uses:

```bash
vm$ sudo apt-get update && sudo apt-get install -y ca-certificates curl git jq rsync
vm$ sudo install -m 0755 -d /etc/apt/keyrings
vm$ sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
vm$ echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list
vm$ sudo apt-get update && sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
vm$ sudo usermod -aG docker $USER && newgrp docker
```

3. Basic hardening of the host (it *is* part of the attack surface):

```bash
vm$ sudo ufw allow OpenSSH && sudo ufw allow 8000/tcp && sudo ufw --force enable
vm$ sudo apt-get install -y unattended-upgrades
```

> Docker publishes ports through its own iptables rules, which bypass ufw. That is why the admin
> ports are bound to `127.0.0.1` in `docker-compose.yml` and reached through an SSH tunnel.

**Verify:** `vm$ docker run --rm hello-world` prints "Hello from Docker!", and `vm$ docker compose version` works.
**Evidence:** screenshot of `docker version` and `docker compose version` → `docs/evidence/01-vm-docker.png`.

> **What this project actually used:** no separate VM. The test host was **WSL 2 Ubuntu** on the Windows
> laptop, with Docker Desktop's WSL integration as the Docker engine. It works the same way for the pipeline
> (the runner calls `docker` and `docker compose`), with two differences: cAdvisor only sees the root cgroup,
> so the per-container CPU/RAM panels stay empty (host CPU/RAM from node-exporter work), and the ports are
> published on the Windows host, so `http://localhost:3000` etc. open directly in the Windows browser.

### Step 2: Create the repository

```bash
repo$ mkdir webmail-devsecops && cd webmail-devsecops
repo$ git init -b main
repo$ mkdir -p app/templates app/static tests monitoring security .github/workflows load docs/evidence
```

Create the Git housekeeping files first, so that secrets and build output never get committed.

`.gitignore`:
```text
# Python
__pycache__/
*.py[cod]
.venv/
venv/
.pytest_cache/
.coverage
coverage.xml
htmlcov/

# Secrets / local config
.env
*.pem
*.key

# Scan & test outputs
reports/
*.sarif

# Editors / OS
.vscode/
.idea/
.DS_Store
Thumbs.db
```

`.gitattributes` (forces LF line endings, so `gate.sh` runs on Linux even when edited on Windows):
```text
* text=auto eol=lf
*.png binary
*.docx binary
```

`.env.example` (template only; the real `.env` is git-ignored, and CI generates it from secrets):
```text
# Copy to .env and change every value:  cp .env.example .env
# In CI the deploy job writes .env from GitHub Actions secrets.

# Flask session signing key - generate with: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=change-me
# Password of the demo accounts alice / bob / carol
DEMO_PASSWORD=change-me
# Grafana "admin" password
GF_ADMIN_PASSWORD=change-me

# Interface the webmail listens on (0.0.0.0 = reachable from your host)
APP_BIND=0.0.0.0
# Interface for Grafana and Mailpit. Keep 127.0.0.1 and use an SSH tunnel, or
# set 0.0.0.0 on an isolated lab VM (host-only network) to open them directly.
ADMIN_BIND=127.0.0.1
# Image tag (CI sets it to the commit SHA)
IMAGE_TAG=local
```

`README.md`:
````markdown
# Secure Webmail: DevSecOps + Observability platform

An integrated platform that secures and monitors a small Flask webmail
across its whole lifecycle:

* **Build time (DevSecOps)**: GitHub Actions runs unit tests, secret scanning (Gitleaks),
  SAST (Semgrep with custom rules), SCA, IaC and image scanning (Trivy, with an SBOM) and
  DAST (OWASP ZAP). A policy gate (`security/gate.sh`) classifies the findings
  and blocks the pipeline based on their severity.
* **Run time (Observability)**: Prometheus (app, host, container and probe metrics),
  Loki + Alloy (logs), Tempo + OpenTelemetry (traces), Grafana dashboards,
  Alertmanager with e-mail notifications captured by Mailpit, and k6 load tests.
* **One architecture**: scan results are pushed to the Pushgateway, so security
  findings show up in the same Grafana and Alertmanager used for operations.

The full step-by-step guide (architecture, commands, checks, evidence and the
requirement traceability matrix) is in `../WALKTHROUGH.md`.

## Quick start (local)

```bash
cp .env.example .env            # then edit the three passwords
docker compose up -d --build
# Webmail     http://localhost:8000   (alice / bob / carol + DEMO_PASSWORD)
# Grafana     http://localhost:3000   (admin + GF_ADMIN_PASSWORD)
# Prometheus  http://localhost:9090
# Alertmanager http://localhost:9093
# Mailpit     http://localhost:8025   (alert e-mails)
```

## Layout

| Path | Content |
|------|---------|
| `app/`, `wsgi.py` | Flask webmail (metrics, JSON logs, OTel traces) |
| `tests/` | pytest suite |
| `Dockerfile`, `docker-compose.yml` | container + test environment |
| `monitoring/` | Prometheus, alert rules, Alertmanager, Loki, Alloy, Tempo, Blackbox, Grafana provisioning & dashboards |
| `security/` | Semgrep rules, ZAP rules, `gate.sh` blocking policy |
| `.gitleaks.toml`, `.trivyignore.yaml` | scanner configuration / risk-acceptance register |
| `.github/workflows/devsecops.yml` | CI/CD pipeline |
| `load/k6-load.js` | load-test scenario |
| `docs/evidence/` | screenshots and reports collected for the deliverables |
````

**Verify:** `repo$ git status` shows the files and `git branch --show-current` prints `main`.

### Step 3: The webmail application

The webmail has login and logout, an inbox with search, message reading with access control, compose
and send, and a "Sent" folder. Security controls are built in: hashed passwords, CSRF tokens on every
POST, auto-escaping (XSS), parameterized SQL, strict security headers and CSP, `HttpOnly`/`SameSite`
cookies, size limits, and an authorisation check on messages. It also exposes `/health` and `/metrics`.

`requirements.txt` / `requirements-dev.txt` (pinned versions, so the SCA results can be reproduced):
```text
flask==3.1.3
werkzeug==3.1.9
gunicorn==27.0.1
prometheus-client==0.26.0
opentelemetry-sdk==1.46.1
opentelemetry-exporter-otlp-proto-http==1.46.1
opentelemetry-instrumentation-flask==0.67b1
```
```text
-r requirements.txt
pytest==9.2.0
pytest-cov==7.1.0
```

`app/__init__.py`: application factory, routes and security controls:
```python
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
```

`app/db.py`: data access, **every query is parameterized**:
```python
"""SQLite data access. Every query is parameterized (no string building)."""
import os
import sqlite3

from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender TEXT NOT NULL REFERENCES users(username),
    recipient TEXT NOT NULL REFERENCES users(username),
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Mailbox listings filter on one user and sort by id: index both folders.
CREATE INDEX IF NOT EXISTS idx_messages_recipient ON messages(recipient, id);
CREATE INDEX IF NOT EXISTS idx_messages_sender ON messages(sender, id);
"""

# A mailbox page shows the latest PAGE_SIZE messages, so the cost of a page
# does not grow with the size of the mailbox.
PAGE_SIZE = 50

DEMO_USERS = ("alice", "bob", "carol")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    password = current_app.config["DEMO_PASSWORD"]
    if password:
        for name in DEMO_USERS:
            conn.execute(
                "INSERT OR IGNORE INTO users (username, password_hash) VALUES (?, ?)",
                (name, generate_password_hash(password)),
            )
        if conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO messages (sender, recipient, subject, body) VALUES (?, ?, ?, ?)",
                ("bob", "alice", "Welcome", "Welcome to Secure Webmail, Alice!"),
            )
            conn.execute(
                "INSERT INTO messages (sender, recipient, subject, body) VALUES (?, ?, ?, ?)",
                ("carol", "alice", "Quarterly report", "The report is ready for review."),
            )
    conn.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    db_dir = os.path.dirname(app.config["DATABASE"])
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    with app.app_context():
        init_db()


def get_user(username):
    return get_db().execute(
        "SELECT username, password_hash FROM users WHERE username = ?", (username,)
    ).fetchone()


def search_inbox(username, query=""):
    conn = get_db()
    if query:
        # Parameterized query; % and _ typed by the user are matched literally.
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{escaped}%"
        return conn.execute(
            "SELECT id, sender, recipient, subject, created_at FROM messages "
            "WHERE recipient = ? AND (subject LIKE ? ESCAPE '\\' OR body LIKE ? ESCAPE '\\') "
            "ORDER BY id DESC LIMIT ?",
            (username, like, like, PAGE_SIZE),
        ).fetchall()
    return conn.execute(
        "SELECT id, sender, recipient, subject, created_at FROM messages "
        "WHERE recipient = ? ORDER BY id DESC LIMIT ?",
        (username, PAGE_SIZE),
    ).fetchall()


def list_sent(username):
    return get_db().execute(
        "SELECT id, sender, recipient, subject, created_at FROM messages "
        "WHERE sender = ? ORDER BY id DESC LIMIT ?",
        (username, PAGE_SIZE),
    ).fetchall()


def get_message(message_id):
    return get_db().execute(
        "SELECT id, sender, recipient, subject, body, created_at FROM messages WHERE id = ?",
        (message_id,),
    ).fetchone()


def send_message(sender, recipient, subject, body):
    conn = get_db()
    conn.execute(
        "INSERT INTO messages (sender, recipient, subject, body) VALUES (?, ?, ?, ?)",
        (sender, recipient, subject, body),
    )
    conn.commit()
```

`app/observability.py`: metrics, JSON logs with `trace_id`, and OpenTelemetry tracing:
```python
"""Metrics (Prometheus), structured JSON logs (-> Loki) and traces
(OpenTelemetry -> Tempo) for the webmail."""
import json
import logging
import os
import sys
import time

from flask import Response, g, request
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Histogram,
                               generate_latest)

try:  # tracing is optional: the app still runs if OTel is not installed
    from opentelemetry import trace
except ImportError:  # pragma: no cover
    trace = None

# ------------------------------------------------------------------- metrics
REQUESTS = Counter(
    "webmail_http_requests_total", "HTTP requests",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "webmail_http_request_duration_seconds", "HTTP request latency",
    ["endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
LOGIN_ATTEMPTS = Counter(
    "webmail_login_attempts_total", "Login attempts", ["result"],
)
EMAILS_SENT = Counter("webmail_emails_sent_total", "Emails sent")


# ---------------------------------------------------------------------- logs
_STD_ATTRS = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message"}


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": record.getMessage(),
        }
        entry.update({k: v for k, v in vars(record).items() if k not in _STD_ATTRS})
        if trace is not None:
            ctx = trace.get_current_span().get_span_context()
            if ctx.is_valid:
                entry["trace_id"] = format(ctx.trace_id, "032x")
        return json.dumps(entry, default=str)


def get_logger():
    logger = logging.getLogger("webmail")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))
        logger.propagate = False
    return logger


# -------------------------------------------------------------------- traces
def _init_tracing(app):
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
    if not endpoint or trace is None:
        return
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import \
        OTLPSpanExporter
    from opentelemetry.instrumentation.flask import FlaskInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(resource=Resource.create(
        {"service.name": os.environ.get("OTEL_SERVICE_NAME", "webmail")}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    FlaskInstrumentor().instrument_app(app, excluded_urls="metrics,health")


def init_observability(app):
    log = get_logger()
    _init_tracing(app)

    @app.before_request
    def _start_timer():
        g.start_time = time.perf_counter()

    @app.after_request
    def _record(resp):
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        if endpoint != "/metrics":
            elapsed = time.perf_counter() - g.get("start_time", time.perf_counter())
            LATENCY.labels(endpoint=endpoint).observe(elapsed)
            REQUESTS.labels(request.method, endpoint, resp.status_code).inc()
            if endpoint != "/health":
                log.info("http_request", extra={
                    "method": request.method, "path": request.path,
                    "status": resp.status_code,
                    "duration_ms": round(elapsed * 1000, 2),
                })
        return resp

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
```

`wsgi.py`:
```python
"""Gunicorn entry point: gunicorn wsgi:app"""
from app import create_app

app = create_app()
```

Templates (Jinja2 auto-escapes everything; no `|safe` anywhere):

`app/templates/base.html`
```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Secure Webmail</title>
  <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
  <header>
    <strong>Secure Webmail</strong>
    {% if user %}
    <nav>
      <a href="{{ url_for('inbox') }}">Inbox</a>
      <a href="{{ url_for('sent') }}">Sent</a>
      <a href="{{ url_for('compose') }}">Compose</a>
      <form method="post" action="{{ url_for('logout') }}" class="inline">
        <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
        <button type="submit">Logout ({{ user }})</button>
      </form>
    </nav>
    {% endif %}
  </header>
  <main>
    {% for msg in get_flashed_messages() %}<p class="flash">{{ msg }}</p>{% endfor %}
    {% block content %}{% endblock %}
  </main>
</body>
</html>
```
`app/templates/login.html`
```html
{% extends "base.html" %}
{% block content %}
<h1>Sign in</h1>
<form method="post" action="{{ url_for('login') }}">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <label>Username <input name="username" autocomplete="username" required></label>
  <label>Password <input name="password" type="password" autocomplete="current-password" required></label>
  <button type="submit">Login</button>
</form>
{% endblock %}
```
`app/templates/inbox.html`
```html
{% extends "base.html" %}
{% block content %}
<h1>{{ folder }}</h1>
{% if folder == "Inbox" %}
<form method="get" action="{{ url_for('inbox') }}">
  <input name="q" value="{{ query }}" placeholder="Search mail" maxlength="100">
  <button type="submit">Search</button>
</form>
{% endif %}
<table>
  <thead><tr><th>From</th><th>To</th><th>Subject</th><th>Date</th></tr></thead>
  <tbody>
  {% for m in messages %}
    <tr>
      <td>{{ m.sender }}</td><td>{{ m.recipient }}</td>
      <td><a href="{{ url_for('message', message_id=m.id) }}">{{ m.subject }}</a></td>
      <td>{{ m.created_at }}</td>
    </tr>
  {% else %}
    <tr><td colspan="4">No messages.</td></tr>
  {% endfor %}
  </tbody>
</table>
{% if messages|length >= page_size %}<p class="hint">Showing the latest {{ page_size }} messages.</p>{% endif %}
{% endblock %}
```
`app/templates/message.html`
```html
{% extends "base.html" %}
{% block content %}
<h1>{{ msg.subject }}</h1>
<p><strong>From:</strong> {{ msg.sender }} &nbsp; <strong>To:</strong> {{ msg.recipient }} &nbsp; <strong>Date:</strong> {{ msg.created_at }}</p>
<pre class="body">{{ msg.body }}</pre>
{% endblock %}
```
`app/templates/compose.html`
```html
{% extends "base.html" %}
{% block content %}
<h1>Compose</h1>
<form method="post" action="{{ url_for('compose') }}">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <label>To <input name="to" required></label>
  <label>Subject <input name="subject" maxlength="200" required></label>
  <label>Message <textarea name="body" rows="8" maxlength="10000"></textarea></label>
  <button type="submit">Send</button>
</form>
{% endblock %}
```
`app/templates/error.html`
```html
{% extends "base.html" %}
{% block content %}
<h1>Error {{ code }}</h1>
<p>{{ message }}</p>
{% endblock %}
```
`app/static/style.css` (an external stylesheet, because the CSP forbids inline styles):
```css
body { font-family: system-ui, sans-serif; margin: 0; color: #1d1d1f; }
header { display: flex; justify-content: space-between; align-items: center; padding: .75rem 1.5rem; background: #1f3a5f; color: #fff; }
header a, header button { color: #fff; margin-left: 1rem; background: none; border: 0; cursor: pointer; font: inherit; }
main { max-width: 900px; margin: 1.5rem auto; padding: 0 1rem; }
label { display: block; margin: .5rem 0; }
input, textarea { width: 100%; padding: .4rem; box-sizing: border-box; }
table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
th, td { text-align: left; padding: .4rem; border-bottom: 1px solid #ddd; }
.flash { background: #fff4ce; padding: .5rem; }
.inline { display: inline; }
.body { white-space: pre-wrap; background: #f6f6f6; padding: 1rem; }
.hint { color: #666; font-size: .9rem; }
```

Tests. `pytest.ini`:
```ini
[pytest]
testpaths = tests
pythonpath = . tests
addopts = -q
```
`tests/conftest.py`:
```python
import re

import pytest

from app import create_app

PASSWORD = "test-only-password"


@pytest.fixture()
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE": str(tmp_path / "test.db"),
        "DEMO_PASSWORD": PASSWORD,
    })


@pytest.fixture()
def client(app):
    return app.test_client()


def get_csrf(client, path="/login"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


@pytest.fixture()
def logged_in(client):
    token = get_csrf(client)
    resp = client.post("/login", data={"username": "alice", "password": PASSWORD,
                                       "csrf_token": token})
    assert resp.status_code == 302
    return client
```
`tests/test_app.py`: functional **and** security tests (CSRF, XSS escaping, SQL injection, access control):
```python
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
```

Run the tests and the app locally:

```bash
repo$ python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
repo$ pip install -r requirements-dev.txt
repo$ pytest --cov=app --cov-report=term-missing
repo$ DEMO_PASSWORD=demo DATABASE_PATH=./local.db flask --app wsgi run   # http://127.0.0.1:5000
```

**Verify:** all 16 tests pass (coverage ≈ 95 %). You can log in as `alice` with the demo password, send a
mail to `bob`, and `http://127.0.0.1:5000/metrics` shows `webmail_http_requests_total`.
**Evidence:** pytest output → `docs/evidence/03-pytest.png`. Screenshots of the inbox and the compose page.

### Step 4: Containerisation

`Dockerfile`: a `python:3.13-slim` base with the latest Debian security patches applied (`apt-get upgrade`), a
non-root user, a health check, and a single gunicorn worker with threads (so that `prometheus_client` stays in
single-process mode). Python 3.13 is used because the 3.12 image ships an old `setuptools` that Trivy flags as a
HIGH CVE with a fix:
```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv

# Apply the latest Debian security patches (fixes OS CVEs reported by Trivy)
RUN apt-get update  && apt-get upgrade -y --no-install-recommends  && rm -rf /var/lib/apt/lists/*

# Unprivileged user; /data holds the SQLite database (mounted volume)
RUN groupadd --system --gid 10001 webmail \
 && useradd --system --uid 10001 --gid webmail --no-create-home webmail \
 && mkdir -p /data && chown webmail:webmail /data

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY app ./app
COPY wsgi.py .

USER webmail
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status==200 else 1)"

# 1 worker + threads keeps prometheus_client in single-process mode
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--worker-class", "gthread", \
     "--workers", "1", "--threads", "8", "wsgi:app"]
```

`.dockerignore` (keeps tests, scans and secrets out of the image):
```text
.git
.github
.venv
__pycache__
*.pyc
.pytest_cache
.coverage
tests
reports
monitoring
security
load
docs
.env
```

```bash
repo$ docker build -t webmail:local .
repo$ docker run --rm -p 8000:8000 -e SECRET_KEY=dev -e DEMO_PASSWORD=demo webmail:local
```

**Verify:** `curl localhost:8000/health` returns `{"status":"ok"}`, and `docker inspect webmail:local --format '{{.Config.User}}'` prints `webmail`.

### Step 5: Test environment and observability stack (Docker Compose)

`docker-compose.yml` runs the application **and** the whole observability stack on one network
(`webmail-net`). The webmail container is hardened: read-only root filesystem, every capability dropped,
`no-new-privileges`, CPU and memory limits:
```yaml
# Test environment: Webmail + full observability stack (metrics, logs, traces,
# alerting) + Pushgateway for security-scan results.
name: webmail

services:
  # ------------------------------------------------------------ application
  webmail:
    build: .
    image: webmail:${IMAGE_TAG:-local}
    container_name: webmail-app
    restart: unless-stopped
    environment:
      SECRET_KEY: ${SECRET_KEY:?set SECRET_KEY in .env}
      DEMO_PASSWORD: ${DEMO_PASSWORD:?set DEMO_PASSWORD in .env}
      DATABASE_PATH: /data/webmail.db
      OTEL_EXPORTER_OTLP_ENDPOINT: http://tempo:4318
      OTEL_SERVICE_NAME: webmail
    ports:
      - "${APP_BIND:-0.0.0.0}:8000:8000"
    volumes:
      - webmail-data:/data
    read_only: true
    tmpfs: [/tmp]
    security_opt: ["no-new-privileges:true"]
    cap_drop: [ALL]
    deploy:
      resources:
        # Sized by load test: one login (scrypt) costs ~113 ms of CPU, and with
        # 1 CPU the 20-user k6 test saturated it (p95 1.5 s). 2 CPUs: p95 174 ms.
        limits: {cpus: "2.0", memory: 512M}
    labels:
      logging: "alloy"

  # ---------------------------------------------------------------- metrics
  prometheus:
    image: prom/prometheus:v3.5.0
    container_name: prometheus
    restart: unless-stopped
    command:
      - --config.file=/etc/prometheus/prometheus.yml
      - --storage.tsdb.retention.time=15d
      - --web.enable-remote-write-receiver   # k6 pushes load-test metrics here
      - --web.enable-lifecycle
    volumes:
      - ./monitoring/prometheus:/etc/prometheus:ro
      - prometheus-data:/prometheus
    ports:
      - "127.0.0.1:9090:9090"

  alertmanager:
    image: prom/alertmanager:v0.28.1
    container_name: alertmanager
    restart: unless-stopped
    command: [--config.file=/etc/alertmanager/alertmanager.yml]
    volumes:
      - ./monitoring/alertmanager:/etc/alertmanager:ro
    ports:
      - "127.0.0.1:9093:9093"

  pushgateway:
    image: prom/pushgateway:v1.11.1
    container_name: pushgateway
    restart: unless-stopped
    ports:
      - "127.0.0.1:9091:9091"   # CI runner on the same host pushes scan results

  node-exporter:
    image: prom/node-exporter:v1.9.1
    container_name: node-exporter
    restart: unless-stopped
    command:
      - --path.procfs=/host/proc
      - --path.sysfs=/host/sys
      - --collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)
    volumes:
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro

  cadvisor:
    image: gcr.io/cadvisor/cadvisor:v0.52.1
    container_name: cadvisor
    restart: unless-stopped
    privileged: true
    devices: [/dev/kmsg]
    command: [--docker_only=true, --housekeeping_interval=10s]
    volumes:
      - /:/rootfs:ro
      - /var/run:/var/run:ro
      - /sys:/sys:ro
      - /var/lib/docker/:/var/lib/docker:ro

  blackbox-exporter:
    image: prom/blackbox-exporter:v0.27.0
    container_name: blackbox-exporter
    restart: unless-stopped
    command: [--config.file=/etc/blackbox/blackbox.yml]
    volumes:
      - ./monitoring/blackbox:/etc/blackbox:ro

  # ------------------------------------------------------------------- logs
  loki:
    image: grafana/loki:3.5.3
    container_name: loki
    restart: unless-stopped
    command: [-config.file=/etc/loki/loki-config.yml]
    volumes:
      - ./monitoring/loki/loki-config.yml:/etc/loki/loki-config.yml:ro
      - loki-data:/loki

  alloy:
    image: grafana/alloy:v1.10.0
    container_name: alloy
    restart: unless-stopped
    command: [run, /etc/alloy/config.alloy, --server.http.listen-addr=0.0.0.0:12345]
    volumes:
      - ./monitoring/alloy/config.alloy:/etc/alloy/config.alloy:ro
      - /var/run/docker.sock:/var/run/docker.sock:ro

  # ----------------------------------------------------------------- traces
  tempo:
    image: grafana/tempo:2.8.1
    container_name: tempo
    restart: unless-stopped
    user: "0"   # named volume is root-owned; lab simplification
    command: [-config.file=/etc/tempo/tempo.yml]
    volumes:
      - ./monitoring/tempo/tempo.yml:/etc/tempo/tempo.yml:ro
      - tempo-data:/var/tempo

  # -------------------------------------------------------- visualisation
  grafana:
    image: grafana/grafana:12.1.0
    container_name: grafana
    restart: unless-stopped
    environment:
      GF_SECURITY_ADMIN_USER: admin
      GF_SECURITY_ADMIN_PASSWORD: ${GF_ADMIN_PASSWORD:?set GF_ADMIN_PASSWORD in .env}
      GF_USERS_ALLOW_SIGN_UP: "false"
      GF_AUTH_ANONYMOUS_ENABLED: "false"
    volumes:
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning:ro
      - ./monitoring/grafana/dashboards:/etc/grafana/dashboards:ro
      - grafana-data:/var/lib/grafana
    ports:
      - "${ADMIN_BIND:-127.0.0.1}:3000:3000"

  # ---------------------------------------------- notifications (SMTP sink)
  mailpit:
    image: axllent/mailpit:v1.27
    container_name: mailpit
    restart: unless-stopped
    ports:
      - "${ADMIN_BIND:-127.0.0.1}:8025:8025"   # web UI showing alert e-mails

networks:
  default:
    name: webmail-net

volumes:
  webmail-data:
  prometheus-data:
  loki-data:
  tempo-data:
  grafana-data:
```

#### 5.1 Metrics: Prometheus scrape configuration
`monitoring/prometheus/prometheus.yml` scrapes the app, host, containers, Pushgateway (security results),
the black-box probes and the stack itself:
```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    environment: test

rule_files:
  - /etc/prometheus/alert.rules.yml

alerting:
  alertmanagers:
    - static_configs:
        - targets: ["alertmanager:9093"]

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ["localhost:9090"]

  # Application metrics (RED: rate, errors, duration + business counters)
  - job_name: webmail
    scrape_interval: 5s
    static_configs:
      - targets: ["webmail:8000"]

  # Host / VM metrics (CPU, RAM, disk, network)
  - job_name: node
    static_configs:
      - targets: ["node-exporter:9100"]

  # Per-container CPU / RAM
  - job_name: cadvisor
    scrape_interval: 5s
    static_configs:
      - targets: ["cadvisor:8080"]

  # Security scan results pushed by the CI pipeline
  - job_name: pushgateway
    honor_labels: true
    static_configs:
      - targets: ["pushgateway:9091"]

  # Black-box availability probe (what a user sees)
  - job_name: blackbox-http
    metrics_path: /probe
    params:
      module: [http_2xx]
    static_configs:
      - targets: ["http://webmail:8000/health", "http://webmail:8000/login"]
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: blackbox-exporter:9115

  - job_name: observability-stack
    static_configs:
      - targets: ["loki:3100", "tempo:3200", "alloy:12345", "alertmanager:9093", "grafana:3000"]
```

`monitoring/blackbox/blackbox.yml` (availability probe, seen from the user's side):
```yaml
modules:
  http_2xx:
    prober: http
    timeout: 5s
    http:
      valid_status_codes: [200]
      method: GET
      preferred_ip_protocol: ip4
```

#### 5.2 Logs: Loki and Alloy
`monitoring/loki/loki-config.yml`:
```yaml
auth_enabled: false

server:
  http_listen_port: 3100
  log_level: warn

common:
  instance_addr: 127.0.0.1
  path_prefix: /loki
  replication_factor: 1
  ring:
    kvstore:
      store: inmemory
  storage:
    filesystem:
      chunks_directory: /loki/chunks
      rules_directory: /loki/rules

schema_config:
  configs:
    - from: 2024-01-01
      store: tsdb
      object_store: filesystem
      schema: v13
      index:
        prefix: index_
        period: 24h

limits_config:
  retention_period: 168h
  allow_structured_metadata: true

compactor:
  working_directory: /loki/compactor
  retention_enabled: true
  delete_request_store: filesystem

analytics:
  reporting_enabled: false
```

`monitoring/alloy/config.alloy`: reads every container's logs through the Docker API and parses the
webmail's JSON logs (`level`, `event` as labels, and `trace_id` as structured metadata):
```hcl
// Collect the stdout/stderr of the containers of this stack (compose project
// "webmail" only, not every container on the host) and ship it to Loki.
discovery.docker "containers" {
  host = "unix:///var/run/docker.sock"

  filter {
    name   = "label"
    values = ["com.docker.compose.project=webmail"]
  }
}

discovery.relabel "containers" {
  targets = []

  rule {
    source_labels = ["__meta_docker_container_name"]
    regex         = "/(.*)"
    target_label  = "container"
  }

  rule {
    source_labels = ["__meta_docker_container_label_com_docker_compose_service"]
    target_label  = "service"
  }
}

loki.source.docker "containers" {
  host          = "unix:///var/run/docker.sock"
  targets       = discovery.docker.containers.targets
  relabel_rules = discovery.relabel.containers.rules
  forward_to    = [loki.process.webmail.receiver]
}

// The webmail writes JSON logs: promote level and event to labels so that
// security events (login_failed, csrf_rejected, ...) are easy to query.
loki.process "webmail" {
  stage.match {
    selector = "{service=\"webmail\"}"

    stage.json {
      expressions = { level = "level", event = "event", trace_id = "trace_id" }
    }

    stage.labels {
      values = { level = "", event = "" }
    }

    stage.structured_metadata {
      values = { trace_id = "" }
    }
  }

  forward_to = [loki.write.local.receiver]
}

loki.write "local" {
  endpoint {
    url = "http://loki:3100/loki/api/v1/push"
  }
}
```

#### 5.3 Traces: Tempo
`monitoring/tempo/tempo.yml` (receives OTLP on 4317/4318; the app exports to `http://tempo:4318`):
```yaml
server:
  http_listen_port: 3200
  log_level: warn

distributor:
  receivers:
    otlp:
      protocols:
        http:
          endpoint: 0.0.0.0:4318
        grpc:
          endpoint: 0.0.0.0:4317

compactor:
  compaction:
    block_retention: 72h

storage:
  trace:
    backend: local
    wal:
      path: /var/tempo/wal
    local:
      path: /var/tempo/blocks

usage_report:
  reporting_enabled: false
```

#### 5.4 Start it

```bash
repo$ cp .env.example .env
repo$ sed -i "s/^SECRET_KEY=.*/SECRET_KEY=$(python3 -c 'import secrets;print(secrets.token_hex(32))')/" .env
repo$ nano .env            # set DEMO_PASSWORD and GF_ADMIN_PASSWORD
repo$ docker compose config --quiet && docker compose up -d --build
repo$ docker compose ps
```

**Verify:**
* `docker compose ps`: every service is `running` (webmail is `healthy`).
* Prometheus → *Status → Targets* (`http://localhost:9090/targets`): `webmail`, `node`, `cadvisor`,
  `blackbox-http`, `pushgateway` and `observability-stack` are all **UP**.
* `curl -s localhost:9090/api/v1/rules | jq '.data.groups[].name'` lists the 4 rule groups.
* Log in to the webmail a few times, then in Grafana → *Explore* → Loki, run `{service="webmail"}`:
  JSON log lines appear. `{service="webmail", event="login_failed"}` filters failed logins.
* Grafana → *Explore* → Tempo → *Search*: traces for `service.name=webmail` appear. Click a span, then
  "Logs for this span".

**Evidence:** screenshot of Prometheus targets (`05-targets.png`), a Loki query (`05-loki.png`) and a Tempo trace (`05-trace.png`).

### Step 6: Dashboards and alerting

#### 6.1 Grafana provisioning (data sources and dashboards as code)
`monitoring/grafana/provisioning/datasources/datasources.yml` (Prometheus, Loki ↔ Tempo correlation, Alertmanager):
```yaml
apiVersion: 1

datasources:
  - name: Prometheus
    uid: prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    jsonData:
      timeInterval: 5s

  - name: Loki
    uid: loki
    type: loki
    access: proxy
    url: http://loki:3100
    jsonData:
      derivedFields:
        - name: TraceID
          matcherType: label
          matcherRegex: trace_id
          datasourceUid: tempo
          url: "$${__value.raw}"

  - name: Tempo
    uid: tempo
    type: tempo
    access: proxy
    url: http://tempo:3200
    jsonData:
      tracesToLogsV2:
        datasourceUid: loki
        filterByTraceID: true
        spanStartTimeShift: -5m
        spanEndTimeShift: 5m
        customQuery: true
        query: '{service="webmail"} | trace_id="$${__trace.traceId}"'

  - name: Alertmanager
    uid: alertmanager
    type: alertmanager
    access: proxy
    url: http://alertmanager:9093
    jsonData:
      implementation: prometheus
```

`monitoring/grafana/provisioning/dashboards/dashboards.yml`:
```yaml
apiVersion: 1

providers:
  - name: webmail
    folder: Webmail DevSecOps
    type: file
    disableDeletion: false
    allowUiUpdates: true
    updateIntervalSeconds: 30
    options:
      path: /etc/grafana/dashboards
```

Three dashboards are provisioned into the folder **"Webmail DevSecOps"**:

| Dashboard | Panels |
|---|---|
| **Webmail - Performance & User Experience** (`webmail-performance.json`) | request rate, p50/p95/p99 latency, error ratio, status codes, container CPU and RAM vs limit, host CPU and RAM, k6 virtual users / request rate / duration, live logs |
| **Webmail - Availability** (`webmail-availability.json`) | UP/DOWN of `/health` and `/login`, 24 h availability %, probe duration, scrape targets, firing alerts, container uptime |
| **Webmail - Security (DevSecOps)** (`devsecops-security.json`) | gate status per stage (PASSED/BLOCKED), last scan time, critical/high/medium findings, findings by tool and severity, findings table, login attempts, security-event logs (failed logins, CSRF rejections, access denied) |

<details><summary><code>monitoring/grafana/dashboards/webmail-performance.json</code></summary>

```json
{
  "uid": "webmail-perf",
  "title": "Webmail - Performance & User Experience",
  "tags": [
    "webmail",
    "performance"
  ],
  "timezone": "browser",
  "schemaVersion": 39,
  "version": 1,
  "refresh": "10s",
  "time": {
    "from": "now-1h",
    "to": "now"
  },
  "panels": [
    {
      "id": 1,
      "type": "stat",
      "title": "Request rate",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "reqps",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "webmail:request_rate:1m",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 2,
      "type": "stat",
      "title": "p95 latency",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 6,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "s",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "orange",
                "value": 0.25
              },
              {
                "color": "red",
                "value": 0.5
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "webmail:latency_p95:1m",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 3,
      "type": "stat",
      "title": "Error ratio (5xx)",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "percentunit",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "red",
                "value": 0.05
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "webmail:error_ratio:1m",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 4,
      "type": "stat",
      "title": "Container CPU",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 18,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "percentunit",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "red",
                "value": 0.8
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum(rate(container_cpu_usage_seconds_total{name=\"webmail-app\"}[1m]))",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 5,
      "type": "timeseries",
      "title": "Requests per second by endpoint",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 4,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "reqps"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum by (endpoint) (rate(webmail_http_requests_total[1m]))",
          "legendFormat": "{{endpoint}}"
        }
      ]
    },
    {
      "id": 6,
      "type": "timeseries",
      "title": "Latency percentiles",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 4,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "s"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "histogram_quantile(0.50, sum by (le) (rate(webmail_http_request_duration_seconds_bucket[1m])))",
          "legendFormat": "p50"
        },
        {
          "refId": "B",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "histogram_quantile(0.95, sum by (le) (rate(webmail_http_request_duration_seconds_bucket[1m])))",
          "legendFormat": "p95"
        },
        {
          "refId": "C",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "histogram_quantile(0.99, sum by (le) (rate(webmail_http_request_duration_seconds_bucket[1m])))",
          "legendFormat": "p99"
        }
      ]
    },
    {
      "id": 7,
      "type": "timeseries",
      "title": "Webmail container CPU (cores)",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 12,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum(rate(container_cpu_usage_seconds_total{name=\"webmail-app\"}[1m]))",
          "legendFormat": "webmail-app"
        }
      ]
    },
    {
      "id": 8,
      "type": "timeseries",
      "title": "Webmail container memory",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 12,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "bytes"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "container_memory_working_set_bytes{name=\"webmail-app\"}",
          "legendFormat": "working set"
        },
        {
          "refId": "B",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "container_spec_memory_limit_bytes{name=\"webmail-app\"}",
          "legendFormat": "limit"
        }
      ]
    },
    {
      "id": 9,
      "type": "timeseries",
      "title": "Host CPU usage",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 20,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "percent"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "100 - avg(rate(node_cpu_seconds_total{mode=\"idle\"}[1m])) * 100",
          "legendFormat": "cpu %"
        }
      ]
    },
    {
      "id": 10,
      "type": "timeseries",
      "title": "Host memory used",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 20,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "percent"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100",
          "legendFormat": "ram %"
        }
      ]
    },
    {
      "id": 11,
      "type": "timeseries",
      "title": "k6 load test: virtual users & request rate",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 28,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum(k6_vus)",
          "legendFormat": "VUs"
        },
        {
          "refId": "B",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum(rate(k6_http_reqs_total[30s]))",
          "legendFormat": "k6 req/s"
        }
      ]
    },
    {
      "id": 12,
      "type": "timeseries",
      "title": "k6 load test: request duration",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 28,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "s"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "max(k6_http_req_duration_p95)",
          "legendFormat": "p95 (worst URL)"
        },
        {
          "refId": "B",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "avg(k6_http_req_duration_avg)",
          "legendFormat": "avg"
        }
      ]
    },
    {
      "id": 13,
      "type": "timeseries",
      "title": "Status codes",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 36,
        "w": 24,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum by (status) (rate(webmail_http_requests_total[1m]))",
          "legendFormat": "{{status}}"
        }
      ]
    },
    {
      "id": 14,
      "type": "logs",
      "title": "Webmail logs",
      "datasource": {
        "type": "loki",
        "uid": "loki"
      },
      "gridPos": {
        "x": 0,
        "y": 44,
        "w": 24,
        "h": 10
      },
      "options": {
        "showTime": true,
        "wrapLogMessage": true,
        "sortOrder": "Descending"
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "loki",
            "uid": "loki"
          },
          "expr": "{service=\"webmail\"}"
        }
      ]
    }
  ]
}
```
</details>

<details><summary><code>monitoring/grafana/dashboards/webmail-availability.json</code></summary>

```json
{
  "uid": "webmail-avail",
  "title": "Webmail - Availability",
  "tags": [
    "webmail",
    "availability"
  ],
  "timezone": "browser",
  "schemaVersion": 39,
  "version": 1,
  "refresh": "10s",
  "time": {
    "from": "now-1h",
    "to": "now"
  },
  "panels": [
    {
      "id": 1,
      "type": "stat",
      "title": "Webmail /health",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [
            {
              "type": "value",
              "options": {
                "0": {
                  "text": "DOWN",
                  "color": "red"
                },
                "1": {
                  "text": "UP",
                  "color": "green"
                }
              }
            }
          ],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "red",
                "value": null
              },
              {
                "color": "green",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "probe_success{instance=\"http://webmail:8000/health\"}",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 2,
      "type": "stat",
      "title": "Webmail /login",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 6,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [
            {
              "type": "value",
              "options": {
                "0": {
                  "text": "DOWN",
                  "color": "red"
                },
                "1": {
                  "text": "UP",
                  "color": "green"
                }
              }
            }
          ],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "red",
                "value": null
              },
              {
                "color": "green",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "probe_success{instance=\"http://webmail:8000/login\"}",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 3,
      "type": "stat",
      "title": "Availability (24h)",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "percentunit",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "red",
                "value": null
              },
              {
                "color": "orange",
                "value": 0.99
              },
              {
                "color": "green",
                "value": 0.999
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "avg_over_time(probe_success{job=\"blackbox-http\"}[24h])",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 4,
      "type": "stat",
      "title": "Firing alerts",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 18,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "red",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "count(ALERTS{alertstate=\"firing\"}) or vector(0)",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 5,
      "type": "timeseries",
      "title": "Probe duration",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 4,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "s"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "probe_duration_seconds{job=\"blackbox-http\"}",
          "legendFormat": "{{instance}}"
        }
      ]
    },
    {
      "id": 6,
      "type": "timeseries",
      "title": "Probe success",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 4,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "probe_success{job=\"blackbox-http\"}",
          "legendFormat": "{{instance}}"
        }
      ]
    },
    {
      "id": 7,
      "type": "table",
      "title": "Scrape targets (up)",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 12,
        "w": 12,
        "h": 8
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "up",
          "format": "table",
          "instant": true
        }
      ],
      "transformations": [
        {
          "id": "organize",
          "options": {
            "excludeByName": {
              "Time": true,
              "__name__": true,
              "job": true,
              "instance": true
            }
          }
        }
      ]
    },
    {
      "id": 8,
      "type": "table",
      "title": "Firing alerts",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 12,
        "w": 12,
        "h": 8
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "ALERTS{alertstate=\"firing\"}",
          "format": "table",
          "instant": true
        }
      ],
      "transformations": [
        {
          "id": "organize",
          "options": {
            "excludeByName": {
              "Time": true,
              "__name__": true,
              "job": true,
              "instance": true
            }
          }
        }
      ]
    },
    {
      "id": 9,
      "type": "timeseries",
      "title": "Container restarts / uptime",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 20,
        "w": 24,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "s"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "time() - container_start_time_seconds{name=~\"webmail-app|prometheus|grafana|loki|tempo\"}",
          "legendFormat": "{{name}}"
        }
      ]
    }
  ]
}
```
</details>

<details><summary><code>monitoring/grafana/dashboards/devsecops-security.json</code></summary>

```json
{
  "uid": "webmail-sec",
  "title": "Webmail - Security (DevSecOps)",
  "tags": [
    "webmail",
    "security"
  ],
  "timezone": "browser",
  "schemaVersion": 39,
  "version": 1,
  "refresh": "10s",
  "time": {
    "from": "now-1h",
    "to": "now"
  },
  "panels": [
    {
      "id": 1,
      "type": "stat",
      "title": "Gate: code (SAST/SCA/secrets)",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [
            {
              "type": "value",
              "options": {
                "0": {
                  "text": "PASSED",
                  "color": "green"
                },
                "1": {
                  "text": "BLOCKED",
                  "color": "red"
                }
              }
            }
          ],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "red",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "max(devsecops_gate_blocked{stage=\"code\"})",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 2,
      "type": "stat",
      "title": "Gate: image",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 6,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [
            {
              "type": "value",
              "options": {
                "0": {
                  "text": "PASSED",
                  "color": "green"
                },
                "1": {
                  "text": "BLOCKED",
                  "color": "red"
                }
              }
            }
          ],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "red",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "max(devsecops_gate_blocked{stage=\"image\"})",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 3,
      "type": "stat",
      "title": "Gate: DAST",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [
            {
              "type": "value",
              "options": {
                "0": {
                  "text": "PASSED",
                  "color": "green"
                },
                "1": {
                  "text": "BLOCKED",
                  "color": "red"
                }
              }
            }
          ],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "red",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "max(devsecops_gate_blocked{stage=\"dast\"})",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 4,
      "type": "stat",
      "title": "Last scan",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 18,
        "y": 0,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "dateTimeFromNow",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "max(devsecops_last_run_timestamp_seconds) * 1000",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 5,
      "type": "stat",
      "title": "Critical findings",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 4,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "red",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum(devsecops_findings{severity=\"critical\"}) or vector(0)",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 6,
      "type": "stat",
      "title": "High findings",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 6,
        "y": 4,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "orange",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum(devsecops_findings{severity=\"high\"}) or vector(0)",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 7,
      "type": "stat",
      "title": "Medium findings",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 4,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "yellow",
                "value": 1
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum(devsecops_findings{severity=\"medium\"}) or vector(0)",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 8,
      "type": "stat",
      "title": "Failed logins (5m)",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 18,
        "y": 4,
        "w": 6,
        "h": 4
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short",
          "mappings": [],
          "thresholds": {
            "mode": "absolute",
            "steps": [
              {
                "color": "green",
                "value": null
              },
              {
                "color": "orange",
                "value": 10
              },
              {
                "color": "red",
                "value": 50
              }
            ]
          }
        },
        "overrides": []
      },
      "options": {
        "colorMode": "background",
        "reduceOptions": {
          "calcs": [
            "lastNotNull"
          ]
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum(increase(webmail_login_attempts_total{result=\"failure\"}[5m])) or vector(0)",
          "legendFormat": "",
          "instant": true,
          "range": false
        }
      ]
    },
    {
      "id": 9,
      "type": "timeseries",
      "title": "Findings by tool and severity",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 8,
        "w": 12,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short"
        },
        "overrides": []
      },
      "options": {
        "xField": "Time",
        "orientation": "horizontal"
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum by (tool, severity) (devsecops_findings)",
          "legendFormat": "{{tool}} / {{severity}}"
        }
      ]
    },
    {
      "id": 10,
      "type": "table",
      "title": "Latest findings per tool",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 12,
        "y": 8,
        "w": 12,
        "h": 8
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "devsecops_findings",
          "format": "table",
          "instant": true
        }
      ],
      "transformations": [
        {
          "id": "organize",
          "options": {
            "excludeByName": {
              "Time": true,
              "__name__": true,
              "job": true,
              "instance": true
            }
          }
        }
      ]
    },
    {
      "id": 11,
      "type": "timeseries",
      "title": "Login attempts",
      "datasource": {
        "type": "prometheus",
        "uid": "prometheus"
      },
      "gridPos": {
        "x": 0,
        "y": 16,
        "w": 24,
        "h": 8
      },
      "fieldConfig": {
        "defaults": {
          "unit": "short"
        },
        "overrides": []
      },
      "options": {
        "legend": {
          "displayMode": "list",
          "placement": "bottom"
        }
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "prometheus",
            "uid": "prometheus"
          },
          "expr": "sum by (result) (rate(webmail_login_attempts_total[1m])) * 60",
          "legendFormat": "{{result}} / min"
        }
      ]
    },
    {
      "id": 12,
      "type": "logs",
      "title": "Security events (failed logins, CSRF, access denied)",
      "datasource": {
        "type": "loki",
        "uid": "loki"
      },
      "gridPos": {
        "x": 0,
        "y": 24,
        "w": 24,
        "h": 10
      },
      "options": {
        "showTime": true,
        "wrapLogMessage": true,
        "sortOrder": "Descending"
      },
      "targets": [
        {
          "refId": "A",
          "datasource": {
            "type": "loki",
            "uid": "loki"
          },
          "expr": "{service=\"webmail\", event=~\"login_failed|csrf_rejected|message_access_denied\"}"
        }
      ]
    }
  ]
}
```
</details>

> You can edit the dashboards in the Grafana UI (`allowUiUpdates: true`). Export the result with
> *Share → Export → Save to file* and replace the JSON in the repository to keep them as code.

#### 6.2 Alert (trigger) rules
`monitoring/prometheus/alert.rules.yml`: recording rules; availability, performance, **anomaly detection**
(the current p95 latency or request rate is more than 3 standard deviations above its 30-minute baseline),
and **security** alerts (brute force, gate blocked, critical vulnerabilities):
```yaml
groups:
  # ---------------------------------------------------------- recording rules
  - name: webmail-recording
    rules:
      - record: webmail:request_rate:1m
        expr: sum(rate(webmail_http_requests_total[1m]))
      - record: webmail:error_ratio:1m
        expr: |
          (sum(rate(webmail_http_requests_total{status=~"5.."}[1m])) or vector(0))
            / clamp_min(sum(rate(webmail_http_requests_total[1m])), 1e-9)
      - record: webmail:latency_p95:1m
        expr: histogram_quantile(0.95, sum by (le) (rate(webmail_http_request_duration_seconds_bucket[1m])))

  # ------------------------------------------------------------ availability
  - name: webmail-availability
    rules:
      - alert: WebmailDown
        expr: probe_success{job="blackbox-http"} == 0 or up{job="webmail"} == 0
        for: 1m
        labels: {severity: critical, team: ops}
        annotations:
          summary: "Webmail is unreachable ({{ $labels.instance }})"
          description: "The availability probe has failed for more than 1 minute."

      - alert: ScrapeTargetDown
        expr: up == 0
        for: 2m
        labels: {severity: warning, team: ops}
        annotations:
          summary: "Monitoring target {{ $labels.job }} / {{ $labels.instance }} is down"

  # ------------------------------------------------------------- performance
  - name: webmail-performance
    rules:
      - alert: HighErrorRate
        expr: webmail:error_ratio:1m > 0.05
        for: 2m
        labels: {severity: critical, team: dev}
        annotations:
          summary: "More than 5% of webmail requests return 5xx"
          description: "Error ratio is {{ $value | humanizePercentage }}."

      - alert: HighLatencyP95
        expr: webmail:latency_p95:1m > 0.5
        for: 2m
        labels: {severity: warning, team: dev}
        annotations:
          summary: "Webmail p95 latency above 500 ms"
          description: "p95 latency is {{ $value | humanizeDuration }}."

      # Anomaly detection: p95 latency more than 3 standard deviations above
      # its own 30-minute baseline (catches regressions without a fixed limit)
      - alert: LatencyAnomaly
        expr: |
          webmail:latency_p95:1m
            > avg_over_time(webmail:latency_p95:1m[30m]) + 3 * stddev_over_time(webmail:latency_p95:1m[30m])
          and webmail:request_rate:1m > 1
        for: 2m
        labels: {severity: warning, team: dev}
        annotations:
          summary: "Abnormal latency increase detected (z-score > 3)"

      - alert: TrafficAnomaly
        expr: |
          webmail:request_rate:1m
            > avg_over_time(webmail:request_rate:1m[30m]) + 3 * stddev_over_time(webmail:request_rate:1m[30m])
          and webmail:request_rate:1m > 5
        for: 1m
        labels: {severity: info, team: ops}
        annotations:
          summary: "Unusual traffic spike on the webmail ({{ $value | humanize }} req/s)"

      - alert: ContainerHighCPU
        # Usage relative to the container's CPU limit (quota / period)
        expr: |
          sum by (name) (rate(container_cpu_usage_seconds_total{name="webmail-app"}[1m]))
            / on (name) (container_spec_cpu_quota{name="webmail-app"} / container_spec_cpu_period{name="webmail-app"})
            > 0.8
        for: 2m
        labels: {severity: warning, team: ops}
        annotations:
          summary: "webmail-app uses more than 80% of its CPU limit"

      - alert: ContainerHighMemory
        expr: container_memory_working_set_bytes{name="webmail-app"} / container_spec_memory_limit_bytes{name="webmail-app"} > 0.8
        for: 2m
        labels: {severity: warning, team: ops}
        annotations:
          summary: "webmail-app uses more than 80% of its memory limit"

      - alert: HostHighCPU
        expr: 100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[2m])) * 100) > 85
        for: 5m
        labels: {severity: warning, team: ops}
        annotations:
          summary: "Host CPU above 85%"

      - alert: HostLowMemory
        expr: node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes < 0.10
        for: 5m
        labels: {severity: warning, team: ops}
        annotations:
          summary: "Less than 10% RAM available on the host"

  # ---------------------------------------------------------------- security
  - name: webmail-security
    rules:
      - alert: LoginBruteForce
        expr: sum(rate(webmail_login_attempts_total{result="failure"}[2m])) * 60 > 10
        for: 1m
        labels: {severity: critical, team: security}
        annotations:
          summary: "Possible brute-force attack: more than 10 failed logins per minute"

      - alert: SecurityGateBlocked
        expr: devsecops_gate_blocked == 1
        labels: {severity: critical, team: security}
        annotations:
          summary: "DevSecOps gate blocked stage {{ $labels.stage }} (commit {{ $labels.commit }})"
          description: "See the GitHub Actions run summary for the findings."

      - alert: CriticalVulnerabilitiesOpen
        expr: sum by (tool) (devsecops_findings{severity="critical"}) > 0
        labels: {severity: critical, team: security}
        annotations:
          summary: "{{ $value }} critical finding(s) reported by {{ $labels.tool }}"
```

#### 6.3 Notifications
`monitoring/alertmanager/alertmanager.yml`: alerts are routed by team (`security` alerts go to a separate
mailbox), grouped, and inhibited (no latency page while the site is down). E-mails are delivered to
**Mailpit** (`http://localhost:8025`):
```yaml
global:
  smtp_smarthost: mailpit:1025
  smtp_from: alertmanager@webmail.local
  smtp_require_tls: false
  resolve_timeout: 5m

route:
  receiver: ops-mail
  group_by: [alertname, severity]
  group_wait: 10s
  group_interval: 1m
  repeat_interval: 1h
  routes:
    - matchers: [team="security"]
      receiver: security-mail
      group_wait: 5s

receivers:
  - name: ops-mail
    email_configs:
      - to: ops@webmail.local
        send_resolved: true
  - name: security-mail
    email_configs:
      - to: security@webmail.local
        send_resolved: true

inhibit_rules:
  # If the webmail is down, don't also page for its latency/error alerts
  - source_matchers: [alertname="WebmailDown"]
    target_matchers: [team="dev"]
```

> To also notify a real channel, add a receiver to `alertmanager.yml`, e.g.
> `slack_configs: [{api_url: <webhook>, channel: '#alerts'}]` or a `webhook_configs` entry for Discord or Teams.

**Verify:**
* Grafana (`http://localhost:3000`, admin / `GF_ADMIN_PASSWORD`) → *Dashboards → Webmail DevSecOps* shows the 3 dashboards.
* `http://localhost:9090/alerts` lists every rule as *inactive* (green).
* **Notification test:** `docker compose stop webmail`, wait about 1–2 minutes: `WebmailDown` goes *pending*,
  then *firing*. An e-mail "[FIRING] WebmailDown" arrives in Mailpit. Run `docker compose start webmail`, and a
  "[RESOLVED]" e-mail follows.
* **Security alert test:** generate failed logins (about 15 per minute for 2 minutes):

```bash
repo$ for i in $(seq 1 40); do
  t=$(curl -s -c /tmp/c -b /tmp/c localhost:8000/login | grep -o 'csrf_token" value="[^"]*' | cut -d'"' -f3)
  curl -s -o /dev/null -b /tmp/c -c /tmp/c -d "username=alice&password=wrong$i&csrf_token=$t" localhost:8000/login
  sleep 3
done
```
  `LoginBruteForce` fires, and the e-mail goes to `security@webmail.local` in Mailpit.

**Evidence:** the 3 dashboards (`06-dash-*.png`), the Prometheus alerts page while firing (`06-alerts.png`) and the Mailpit inbox with FIRING/RESOLVED e-mails (`06-mailpit.png`).

### Step 7: Security tooling (configure and try locally)

#### 7.1 SAST: Semgrep custom rules
`security/semgrep/webmail-rules.yml`:
```yaml
# Custom SAST rules for the webmail (in addition to the p/python, p/flask,
# p/secrets and p/owasp-top-ten registry rulesets).
# Severity mapping used by security/gate.sh: ERROR = high (blocks),
# WARNING = medium (reported), INFO = low (reported).
rules:
  - id: webmail-sql-injection
    languages: [python]
    severity: ERROR
    message: >-
      SQL query passed to execute() is not a constant string (built with an
      f-string, concatenation, % or .format). Use a parameterized query:
      execute("... WHERE x = ?", (value,)).
    metadata:
      category: security
      cwe: "CWE-89: SQL Injection"
      owasp: "A03:2021 - Injection"
      confidence: HIGH
    # Semgrep's constant propagation lets "..." also match variables and
    # implicit concatenations that hold a literal string, so only queries
    # containing dynamic data are reported.
    patterns:
      - pattern-either:
          - pattern: $DB.execute($SQL, ...)
          - pattern: $DB.executemany($SQL, ...)
          - pattern: $DB.executescript($SQL)
      - pattern-not: $DB.$METHOD("...", ...)

  - id: webmail-flask-debug-enabled
    languages: [python]
    severity: ERROR
    message: Flask debug mode exposes the Werkzeug debugger (remote code execution).
    metadata: {category: security, cwe: "CWE-489: Active Debug Code"}
    pattern-either:
      - pattern: $APP.run(..., debug=True, ...)
      - pattern: $APP.config["DEBUG"] = True
      - pattern: $APP.debug = True

  - id: webmail-hardcoded-secret-key
    languages: [python]
    severity: ERROR
    message: Hard-coded Flask SECRET_KEY. Read it from the environment / a secret store.
    metadata: {category: security, cwe: "CWE-798: Use of Hard-coded Credentials"}
    pattern-either:
      - pattern: $APP.secret_key = "..."
      - pattern: $APP.config["SECRET_KEY"] = "..."
      - pattern: $APP.config.update(..., SECRET_KEY="...", ...)
    paths:
      exclude: [tests/]

  - id: webmail-ssti-render-template-string
    languages: [python]
    severity: ERROR
    message: render_template_string() with dynamic content can lead to server-side template injection.
    metadata: {category: security, cwe: "CWE-1336: Template Injection"}
    patterns:
      - pattern: flask.render_template_string($X, ...)
      - pattern-not: flask.render_template_string("...", ...)

  - id: webmail-xss-markup-safe
    languages: [python]
    severity: WARNING
    message: Markup()/|safe disables HTML escaping; never use it on e-mail content.
    metadata: {category: security, cwe: "CWE-79: Cross-site Scripting"}
    pattern-either:
      - pattern: markupsafe.Markup($X)
      - pattern: flask.Markup($X)

  - id: webmail-jinja-safe-filter
    languages: [generic]
    severity: WARNING
    message: The |safe filter disables auto-escaping in the template (XSS risk).
    metadata: {category: security, cwe: "CWE-79: Cross-site Scripting"}
    pattern: "{{ ... | safe }}"
    paths:
      include: ["*.html"]

  - id: webmail-command-injection
    languages: [python]
    severity: ERROR
    message: Shell command built with shell=True or os.system (command injection).
    metadata: {category: security, cwe: "CWE-78: OS Command Injection"}
    pattern-either:
      - pattern: subprocess.$F(..., shell=True, ...)
      - pattern: os.system(...)
      - pattern: os.popen(...)

  - id: webmail-open-redirect
    languages: [python]
    severity: WARNING
    message: Redirect to a URL taken from the request (open redirect / phishing).
    metadata: {category: security, cwe: "CWE-601: Open Redirect"}
    pattern-either:
      - pattern: flask.redirect(flask.request.args.get(...))
      - pattern: flask.redirect(flask.request.form.get(...))
      - pattern: flask.redirect(flask.request.args[...])

  - id: webmail-weak-hash
    languages: [python]
    severity: WARNING
    message: MD5/SHA1 are not suitable for passwords; use werkzeug.security.generate_password_hash.
    metadata: {category: security, cwe: "CWE-328: Use of Weak Hash"}
    pattern-either:
      - pattern: hashlib.md5(...)
      - pattern: hashlib.sha1(...)

  - id: webmail-insecure-cookie
    languages: [python]
    severity: WARNING
    message: Session cookie protections disabled.
    metadata: {category: security, cwe: "CWE-1004: Sensitive Cookie Without HttpOnly"}
    pattern-either:
      - pattern: $APP.config.update(..., SESSION_COOKIE_HTTPONLY=False, ...)
      - pattern: $APP.config["SESSION_COOKIE_HTTPONLY"] = False
```

`.semgrepignore`:
```text
.venv/
tests/
reports/
load/
monitoring/
# Generated evidence (scanner reports, screenshots), not source code
docs/
```

#### 7.2 Secret scanning: Gitleaks
`.gitleaks.toml`:
```toml
# Gitleaks configuration: default rule set + project allow-list.
title = "webmail gitleaks config"

[extend]
useDefault = true

[allowlist]
description = "Example / test values that are not real secrets"
paths = [
  '''\.env\.example$''',
  '''reports/''',
]
regexes = [
  '''test-only-password''',
  '''change-me''',
]
```

#### 7.3 SCA, IaC and image: Trivy
`.trivyignore.yaml` (the risk-acceptance register):
```yaml
# Risk-acceptance register for Trivy (SCA / image scans).
# Every entry needs: the exact package (purl), a justification and an expiry
# date, after which the finding blocks the pipeline again and must be reviewed.
vulnerabilities:
  - id: CVE-2025-47273
    purls: ["pkg:pypi/setuptools@70.3.0"]
    statement: >-
      False positive: Trivy infers setuptools 70.3.0 from the Python runtime
      itself (no file path). python:3.13-slim ships no setuptools and the
      image contains none (checked with find / -name '*setuptools*').
    expired_at: 2027-06-30
  - id: CVE-2026-59890
    purls: ["pkg:pypi/setuptools@70.3.0"]
    statement: Same false positive as CVE-2025-47273.
    expired_at: 2027-06-30
  - id: GHSA-xmj3-9gf7-h52w
    purls: ["pkg:pypi/setuptools@70.3.0"]
    statement: Same false positive as CVE-2025-47273.
    expired_at: 2027-06-30
```

#### 7.4 DAST: OWASP ZAP
`security/zap/zap-rules.tsv`:
```text
# ZAP baseline rule configuration: <rule id>	<IGNORE|INFO|WARN|FAIL>	<comment>
# Our own gate (security/gate.sh) decides on blocking from the JSON report's
# risk level; this file only silences documented false positives.
10049	IGNORE	(Storable and Cacheable Content) - responses are Cache-Control: no-store
10104	IGNORE	(User Agent Fuzzer) - informational only
```

> The *baseline* scan is passive (spider plus analysis of responses: headers, cookies, CSP, information
> leaks). It is safe to run on every deployment. For a deeper, active test before a release, run
> `zap-full-scan.py` with the same options (it takes longer and sends attack payloads).

#### 7.5 The blocking policy: `security/gate.sh`
```bash
#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# DevSecOps security gate: normalises the reports of every scanner into one
# severity scale, applies the blocking policy, writes a Markdown summary and a
# Prometheus metrics file (pushed to the Pushgateway -> Grafana "Security").
#
# Usage:  security/gate.sh <stage> [reports_dir]
#   stage = code   -> gitleaks.json, semgrep.json, trivy-fs.json
#           image  -> trivy-image.json
#           dast   -> zap.json
#
# Policy (override with environment variables):
#   - any secret found                       -> BLOCK   (BLOCK_ON_SECRETS=1)
#   - critical findings  > MAX_CRITICAL (0)   -> BLOCK
#   - high findings      > MAX_HIGH     (0)   -> BLOCK
#     (SCA: a HIGH CVE with no fixed version is an accepted risk -> WARN only)
#   - medium / low                            -> WARN, reported only
#   GATE_MODE=audit reports everything but never fails the job.
# Exit code: 0 = pass, 1 = blocked, 2 = usage / missing report.
# -----------------------------------------------------------------------------
set -euo pipefail

STAGE="${1:-}"
DIR="${2:-reports}"
MAX_CRITICAL="${MAX_CRITICAL:-0}"
MAX_HIGH="${MAX_HIGH:-0}"
BLOCK_ON_SECRETS="${BLOCK_ON_SECRETS:-1}"
GATE_MODE="${GATE_MODE:-enforce}"
COMMIT="${GITHUB_SHA:-$(git rev-parse --short HEAD 2>/dev/null || echo unknown)}"
COMMIT="${COMMIT:0:7}"

command -v jq >/dev/null || { echo "gate: jq is required" >&2; exit 2; }
case "$STAGE" in code|image|dast) ;; *) echo "usage: $0 code|image|dast [reports_dir]" >&2; exit 2;; esac

SUMMARY="$DIR/gate-$STAGE.md"
METRICS="$DIR/security-metrics-$STAGE.prom"
declare -a ROWS=()
declare -a REASONS=()
declare -a TOOLS=()
TOTAL_CRIT=0; TOTAL_HIGH=0; SECRETS=0
METRIC_LINES=""

need() { [[ -f "$DIR/$1" ]] || { echo "gate: missing report $DIR/$1" >&2; exit 2; }; }

# record <tool> <critical> <high> <medium> <low> [note]
record() {
  local tool=$1 c=$2 h=$3 m=$4 l=$5 note=${6:-}
  ROWS+=("| $tool | $c | $h | $m | $l | $note |")
  TOOLS+=("$tool")
  TOTAL_CRIT=$((TOTAL_CRIT + c)); TOTAL_HIGH=$((TOTAL_HIGH + h))
  for sev in critical high medium low; do
    local v; case $sev in critical) v=$c;; high) v=$h;; medium) v=$m;; low) v=$l;; esac
    METRIC_LINES+="devsecops_findings{tool=\"$tool\",severity=\"$sev\",commit=\"$COMMIT\"} $v"$'\n'
  done
}

# --------------------------------------------------------------- gitleaks
scan_gitleaks() {
  need gitleaks.json
  SECRETS=$(jq 'length' "$DIR/gitleaks.json")
  record gitleaks "$SECRETS" 0 0 0 "every secret is critical"
}

# ---------------------------------------------------------------- semgrep
# Semgrep severities: CRITICAL | ERROR/HIGH | WARNING/MEDIUM | INFO/LOW
scan_semgrep() {
  need semgrep.json
  local f="$DIR/semgrep.json"
  local c h m l
  c=$(jq '[.results[] | select(.extra.severity=="CRITICAL")] | length' "$f")
  h=$(jq '[.results[] | select(.extra.severity=="ERROR" or .extra.severity=="HIGH")] | length' "$f")
  m=$(jq '[.results[] | select(.extra.severity=="WARNING" or .extra.severity=="MEDIUM")] | length' "$f")
  l=$(jq '[.results[] | select(.extra.severity=="INFO" or .extra.severity=="LOW")] | length' "$f")
  record semgrep "$c" "$h" "$m" "$l"
  jq -r '.results[] | "- **\(.extra.severity)** `\(.check_id | split(".") | last)` \(.path):\(.start.line) - \(.extra.message | split("\n")[0])"' "$f" \
    > "$DIR/semgrep-findings.md" || true
}

# ------------------------------------------------------------------ trivy
# <tool-name> <file>: vulnerabilities + misconfigurations + secrets
scan_trivy() {
  local tool=$1 file=$2
  need "$file"
  local f="$DIR/$file"
  local all='[.Results[]? | (.Vulnerabilities // [])[], (.Misconfigurations // [])[], (.Secrets // [])[]]'
  local c h hnofix m l
  c=$(jq "$all | map(select(.Severity==\"CRITICAL\")) | length" "$f")
  h=$(jq "$all | map(select(.Severity==\"HIGH\" and ((.VulnerabilityID == null) or ((.FixedVersion // \"\") != \"\")))) | length" "$f")
  hnofix=$(jq "$all | map(select(.Severity==\"HIGH\" and .VulnerabilityID != null and ((.FixedVersion // \"\") == \"\"))) | length" "$f")
  m=$(jq "$all | map(select(.Severity==\"MEDIUM\")) | length" "$f")
  l=$(jq "$all | map(select(.Severity==\"LOW\" or .Severity==\"UNKNOWN\")) | length" "$f")
  # HIGH without a fix = accepted risk: counted as medium for the gate
  record "$tool" "$c" "$h" "$((m + hnofix))" "$l" "$hnofix HIGH without fix (accepted, tracked)"
  jq -r '[.Results[]? | .Target as $t | (.Vulnerabilities // [])[] | select(.Severity=="CRITICAL" or .Severity=="HIGH")
          | "- **\(.Severity)** \(.VulnerabilityID) in `\(.PkgName)` \(.InstalledVersion) -> fix: \(.FixedVersion // "none") (\($t))"] | .[]' "$f" \
    > "$DIR/$tool-findings.md" || true
}

# -------------------------------------------------------------------- zap
# riskcode: 3 High, 2 Medium, 1 Low, 0 Informational
scan_zap() {
  need zap.json
  local f="$DIR/zap.json"
  local h m l
  h=$(jq '[.site[]?.alerts[]? | select(.riskcode=="3")] | length' "$f")
  m=$(jq '[.site[]?.alerts[]? | select(.riskcode=="2")] | length' "$f")
  l=$(jq '[.site[]?.alerts[]? | select(.riskcode=="1")] | length' "$f")
  record zap 0 "$h" "$m" "$l"
  jq -r '.site[]?.alerts[]? | select(.riskcode != "0") | "- **\(.riskdesc)** \(.alert) (\(.count) instance(s))"' "$f" \
    > "$DIR/zap-findings.md" || true
}

case "$STAGE" in
  code)  scan_gitleaks; scan_semgrep; scan_trivy trivy-fs trivy-fs.json ;;
  image) scan_trivy trivy-image trivy-image.json ;;
  dast)  scan_zap ;;
esac

# ---------------------------------------------------------------- decision
BLOCKED=0
if [[ "$BLOCK_ON_SECRETS" == "1" && "$SECRETS" -gt 0 ]]; then
  BLOCKED=1; REASONS+=("$SECRETS secret(s) committed to the repository")
fi
if (( TOTAL_CRIT > MAX_CRITICAL )); then
  BLOCKED=1; REASONS+=("$TOTAL_CRIT critical finding(s) (max allowed: $MAX_CRITICAL)")
fi
if (( TOTAL_HIGH > MAX_HIGH )); then
  BLOCKED=1; REASONS+=("$TOTAL_HIGH high finding(s) (max allowed: $MAX_HIGH)")
fi

{
  if (( BLOCKED )); then echo "## :x: Security gate \`$STAGE\`: BLOCKED"; else echo "## :white_check_mark: Security gate \`$STAGE\`: PASSED"; fi
  echo
  echo "Commit \`$COMMIT\` - policy: block on secrets, critical > $MAX_CRITICAL, high > $MAX_HIGH (mode: $GATE_MODE)"
  echo
  echo "| Tool | Critical | High | Medium | Low | Note |"
  echo "|------|---------:|-----:|-------:|----:|------|"
  printf '%s\n' "${ROWS[@]}"
  echo
  if (( BLOCKED )); then echo "**Blocking reasons:**"; printf -- '- %s\n' "${REASONS[@]}"; echo; fi
  for t in "${TOOLS[@]}"; do
    f="$DIR/$t-findings.md"
    [[ -s "$f" ]] || continue
    echo "<details><summary>$t findings</summary>"; echo; cat "$f"; echo; echo "</details>"
  done
} > "$SUMMARY"

{
  echo "# HELP devsecops_findings Findings reported by each scanner, by normalised severity"
  echo "# TYPE devsecops_findings gauge"
  printf '%s' "$METRIC_LINES"
  echo "# HELP devsecops_gate_blocked 1 if the security gate blocked the pipeline"
  echo "# TYPE devsecops_gate_blocked gauge"
  echo "devsecops_gate_blocked{commit=\"$COMMIT\"} $BLOCKED"
  echo "# HELP devsecops_last_run_timestamp_seconds Last gate execution"
  echo "# TYPE devsecops_last_run_timestamp_seconds gauge"
  echo "devsecops_last_run_timestamp_seconds $(date +%s)"
} > "$METRICS"

cat "$SUMMARY"
[[ -n "${GITHUB_STEP_SUMMARY:-}" ]] && cat "$SUMMARY" >> "$GITHUB_STEP_SUMMARY"

if (( BLOCKED )) && [[ "$GATE_MODE" != "audit" ]]; then
  echo "gate: pipeline BLOCKED by security policy" >&2
  exit 1
fi
exit 0
```

#### 7.6 Run every scanner locally (same commands as the CI)

Gitleaks scans the **Git history**, so commit first. Don't run it in `dir` mode on your working folder:
that also reads the git-ignored `.env` and `.venv/`, and reports their contents.

```bash
repo$ git add -A && git commit -m "Initial import: webmail + DevSecOps + observability platform"
repo$ mkdir -p reports
repo$ docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:v8.30.1 git /repo --config /repo/.gitleaks.toml \
        --redact --report-format json --report-path /repo/reports/gitleaks.json --exit-code 0
repo$ docker run --rm -v "$PWD:/src" -w /src semgrep/semgrep:1.187.0 semgrep scan --config p/python --config p/flask \
        --config p/owasp-top-ten --config security/semgrep --metrics=off --json --output reports/semgrep.json
repo$ docker run --rm -v "$PWD:/src" -w /src aquasec/trivy:0.77.0 fs --scanners vuln,misconfig \
        --ignorefile .trivyignore.yaml --format json --output reports/trivy-fs.json .
repo$ bash security/gate.sh code reports          # needs jq
# DAST against the running stack (step 5) and its gate:
repo$ chmod 777 reports && cp security/zap/zap-rules.tsv reports/
repo$ docker run --rm --network webmail-net -v "$PWD/reports:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:2.17.1         zap-baseline.py -t http://webmail:8000 -c zap-rules.tsv -J zap.json -r zap.html -w zap.md -I
repo$ bash security/gate.sh dast reports
```

> On Windows Git Bash, prefix the `docker run` commands with `MSYS_NO_PATHCONV=1` and use `$(pwd -W)` instead
> of `$PWD`, otherwise the container paths get rewritten.

**Verify:** on the clean code, the gate prints **PASSED** (exit code 0). Then test the policy itself: add a line
`cursor.execute(f"SELECT * FROM users WHERE username = '{name}'")` to any file under `app/`, re-run
Semgrep and the gate. It prints **BLOCKED**, `webmail-sql-injection` is listed, and the exit code is 1.
Revert the change.

> Why the SQLi rule is written as "execute() with a non-constant query": a first version that matched
> `execute(f"...")` patterns **missed** the realistic form used in step 11 (a plain string implicitly
> concatenated with an f-string, held in a variable), and so did the registry rulesets. The current rule relies on
> Semgrep's constant propagation, so parameterized queries (even through a variable) are not reported, while
> f-strings, `+`, `%` and `.format()` queries are. Always test your SAST rules against both a vulnerable and a
> clean sample.
**Evidence:** both gate outputs (`07-gate-pass.png`, `07-gate-block.png`) and the JSON reports.

### Step 8: The CI/CD pipeline

`.github/workflows/devsecops.yml`. Third-party actions are pinned to a **full commit SHA** (with the version in
a comment), because tags can be moved and SHAs cannot (supply-chain protection, also flagged by Semgrep's
`github-actions-mutable-action-tag` rule). Scanner images are pinned to exact versions:
```yaml
# DevSecOps + Observability pipeline for the Secure Webmail
#
#  push / PR ─┬─ tests ─────────┐
#             ├─ secrets (Gitleaks) ─┤
#             ├─ sast (Semgrep) ─────┼─ gate:code ─┐  (PR: stops here + PR comment)
#             └─ sca (Trivy fs+SBOM) ┘             │
#  main only:                                      └─ build ─ trivy image ─ gate:image ─ deploy (test env)
#                                                       └─ dast (OWASP ZAP) ─ gate:dast ─ load test (k6)
#  always:  security-metrics -> Pushgateway -> Prometheus -> Grafana + Alertmanager
name: DevSecOps pipeline

on:
  push:
    branches: ["**"]
  pull_request:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: devsecops-${{ github.ref }}
  cancel-in-progress: true

env:
  SEMGREP_IMAGE: semgrep/semgrep:1.187.0
  TRIVY_IMAGE: aquasec/trivy:0.77.0
  GITLEAKS_IMAGE: zricethezav/gitleaks:v8.30.1
  ZAP_IMAGE: ghcr.io/zaproxy/zaproxy:2.17.1
  K6_IMAGE: grafana/k6:2.4.0
  # the gate runs in a container on the self-hosted runner, so the host needs no jq
  GATE_IMAGE: alpine:3.22
  # Node's connection "happy eyeballs" gives up on an address after 250 ms, which
  # is too short on the WSL test host: artefact uploads/downloads hit ETIMEDOUT.
  NODE_OPTIONS: --network-family-autoselection-attempt-timeout=2000

jobs:
  # ---------------------------------------------------------------- tests
  tests:
    name: Unit tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.13"
          cache: pip
      - run: pip install -r requirements-dev.txt
      - run: pytest --cov=app --cov-report=xml:reports/coverage.xml --junitxml=reports/junit.xml
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        if: always()
        with:
          name: reports-tests
          path: reports/

  # ------------------------------------------------------- secret scanning
  secrets:
    name: Secret scanning (Gitleaks)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0          # scan the whole Git history, not only HEAD
      - name: Gitleaks
        run: |
          mkdir -p reports
          docker run --rm -v "$PWD:/repo" "$GITLEAKS_IMAGE" git /repo \
            --config /repo/.gitleaks.toml --redact \
            --report-format json --report-path /repo/reports/gitleaks.json --exit-code 0
          echo "Secrets found: $(jq length reports/gitleaks.json)"
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: reports-secrets
          path: reports/

  # ------------------------------------------------------------------ SAST
  sast:
    name: SAST (Semgrep)
    runs-on: ubuntu-latest
    permissions:
      contents: read
      security-events: write   # upload SARIF to the GitHub "Security" tab
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - name: Semgrep
        run: |
          mkdir -p reports
          docker run --rm -v "$PWD:/src" -w /src "$SEMGREP_IMAGE" semgrep scan \
            --config p/python --config p/flask --config p/owasp-top-ten \
            --config security/semgrep \
            --metrics=off \
            --json --output reports/semgrep.json \
            --sarif-output reports/semgrep.sarif
          echo "Semgrep findings: $(jq '.results | length' reports/semgrep.json)"
      - name: Upload SARIF to GitHub code scanning
        uses: github/codeql-action/upload-sarif@915412ff23e8b7659517e607487dbeae018f2934 # v4.39.5
        continue-on-error: true   # needs a public repo or GitHub Advanced Security
        with:
          sarif_file: reports/semgrep.sarif
          category: semgrep
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: reports-sast
          path: reports/

  # ------------------------------------------------------------------- SCA
  sca:
    name: SCA + IaC (Trivy)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - name: Trivy filesystem scan (dependencies + Dockerfile/compose misconfig)
        run: |
          mkdir -p reports
          docker run --rm -v "$PWD:/src" -w /src "$TRIVY_IMAGE" fs \
            --scanners vuln,misconfig --ignorefile .trivyignore.yaml \
            --format json --output reports/trivy-fs.json .
          docker run --rm -v "$PWD:/src" -w /src "$TRIVY_IMAGE" fs \
            --format cyclonedx --output reports/sbom.cdx.json .
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: reports-sca
          path: reports/

  # ------------------------------------------------- security gate (code)
  gate-code:
    name: Security gate (code)
    needs: [tests, secrets, sast, sca]
    # run even when the unit tests fail, so the security report is always produced
    if: always()
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: write     # comment the gate result on the PR
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: reports-*
          merge-multiple: true
          path: reports
      - name: Apply blocking policy
        run: bash security/gate.sh code reports
      - name: Comment on the pull request
        if: always() && github.event_name == 'pull_request' && github.event.pull_request.head.repo.full_name == github.repository
        env:
          GH_TOKEN: ${{ github.token }}
        run: gh pr comment ${{ github.event.pull_request.number }} --body-file reports/gate-code.md
      - name: Fail if an upstream job failed
        if: always()
        run: |
          echo "tests=${{ needs.tests.result }} secrets=${{ needs.secrets.result }} sast=${{ needs.sast.result }} sca=${{ needs.sca.result }}"
          [ "${{ needs.tests.result }}" = success ] && [ "${{ needs.secrets.result }}" = success ] \
            && [ "${{ needs.sast.result }}" = success ] && [ "${{ needs.sca.result }}" = success ]
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        if: always()
        with:
          name: gate-code
          path: |
            reports/gate-code.md
            reports/security-metrics-code.prom
            reports/semgrep.json
            reports/gitleaks.json
            reports/trivy-fs.json
            reports/sbom.cdx.json

  # ----------------------------------- build, image scan, deploy (test env)
  deploy:
    name: Build, scan image & deploy to test
    needs: gate-code
    if: needs.gate-code.result == 'success' && github.ref == 'refs/heads/main' && github.event_name != 'pull_request'
    runs-on: [self-hosted, linux, webmail-test]
    environment: test
    env:
      IMAGE_TAG: ${{ github.sha }}
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - name: Build image
        run: docker build -t "webmail:${IMAGE_TAG}" .
      - name: Trivy image scan
        run: |
          mkdir -p reports
          docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
            -v "$PWD:/src" -v trivy-cache:/root/.cache -w /src "$TRIVY_IMAGE" image \
            --scanners vuln,secret --ignorefile .trivyignore.yaml \
            --format json --output reports/trivy-image.json "webmail:${IMAGE_TAG}"
      - name: Security gate (image)
        run: |
          docker run --rm -v "$PWD:/w" -w /w -e GITHUB_SHA -e GITHUB_STEP_SUMMARY=/summary.md \
            -v "$GITHUB_STEP_SUMMARY:/summary.md" "$GATE_IMAGE" sh -c "apk add --no-cache -q bash jq && bash security/gate.sh image reports"
      - name: Deploy with Docker Compose
        env:
          SECRET_KEY: ${{ secrets.SECRET_KEY }}
          DEMO_PASSWORD: ${{ secrets.DEMO_PASSWORD }}
          GF_ADMIN_PASSWORD: ${{ secrets.GF_ADMIN_PASSWORD }}
        run: |
          # deploy from a stable directory outside the job workspace
          DEPLOY_DIR="$HOME/webmail-deploy"
          mkdir -p "$DEPLOY_DIR"
          rsync -a --delete --exclude .git --exclude reports --exclude .env ./ "$DEPLOY_DIR/"
          cd "$DEPLOY_DIR"
          umask 077
          {
            echo "SECRET_KEY=${SECRET_KEY}"
            echo "DEMO_PASSWORD=${DEMO_PASSWORD}"
            echo "GF_ADMIN_PASSWORD=${GF_ADMIN_PASSWORD}"
            echo "IMAGE_TAG=${IMAGE_TAG}"
            echo "APP_BIND=0.0.0.0"
            echo "ADMIN_BIND=${{ vars.ADMIN_BIND || '127.0.0.1' }}"
          } > .env
          docker compose up -d --no-build --remove-orphans
          # reload Prometheus rules/targets if they changed
          curl -fsS -X POST http://127.0.0.1:9090/-/reload || true
      - name: Wait for the webmail to be healthy
        run: |
          for _ in $(seq 1 30); do
            curl -fsS http://127.0.0.1:8000/health && exit 0
            sleep 2
          done
          docker compose -f "$HOME/webmail-deploy/docker-compose.yml" logs webmail --tail 50
          exit 1
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        if: always()
        with:
          name: gate-image
          path: |
            reports/gate-image.md
            reports/security-metrics-image.prom
            reports/trivy-image.json
      - name: Give report files back to the runner user
        if: always()
        run: docker run --rm -v "$PWD:/w" "$GATE_IMAGE" chown -R "$(id -u):$(id -g)" /w/reports || true

  # ------------------------------------------------------------------ DAST
  dast:
    name: DAST (OWASP ZAP baseline)
    needs: deploy
    runs-on: [self-hosted, linux, webmail-test]
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - name: ZAP baseline scan against the test environment
        run: |
          mkdir -p reports && chmod 777 reports
          cp security/zap/zap-rules.tsv reports/
          set +e
          docker run --rm --network webmail-net -v "$PWD/reports:/zap/wrk:rw" "$ZAP_IMAGE" \
            zap-baseline.py -t http://webmail:8000 -c zap-rules.tsv \
            -J zap.json -r zap.html -w zap.md -I
          rc=$?
          set -e
          # 0 = pass, 1 = FAIL rules, 2 = warnings; >= 3 means ZAP itself failed
          [ "$rc" -lt 3 ] || exit "$rc"
      - name: Security gate (DAST)
        run: |
          docker run --rm -v "$PWD:/w" -w /w -e GITHUB_SHA -e GITHUB_STEP_SUMMARY=/summary.md \
            -v "$GITHUB_STEP_SUMMARY:/summary.md" "$GATE_IMAGE" sh -c "apk add --no-cache -q bash jq && bash security/gate.sh dast reports"
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        if: always()
        with:
          name: gate-dast
          path: |
            reports/gate-dast.md
            reports/security-metrics-dast.prom
            reports/zap.json
            reports/zap.html
            reports/zap.md
      - name: Give report files back to the runner user
        if: always()
        run: docker run --rm -v "$PWD:/w" "$GATE_IMAGE" chown -R "$(id -u):$(id -g)" /w/reports || true

  # ------------------------------------------------------- performance gate
  load-test:
    name: Load test (k6 smoke)
    needs: dast
    runs-on: [self-hosted, linux, webmail-test]
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - name: k6 (results streamed to Prometheus -> Grafana)
        env:
          DEMO_PASSWORD: ${{ secrets.DEMO_PASSWORD }}
        run: |
          docker run --rm -i --network webmail-net \
            -e BASE_URL=http://webmail:8000 -e DEMO_PASSWORD \
            -e VUS=5 -e RAMP=20s -e HOLD=40s -e TESTID=ci-${{ github.run_number }} \
            -e K6_PROMETHEUS_RW_SERVER_URL=http://prometheus:9090/api/v1/write \
            -e K6_PROMETHEUS_RW_TREND_STATS="p(95),avg,max" \
            "$K6_IMAGE" run -o experimental-prometheus-rw - < load/k6-load.js

  # ------------------------- publish security results to the monitoring stack
  security-metrics:
    name: Publish security metrics
    needs: [gate-code, deploy, dast]
    if: always() && (github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name == github.repository)
    runs-on: [self-hosted, linux, webmail-test]
    steps:
      # The self-hosted runner's network sometimes times out (ETIMEDOUT) while
      # fetching artefact URLs, so the download is also retried twice.
      - id: dl1
        continue-on-error: true
        uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: gate-*
          merge-multiple: true
          path: reports
      - id: dl2
        if: steps.dl1.outcome == 'failure'
        continue-on-error: true
        uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: gate-*
          merge-multiple: true
          path: reports
      - if: steps.dl1.outcome == 'failure' && steps.dl2.outcome == 'failure'
        uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: gate-*
          merge-multiple: true
          path: reports
      - name: Push to Pushgateway
        run: |
          shopt -s nullglob
          for f in reports/security-metrics-*.prom; do
            stage=$(basename "$f" .prom); stage=${stage#security-metrics-}
            curl -fsS --data-binary @"$f" "http://127.0.0.1:9091/metrics/job/devsecops/stage/${stage}"
            echo "pushed $stage"
          done
```

`.github/actionlint.yaml` (declares the custom runner label so the workflow linter accepts it):
```yaml
self-hosted-runner:
  # custom label of the self-hosted runner installed on the test VM
  labels:
    - webmail-test
```

How it meets the trigger requirement:

| Event | Jobs that run |
|---|---|
| `push` on any branch (every commit) | tests, Gitleaks, Semgrep, Trivy fs, gate:code, security-metrics |
| `pull_request` to `main` | the same, plus a **PR comment** with the gate report. The gate is a required check, so a failing PR cannot be merged |
| `push` to `main` (merge) | everything above, then build → Trivy image → gate:image → **deploy** → **ZAP** → gate:dast → **k6** |
| `workflow_dispatch` | manual re-run (used in the demo) |

**Verify (offline):** `docker run --rm -v "$PWD:/repo" -w /repo rhysd/actionlint:latest` reports no errors.

### Step 9: GitHub repository, secrets, runner and branch protection

1. **Create the repository** (private or public) named `webmail-devsecops` on GitHub, *without* a README. Then:

```bash
repo$ git status                     # commit anything not committed yet (step 7.6 made the first commit)
repo$ git remote add origin https://github.com/<you>/webmail-devsecops.git
repo$ git push -u origin main
```

   With a *public* repository, SARIF results show up under *Security → Code scanning*. With a private one, that
   upload step is skipped (`continue-on-error`) and the reports stay in the artefacts.

2. **Environment and secrets**: *Settings → Environments → New environment* `test`. Then *Settings → Secrets
   and variables → Actions → New repository secret*:

| Secret | Value |
|---|---|
| `SECRET_KEY` | `python -c "import secrets;print(secrets.token_hex(32))"` |
| `DEMO_PASSWORD` | password of alice / bob / carol |
| `GF_ADMIN_PASSWORD` | Grafana admin password |

   Optional *variable* `ADMIN_BIND` = `0.0.0.0` if you want Grafana and Mailpit reachable from your PC without a tunnel.

3. **Self-hosted runner** on the VM: *Settings → Actions → Runners → New self-hosted runner → Linux x64*.
   Follow the commands GitHub shows (download, then `./config.sh --url … --token …`), and when asked for
   labels add **`webmail-test`**. Then install it as a service:

```bash
vm$ mkdir ~/actions-runner && cd ~/actions-runner
vm$ # curl -o actions-runner-linux-x64-<ver>.tar.gz -L <url shown by GitHub> && tar xzf ./actions-runner-*.tar.gz
vm$ ./config.sh --url https://github.com/<you>/webmail-devsecops --token <TOKEN> --labels webmail-test --unattended
vm$ sudo ./svc.sh install && sudo ./svc.sh start
```

> **Notes from the live set-up (WSL Ubuntu):** `config.sh` failed until `libicu` was installed
> (`sudo apt-get install -y libicu-dev jq`). WSL has no systemd service by default here, so the runner was
> started in a terminal with `./run.sh` and must be running whenever `main` is pushed. The self-hosted jobs
> run `security/gate.sh` inside an `alpine` container (`$GATE_IMAGE`) so the runner needs no `jq`, and a final
> step `chown`s the `reports/` folder back to the runner user because the scanner containers write as root.

   > Security: a self-hosted runner runs the repository's code. Keep the repository private, or set
   > *Settings → Actions → General → "Require approval for all outside collaborators"*. The workflow only
   > sends PRs from the same repository to the self-hosted runner.

4. **Branch protection** on `main`: *Settings → Branches → Add rule* (or *Rules → Rulesets*):
   *Require a pull request before merging* plus *Require status checks to pass*. Select **`Security gate (code)`**,
   `Unit tests`, `SAST (Semgrep)`, `Secret scanning (Gitleaks)` and `SCA + IaC (Trivy)`. Also tick
   *Do not allow bypassing*.

**Verify:** the first push to `main` runs the whole pipeline green (*Actions* tab). On the VM,
`docker ps` shows the stack running with the image `webmail:<sha>`. The runner shows as *Idle* in Settings.
**Evidence:** the green pipeline graph (`09-pipeline-green.png`), the runner page, and the branch protection rule.

### Step 10: Load testing with k6

`load/k6-load.js`: each virtual user logs in, reads the inbox, opens a message, searches and sends an
e-mail. Thresholds: p95 < 500 ms, errors < 1 %:
```javascript
// k6 load test: simulates users logging in, reading the inbox, searching,
// opening a message and sending e-mails.
// Run (metrics go to Prometheus, visible in the Grafana "Performance" dashboard):
//   docker run --rm -i --network webmail-net \
//     -e BASE_URL=http://webmail:8000 -e DEMO_PASSWORD=... \
//     -e K6_PROMETHEUS_RW_SERVER_URL=http://prometheus:9090/api/v1/write \
//     -e K6_PROMETHEUS_RW_TREND_STATS="p(95),avg,max" \
//     grafana/k6:2.4.0 run -o experimental-prometheus-rw - < load/k6-load.js
import http from 'k6/http';
import { check, group, sleep } from 'k6';

const BASE = __ENV.BASE_URL || 'http://localhost:8000';
const PASSWORD = __ENV.DEMO_PASSWORD;
const USERS = ['alice', 'bob', 'carol'];

export const options = {
  scenarios: {
    webmail_users: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: __ENV.RAMP || '1m', target: Number(__ENV.VUS || 20) },
        { duration: __ENV.HOLD || '3m', target: Number(__ENV.VUS || 20) },
        { duration: '30s', target: 0 },
      ],
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],          // < 1% errors
    http_req_duration: ['p(95)<500'],        // p95 < 500 ms
    checks: ['rate>0.99'],
  },
  tags: { testid: __ENV.TESTID || 'webmail-load' },
};

function csrf(res) {
  return res.html().find('input[name=csrf_token]').attr('value');
}

export default function () {
  if (!PASSWORD) throw new Error('DEMO_PASSWORD env var is required');
  const user = USERS[(__VU - 1) % USERS.length];

  group('login', () => {
    const page = http.get(`${BASE}/login`);
    const res = http.post(`${BASE}/login`, {
      username: user, password: PASSWORD, csrf_token: csrf(page),
    });
    check(res, { 'logged in': (r) => r.status === 200 && r.url.endsWith('/inbox') });
  });
  sleep(1);

  group('read inbox', () => {
    const inbox = http.get(`${BASE}/inbox`);
    check(inbox, { 'inbox 200': (r) => r.status === 200 });
    const link = inbox.html().find('a[href^="/message/"]').first().attr('href');
    if (link) {
      check(http.get(`${BASE}${link}`), { 'message 200': (r) => r.status === 200 });
    }
  });
  sleep(1);

  group('search', () => {
    check(http.get(`${BASE}/inbox?q=report`), { 'search 200': (r) => r.status === 200 });
  });
  sleep(1);

  group('send mail', () => {
    const form = http.get(`${BASE}/compose`);
    const to = USERS[Math.floor(Math.random() * USERS.length)];
    const res = http.post(`${BASE}/compose`, {
      to, subject: `load test ${__ITER}`, body: 'Generated by k6', csrf_token: csrf(form),
    });
    check(res, { 'sent': (r) => r.status === 200 });
  });
  sleep(2);
}
```

> k6 2.x prints a deprecation notice for `experimental-prometheus-rw` (it will be removed in k6 v3). It
> still works in 2.4.0. If you upgrade to k6 v3, switch to the OpenTelemetry output.

The pipeline runs a short smoke load (5 VUs, about 1.5 min) after each deployment. For the demo, run the full
load (20 VUs, about 4.5 min) on the VM, streaming into Prometheus:

```bash
vm$ cd ~/webmail-deploy
vm$ docker run --rm -i --network webmail-net -e BASE_URL=http://webmail:8000 -e DEMO_PASSWORD='<password>' \
      -e VUS=20 -e K6_PROMETHEUS_RW_SERVER_URL=http://prometheus:9090/api/v1/write \
      -e K6_PROMETHEUS_RW_TREND_STATS="p(95),avg,max" \
      grafana/k6:2.4.0 run -o experimental-prometheus-rw - < load/k6-load.js
```

To provoke the performance alerts (`HighLatencyP95`, `ContainerHighCPU`, `LatencyAnomaly`), run it with
`-e VUS=150 -e HOLD=5m`.

**Verify:** k6 ends with every threshold ✓. During the run, the Grafana *Performance* dashboard shows the
VUs climbing, request rate and latency rising, and container CPU and RAM going up.
**Evidence:** the k6 summary (`10-k6-summary.png`) and the Performance dashboard during the load (`10-grafana-load.png`). This is scenario S10.

### Step 11: The validation and demonstration scenario (S1 → S10)

Rehearse this script; it is the practical presentation (D8). Have these open in advance: GitHub (repository +
*Actions*), Grafana (Security and Performance dashboards), Prometheus alerts, and Mailpit.

**A. Vulnerable change is detected and blocked (S1–S6)**

```bash
repo$ git switch -c feature/fast-search
```

Edit `app/db.py` and replace the body of `search_inbox` with this **deliberately vulnerable** version (S1):

```python
def search_inbox(username, query=""):
    conn = get_db()
    if query:
        sql = ("SELECT id, sender, recipient, subject, created_at FROM messages "
               f"WHERE recipient = '{username}' AND subject LIKE '%{query}%' ORDER BY id DESC")
        return conn.execute(sql).fetchall()   # SQL injection (CWE-89)
    return conn.execute(
        "SELECT id, sender, recipient, subject, created_at FROM messages "
        "WHERE recipient = ? ORDER BY id DESC", (username,)).fetchall()
```

```bash
repo$ git commit -am "Faster inbox search"          # S2
repo$ git push -u origin feature/fast-search
```

Then open a Pull Request `feature/fast-search → main` on GitHub.

* **S3:** the pipeline starts automatically (push and PR events).
* **S4:** the *SAST (Semgrep)* job runs.
* **S5:** `webmail-sql-injection` is reported with **severity ERROR → high**, CWE-89 and OWASP A03:2021.
  Also show that the security unit test `test_search_sql_injection_is_harmless` fails.
* **S6:** *Security gate (code)* prints **BLOCKED** (job summary + PR comment). Its artefacts hold the
  JSON/SARIF report. The PR cannot be merged (required check). The Grafana *Security* dashboard turns
  `Gate: code` **BLOCKED**, and the `SecurityGateBlocked` e-mail arrives in Mailpit.

Fix it: restore the parameterized version (`git checkout main -- app/db.py`), commit, and push. The gate turns
**PASSED**, and you can merge the PR (*Squash and merge*).

**B. Deployment, DAST, load and monitoring (S7–S10)**

* **S7:** the merge to `main` triggers build → Trivy image → gate:image → **deploy** to the test VM.
* **S8:** *DAST (OWASP ZAP baseline)* scans `http://webmail:8000`. Open the `zap.html` artefact and the
  *Security gate (DAST)* summary.
* **S9:** the *Load test* job runs k6 automatically. Run the bigger load from step 10 live as well.
* **S10:** in the Grafana *Performance* dashboard, show container **CPU**, **RAM**, **p95 response time**,
  request rate and k6 VUs. Then show the *Availability* dashboard, and the logs and traces of a slow request
  (Explore → Loki → click the `trace_id` → Tempo).

**C. Optional extra demos (alerting and incident management)**
* Committing a secret: on a throw-away branch, add
  `GITHUB_TOKEN = "ghp_<36 random letters/digits>"` to a file and push. Gitleaks marks it critical and the
  gate blocks. Then **delete the branch** (the secret stays in that branch's history) and explain the
  remediation: revoke the token, then rewrite history.
* `docker compose stop webmail` → `WebmailDown` → Mailpit e-mail → restart → RESOLVED.
* The brute-force loop from step 6 → `LoginBruteForce` → e-mail to the security team.

**Evidence:** record the demo (OBS) or take screenshots: `11-pr-blocked.png`, `11-pr-comment.png`,
`11-semgrep-finding.png`, `11-pipeline-main.png`, `11-zap-report.png`, `11-grafana-security.png`.

### Step 12: Package the deliverables

| Deliverable | What to hand in |
|---|---|
| D1 Architecture (+ justification) | Part 2 of this document (diagram, toolchain table, policy), plus the drawn diagram `docs/architecture.png` |
| D2 Pipeline configs & integration | `.github/workflows/devsecops.yml`, `Dockerfile`, `docker-compose.yml`, and a screenshot of a full pipeline run |
| D3 SAST/DAST/SCA/secret configs | `security/semgrep/webmail-rules.yml`, `security/zap/zap-rules.tsv`, `.gitleaks.toml`, `.trivyignore.yaml`, `security/gate.sh`, plus sample reports (`semgrep.json`, `trivy-fs.json`, `sbom.cdx.json`, `zap.html`, `gate-*.md`) |
| D4 Collectors, metrics, logs, traces | `monitoring/` (Prometheus, Alloy, Loki, Tempo, Blackbox) and `app/observability.py` |
| D5 Dashboards | `monitoring/grafana/dashboards/*.json` and screenshots of the 3 dashboards under load |
| D6 Alert rules & notifications | `monitoring/prometheus/alert.rules.yml`, `alertmanager.yml`, and Mailpit screenshots (FIRING/RESOLVED, security mailbox) |
| D7 Documentation | this walkthrough plus `docs/report/report.docx`, a report: context, architecture, choices, configuration, **results** (numbers: findings per tool, gate decisions, k6 p95, CPU/RAM peaks, availability %), limits and improvements |
| D8 Practical presentation | `docs/report/presentation.pptx` (13 slides, speaker notes), the step 11 script rehearsed, and a recording as backup |

Suggested report outline: 1) Context & objectives, 2) Architecture & justification, 3) DevSecOps chain (tools,
policy, results), 4) Observability (metrics/logs/traces, dashboards, alerts, results), 5) Validation scenario
(screenshots S1–S10), 6) Limits & improvements (authenticated ZAP scan, signed images with cosign, Kubernetes,
SLOs/error budgets, DefectDojo), 7) Conclusion.

Export the evidence into `docs/evidence/` and tag the final version: `git tag v1.0 && git push --tags`.

---

## Part 4: Requirement traceability matrix

| Requirement | Covered by | Where in the repo | Evidence |
|---|---|---|---|
| **O1** Automate security controls in the SDLC | Steps 7, 8 | `devsecops.yml`, `security/` | pipeline run |
| **O2** Vulnerabilities in code / dependencies / deployed app | Steps 7, 8: Semgrep, Gitleaks / Trivy fs + image / ZAP | `security/`, `.gitleaks.toml`, `.trivyignore.yaml` | `semgrep.json`, `trivy-*.json`, `zap.html` |
| **O3** Continuous monitoring after deployment | Steps 5, 6 | `monitoring/`, `docker-compose.yml` | targets page, dashboards |
| **O4** Collect and analyse technical and app metrics | Step 5.1, `app/observability.py` | `prometheus.yml` | Performance dashboard |
| **O5** Measure user experience and performance | Steps 5, 6, 10: latency percentiles, blackbox probes, k6 | `k6-load.js`, `blackbox.yml` | k6 summary, dashboards |
| **O6** Anomaly detection and alerts | Step 6.2: z-score rules, thresholds; step 6.3 | `alert.rules.yml`, `alertmanager.yml` | Mailpit e-mails |
| **O7** Blocking / risk-management policy by criticality | Sections 2.3, 7.5; step 9 (branch protection) | `security/gate.sh`, `.trivyignore.yaml` | blocked PR |
| Webmail target application | Step 3 | `app/` | screenshots |
| **B1** SAST, DAST, SCA, secrets, tests, containers, deploy | Steps 3, 4, 7, 8 | `tests/`, `Dockerfile`, workflow | pipeline run |
| **B2** App in test production: metrics, logs, traces | Steps 5, 9 (deploy) | `observability.py`, `alloy`, `tempo` | Loki/Tempo screenshots |
| **B3** Analysis, visualisation, alerting: dashboards, anomalies, reports | Step 6, gate reports | `grafana/`, `alert.rules.yml`, `gate-*.md` | dashboards, reports |
| Auto-trigger on commits, PRs, `main` | Step 8 (`on:` push, pull_request, main) | `devsecops.yml` | Actions history |
| **F1** Repo integration | Steps 2, 8, 9 | `.github/`, branch protection | PR checks |
| **F2** SAST | Step 7.1, `sast` job | `security/semgrep/` | `semgrep.json` / SARIF |
| **F3** SCA | Step 7.3, `sca` job (+ SBOM, image scan) | `.trivyignore.yaml` | `trivy-fs.json`, `sbom.cdx.json` |
| **F4** Secret scanning | Step 7.2, `secrets` job | `.gitleaks.toml` | `gitleaks.json`, demo C |
| **F5** DAST | Step 7.4, `dast` job | `security/zap/` | `zap.html` |
| **F6** Vulnerability & risk management | Section 2.3: severity normalisation, risk acceptance, Security dashboard, alerts | `gate.sh`, `.trivyignore.yaml`, `devsecops-security.json` | Security dashboard |
| **F7** Automatic decision rules | `gate.sh` (3 stages), required checks, k6 thresholds | `gate.sh`, `k6-load.js` | gate summaries |
| **F8** Infrastructure supervision | node-exporter, cAdvisor | `docker-compose.yml`, `prometheus.yml` | host/container panels |
| **F9** Application monitoring | `observability.py`, blackbox, Tempo | `app/observability.py` | Performance + Availability dashboards |
| **F10** Log centralisation & analysis | Alloy → Loki, JSON logs | `config.alloy`, `loki-config.yml` | Loki screenshot |
| **F11** Supervision dashboards | Step 6.1 | `grafana/dashboards/` | 3 dashboards |
| **F12** Alerting & incident management | Steps 6.2, 6.3: routing, grouping, inhibition, resolved notices | `alert.rules.yml`, `alertmanager.yml` | Mailpit |
| **F13** One coherent, automated environment | Section 2.1: Pushgateway bridge, shared Grafana and Alertmanager | `security-metrics` job | Security dashboard fed by CI |
| **S1** Inject a vulnerability | Step 11A | `app/db.py` (modified) | diff |
| **S2** Commit | Step 11A | — | git log |
| **S3** Automatic trigger | Step 11A | `on:` block | Actions run |
| **S4** SAST runs | Step 11A | `sast` job | job log |
| **S5** Detect & classify | Step 11A (ERROR→high, CWE-89, OWASP A03) | rule metadata | `11-semgrep-finding.png` |
| **S6** Report + blocking policy | Step 11A | `gate.sh` | PR comment, blocked merge |
| **S7** Deploy to test env | Step 11B, `deploy` job | `docker-compose.yml` | pipeline graph |
| **S8** DAST with OWASP ZAP | Step 11B, `dast` job | `zap-rules.tsv` | `zap.html` |
| **S9** Load with k6/JMeter | Steps 10, 11B | `load/k6-load.js` | k6 summary |
| **S10** CPU, RAM, response time in Grafana | Steps 10, 11B | `webmail-performance.json` | `10-grafana-load.png` |
| **D1** Architecture + justification | Part 2 | this file | diagram |
| **D2** Pipeline configs | Step 8 | `.github/workflows/` | — |
| **D3** SAST/DAST/SCA/secret configs | Step 7 | `security/`, `.gitleaks.toml`, `.trivyignore.yaml` | reports |
| **D4** Collectors / metrics / logs / traces | Step 5 | `monitoring/`, `observability.py` | — |
| **D5** Security / availability / performance dashboards | Step 6.1 | `grafana/dashboards/` | screenshots |
| **D6** Trigger rules + notification demo | Steps 6.2, 6.3, 11C | `alert.rules.yml`, `alertmanager.yml` | Mailpit |
| **D7** Documentation | This walkthrough + report (step 12) | `WALKTHROUGH.md`, `README.md` | — |
| **D8** Practical presentation | Step 11 | — | recording |
| Integrated, not two projects | Section 2.1 | Pushgateway + shared alerting | Security dashboard |

---

## Appendix A: Troubleshooting

| Symptom | Fix |
|---|---|
| `cadvisor` target DOWN, or no container metrics on Docker Desktop | cAdvisor needs a Linux host. It works on the Ubuntu VM. On Docker Desktop (Windows/macOS) some mounts don't exist, so use the VM for S10 |
| Alloy shows no logs | Check that `/var/run/docker.sock` is mounted, and look at `docker logs alloy`. The UI at `http://alloy:12345` (internal) shows the component graph |
| ZAP: `permission denied` writing reports | The `reports/` folder must be writable by uid 1000 (`chmod 777 reports`, as done in the workflow) |
| `gate: jq is required` | `sudo apt-get install -y jq` on the VM (preinstalled on GitHub-hosted runners) |
| `$'\r': command not found` when running `gate.sh` | The file has CRLF line endings. `.gitattributes` forces LF; on an existing checkout run `git add --renormalize .` |
| Deploy job waits forever | The runner is offline, or lacks the `webmail-test` label: *Settings → Actions → Runners* |
| Prometheus doesn't pick up new rules | `curl -X POST http://127.0.0.1:9090/-/reload` (lifecycle API enabled) |
| Grafana dashboards empty right after start-up | Wait 1–2 scrape intervals and generate traffic (k6). The k6 panels only fill during a load test |

## Appendix B: Results of the local verification

These checks were run on a Windows 11 PC with Docker Desktop 29.8 (WSL2) on 2026-12-08, before anything was
pushed to GitHub. Everything that needs GitHub or the Linux VM is listed under "Not verified locally".

| Check | Result |
|---|---|
| `pytest --cov=app` | **16 passed**, coverage 95 % |
| YAML parsing of all 13 YAML files, JSON parsing of the 3 dashboards | all OK |
| `docker compose config` | OK |
| `actionlint` on the workflow | no errors (after declaring the runner label and fixing one shellcheck warning) |
| `promtool check config` (scrape config + rules) | SUCCESS, 16 alert/recording rules |
| `amtool check-config` | OK (1 route tree, 2 receivers, 1 inhibit rule) |
| `docker compose up -d --build` | all 12 containers running, webmail healthy |
| Prometheus targets | 12/12 UP (webmail, node, cadvisor, pushgateway, 2 blackbox probes, Loki, Tempo, Alloy, Alertmanager, Grafana, Prometheus) |
| Logs | JSON logs in Loki with `event` labels (`login_failed`, `csrf_rejected`, `email_sent`…) and `trace_id` |
| Traces | `service.name=webmail` traces visible in Tempo |
| Grafana | 4 data sources provisioned; 3 dashboards in folder "Webmail DevSecOps"; all 37 panel queries valid |
| Gitleaks (tracked files) | no leaks |
| Semgrep (registry + custom rules, 196 rules) | 0 findings on clean code |
| Trivy fs (deps + Dockerfile) | 0 findings |
| Trivy image | 0 critical, 0 HIGH with a fix; 47 HIGH without a fix (accepted, reported as medium) |
| OWASP ZAP baseline 2.17.1 | 0 FAIL, 66 PASS, 1 informational warning |
| `gate.sh code` / `image` / `dast` on clean code | **PASSED** (exit 0) |
| Step 11 vulnerable `search_inbox` | Semgrep `webmail-sql-injection` ERROR → gate **BLOCKED** (exit 1); `test_search_sql_injection_is_harmless` fails too |
| SQLi rule variants (f-string, `+`, `%`, `.format`, plus parameterized controls) | 4/4 caught, 0 false positives |
| Blocked result pushed to Pushgateway | `SecurityGateBlocked` FIRING → e-mail to `security@`; RESOLVED after a passing push |
| k6 (20 VUs, 80 s) | 3,037 requests, 0 % errors, p95 82 ms, every threshold passed; metrics in Prometheus |
| `TrafficAnomaly` (z-score) | fired during the k6 ramp-up, then resolved, and e-mailed |
| Brute force (≈ 50 failed logins/min) | `LoginBruteForce` FIRING → e-mail to `security@` |
| `docker compose stop webmail` | `WebmailDown` FIRING → e-mail to `ops@`; RESOLVED after restart |

**Problems found by these checks, and fixed in both the code and this document:**

1. The Alloy log collector shipped the logs of *every* container on the host. It now filters on the compose
   project `webmail`.
2. The first SQLi Semgrep rule missed the step 11 vulnerability (a false negative). It was rewritten (see step 7.6).
3. Trivy found fixable HIGH CVEs in the image (OpenSSL, zstd, `setuptools` 70.3.0). Fixed with `apt-get upgrade`
   and the move to `python:3.13-slim`. Trivy still reports `setuptools` 70.3.0 even though no setuptools file
   exists in the image. That false positive is recorded, scoped to that exact package and with an expiry date,
   in `.trivyignore.yaml` (which replaced the plain `.trivyignore`).
4. ZAP reported a missing `Cross-Origin-Embedder-Policy` header. It is now set, and covered by a test.
5. The error-ratio recording rule returned *no data* instead of 0 when there were no 5xx responses. Added `or vector(0)`.
6. The k6 duration panel used the wrong unit (k6 writes seconds) and showed one series per URL. Fixed.
7. Stat panels showed stale series from earlier commits. They now use instant queries.
8. Semgrep flagged GitHub Actions pinned by tag. Actions are now pinned to commit SHAs (checkout v7.0.1,
   setup-python v7.1.0, upload-artifact v7.0.2, download-artifact v8.0.2, codeql-action v4.39.5).
9. Scanner image versions were updated to ones that exist: Semgrep 1.187.0, Trivy 0.77.0, Gitleaks v8.30.1,
   ZAP 2.17.1, k6 2.4.0.

**Not verified locally (needs the VM or GitHub):**

* The GitHub Actions run itself: hosted and self-hosted jobs, artefacts, the PR comment, SARIF upload, branch
  protection. The workflow passes `actionlint`, and every command in it was run by hand.
* Per-container CPU and RAM from cAdvisor. On Docker Desktop (WSL2) cAdvisor only sees the root cgroup, so the
  "Container CPU / memory" panels and the `ContainerHigh*` alerts stay empty there. They work on a Linux Docker
  host such as the Ubuntu VM. Host CPU and RAM (node-exporter) work everywhere.

**Live run on GitHub (2026-12-08), after the local checks:**

| Check | Result |
|---|---|
| Repository | public `bedistekayaa/webmail-devsecops`, environment `test` with 3 secrets, runner `wsl-webmail-test` (labels `self-hosted, Linux, X64, webmail-test`) |
| Branch protection on `main` | 5 required checks (Unit tests, Gitleaks, Semgrep, Trivy, Security gate (code)), strict, applies to admins, no force push or deletion |
| Run 48625348971 (push to `main`, `1133657`) | 8 jobs green including deploy, ZAP and k6; *Publish security metrics* hit `ETIMEDOUT` downloading artefacts on the self-hosted runner (fixed below) |
| PR #1 `feature/fast-search` (S1–S6) | vulnerable `search_inbox` → Semgrep high 1 at `app/db.py:86` → gate **BLOCKED**, PR comment posted, code-scanning alert, unit test failed, merge **blocked**; `SecurityGateBlocked` e-mail to `security@` |
| PR #1 fix commit | parameterised query, `%` and `_` matched literally (`ESCAPE`), new test `test_search_wildcards_are_literal` (16 tests) → every check green → merged (`0eebd1b`) |
| PR #2, PR #3 (CI) | the runner's Node gave up on connections after 250 ms (`ETIMEDOUT`); `NODE_OPTIONS=--network-family-autoselection-attempt-timeout=2000` for the whole workflow, plus a retried artefact download |
| Run 48638187124 (push to `main` `bd8059e`, S7–S9) | all 9 jobs green in about 6 min; gates code/image/dast PASSED (image: 0 critical, 0 high, 102 medium incl. 47 HIGH without fix, 86 low); ZAP 0 high/0 medium; k6 smoke p95 100.8 ms, 325/325 checks |
| 20-VU k6 run against the deployed stack (S10) | 3,645 requests, 0 % errors, 100 % checks, **p95 1.79 s: the 500 ms threshold failed**. Per endpoint p95: `/login` 1.99 s, `/inbox` 0.90 s, `/sent` 0.86 s. `HighLatencyP95`, `LatencyAnomaly` and `TrafficAnomaly` fired and were e-mailed |

**Performance fix (after the live run).** The first 20-VU run against the deployed stack failed (p95 1.79 s).
Diagnosis and fix:

1. The inbox and sent pages listed *every* message with no index, and each k6 iteration sends a mail, so pages got
   slower during the test. They now show the latest 50 messages (`PAGE_SIZE`), with indexes on `(recipient, id)`
   and `(sender, id)`, and a new test `test_mailbox_pages_are_bounded` (15 tests now). Alone, this gave p95 1.52 s.
2. One password check (werkzeug scrypt, N=32768) costs about 113 ms of CPU in the container, and the test logs in on
   every iteration. `docker stats` showed the container pinned at 100 % of its 1-CPU limit. `hashlib.scrypt`
   releases the GIL, so the 8 gunicorn threads can use more cores: the limit is now `cpus: "2.0"`. The hash cost
   was deliberately *not* lowered.
3. `ContainerHighCPU` now divides usage by the container's CPU limit (quota / period) instead of comparing with a
   fixed 0.8 cores.

| 20 VUs, 30 s ramp + 150 s hold | Before | Paging only | Paging + 2 CPUs |
|---|---|---|---|
| Requests | 3,645 (16.9/s) | 3,987 (18.8/s) | 5,967 (27.8/s) |
| Errors / checks | 0 % / 100 % | 0 % / 100 % | 0 % / 100 % |
| p95 | 1.79 s | 1.52 s | **245 ms** (threshold passed) |
| p95 `/login` / `/inbox` | 1.99 s / 0.90 s | — | 0.52 s / 0.15 s |

> The 20-VU load tests above were run on the same code before the repository was re-created; the scanner
> reports in `docs/evidence/scan-reports/` come from run 48638187124 (`bd8059e`).
