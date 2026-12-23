"""ESOF401 Final Assignment - small calculator / unit converter API.

Endpoints:
    GET /calculate?op=add&a=2&b=3   -> basic calculator
    GET /convert?value=10&from=km&to=mi -> unit converter
    GET /health                      -> application status
    GET /metrics                     -> Prometheus metrics
"""
import json
import logging
import math
import os
import sys
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Histogram,
                               generate_latest)

STUDENT_NAME = os.getenv("STUDENT_NAME", "Merve Ozgul")
STUDENT_ID = os.getenv("STUDENT_ID", "20232022024")
START_TIME = time.time()

# --------------------------------------------------------------------------
# Structured JSON logging (one JSON object per line -> easy for Loki to parse)
# --------------------------------------------------------------------------
class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "message": record.getMessage(),
            "student_id": STUDENT_ID,
        }
        entry.update(getattr(record, "extra_fields", {}))
        return json.dumps(entry)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("esof401")
logger.setLevel(logging.INFO)
logger.handlers = [handler]
logger.propagate = False


def log(level, message, **fields):
    logger.log(level, message, extra={"extra_fields": fields})


# --------------------------------------------------------------------------
# Prometheus metrics
# --------------------------------------------------------------------------
REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP request latency in seconds",
    ["endpoint"],
)

app = Flask(__name__)


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def record_request(response):
    # Use the route pattern (not the raw URL) so label cardinality stays small.
    endpoint = request.url_rule.rule if request.url_rule else "unmatched"
    duration = time.perf_counter() - g.start
    REQUESTS.labels(request.method, endpoint, response.status_code).inc()
    LATENCY.labels(endpoint).observe(duration)

    if endpoint not in ("/metrics", "/health"):
        level = logging.INFO
        if response.status_code >= 500:
            level = logging.ERROR
        elif response.status_code >= 400:
            level = logging.WARNING
        log(level, "request handled", method=request.method, path=request.path,
            status=response.status_code, duration_ms=round(duration * 1000, 2))
    return response


# --------------------------------------------------------------------------
# Business logic
# --------------------------------------------------------------------------
OPERATIONS = {
    "add": lambda a, b: a + b,
    "subtract": lambda a, b: a - b,
    "multiply": lambda a, b: a * b,
    "divide": lambda a, b: a / b,
    "power": lambda a, b: math.pow(a, b),
}

# Linear units are converted through a base unit (metre / kilogram).
LENGTH = {"m": 1.0, "km": 1000.0, "mi": 1609.344, "ft": 0.3048}
MASS = {"kg": 1.0, "lb": 0.45359237, "g": 0.001}
TEMPERATURE = {"c", "f", "k"}


def convert_temperature(value, src, dst):
    celsius = {"c": value, "f": (value - 32) * 5 / 9, "k": value - 273.15}[src]
    return {"c": celsius, "f": celsius * 9 / 5 + 32, "k": celsius + 273.15}[dst]


def convert_units(value, src, dst):
    for table in (LENGTH, MASS):
        if src in table and dst in table:
            return value * table[src] / table[dst]
    if src in TEMPERATURE and dst in TEMPERATURE:
        return convert_temperature(value, src, dst)
    raise ValueError(f"cannot convert from '{src}' to '{dst}'")


def error(message, status):
    return jsonify({"error": message}), status


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.route("/calculate")
def calculate():
    op = request.args.get("op", "")
    try:
        a = float(request.args["a"])
        b = float(request.args["b"])
    except (KeyError, ValueError):
        return error("query parameters 'a' and 'b' must be numbers", 400)
    if op not in OPERATIONS:
        return error(f"unknown op '{op}', use one of {sorted(OPERATIONS)}", 400)

    # Optional artificial delay (max 2 s) used to demonstrate slow requests
    # on the latency panel of the Grafana dashboard.
    try:
        delay_ms = min(max(int(request.args.get("delay_ms", 0)), 0), 2000)
    except ValueError:
        delay_ms = 0
    if delay_ms:
        time.sleep(delay_ms / 1000)

    try:
        result = OPERATIONS[op](a, b)
    except ZeroDivisionError:
        return error("division by zero", 400)
    except OverflowError:
        # Unexpected for the caller -> real server-side error (HTTP 500).
        return error("result too large to compute", 500)
    return jsonify({"op": op, "a": a, "b": b, "result": result})


@app.route("/convert")
def convert():
    try:
        value = float(request.args["value"])
    except (KeyError, ValueError):
        return error("query parameter 'value' must be a number", 400)
    src = request.args.get("from", "").lower()
    dst = request.args.get("to", "").lower()
    try:
        result = convert_units(value, src, dst)
    except ValueError as exc:
        return error(str(exc), 400)
    return jsonify({"value": value, "from": src, "to": dst, "result": round(result, 6)})


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "student_id": STUDENT_ID,
    })


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


log(logging.INFO, "application started", student_name=STUDENT_NAME)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
