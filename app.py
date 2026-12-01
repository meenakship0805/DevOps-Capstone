"""Lab 3 application: Flask service with Prometheus metrics, JSON logs
and feature flags.

Author: Srishti Kainth (2301730175)
"""
import json
import logging
import os
import random
import sys
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

APP_VERSION = os.getenv("APP_VERSION", "3.0")


# ---------- Feature flags ----------
def flag(name, default=False):
    """Read a boolean feature flag from the environment (FEATURE_<NAME>)."""
    value = os.getenv(f"FEATURE_{name.upper()}", str(default))
    return value.strip().lower() in ("1", "true", "yes", "on")


# ---------- Structured JSON logging ----------
class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)),
            "level": record.levelname,
            "service": "lab3-app",
            "msg": record.getMessage(),
        }
        entry.update(getattr(record, "extra_fields", {}))
        return json.dumps(entry)


log = logging.getLogger("lab3")
_handler = logging.StreamHandler(sys.stdout)
_handler.setFormatter(JsonFormatter())
log.addHandler(_handler)
log.setLevel(logging.INFO)

# ---------- Prometheus metrics ----------
REQUESTS = Counter("app_requests_total", "HTTP requests", ["method", "endpoint", "status"])
LATENCY = Histogram("app_request_latency_seconds", "Request latency", ["endpoint"])
ORDERS = Counter("app_orders_total", "Orders placed", ["discount"])

app = Flask(__name__)


@app.before_request
def _start_timer():
    g.start = time.time()


@app.after_request
def _record(resp):
    if request.path != "/metrics":
        elapsed = time.time() - g.start
        REQUESTS.labels(request.method, request.path, resp.status_code).inc()
        LATENCY.labels(request.path).observe(elapsed)
        log.info("request", extra={"extra_fields": {
            "method": request.method, "path": request.path,
            "status": resp.status_code, "latency_ms": round(elapsed * 1000, 2)}})
    return resp


@app.route("/")
def index():
    data = {"service": "lab3-app", "version": APP_VERSION}
    if flag("new_ui"):
        data["ui"] = "v2"
        data["banner"] = "Welcome to the new dashboard!"
    else:
        data["ui"] = "v1"
    return jsonify(data)


@app.route("/order/<float:price>")
@app.route("/order/<int:price>")
def order(price):
    discount = flag("discount")
    final = round(price * 0.9, 2) if discount else float(price)
    ORDERS.labels(str(discount).lower()).inc()
    return jsonify(price=float(price), discount_applied=discount, final_price=final)


@app.route("/slow")
def slow():
    time.sleep(random.uniform(0.1, 0.8))
    return jsonify(status="done")


@app.route("/error")
def error():
    log.error("simulated failure", extra={"extra_fields": {"path": "/error"}})
    return jsonify(error="simulated failure"), 500


@app.route("/flags")
def flags():
    return jsonify(new_ui=flag("new_ui"), discount=flag("discount"))


@app.route("/health")
def health():
    return jsonify(status="UP", version=APP_VERSION)


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))  # nosec B104
