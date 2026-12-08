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
