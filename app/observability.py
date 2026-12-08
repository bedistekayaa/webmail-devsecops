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
