"""Generates normal requests, client errors (4xx), server errors (5xx) and slow requests.

Works on Windows, macOS and Linux (only needs Python 3, no extra packages).

Usage:
    python scripts/generate_traffic.py [rounds]      (default 30)
    BASE_URL=http://localhost:5000 python scripts/generate_traffic.py 10
"""
import os
import sys
import time
import urllib.error
import urllib.request

BASE = os.getenv("BASE_URL", "http://localhost:5000")
ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 30


def call(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=10) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:      # 4xx / 5xx are expected here
        return exc.code
    except urllib.error.URLError as exc:
        sys.exit(f"Cannot reach {BASE}: {exc.reason}. Is 'docker compose up' running?")


for i in range(1, ROUNDS + 1):
    call(f"/calculate?op=add&a={i}&b=7")              # 200
    call(f"/calculate?op=multiply&a={i}&b=3")         # 200
    call(f"/convert?value={i}&from=km&to=mi")         # 200
    call(f"/convert?value={i}&from=c&to=f")           # 200
    call("/calculate?op=divide&a=1&b=0")              # 400 -> WARNING log
    if i % 5 == 0:
        call("/calculate?op=power&a=10&b=1000")       # 500 -> ERROR log
        call("/calculate?op=add&a=1&b=1&delay_ms=1500")   # slow request
    time.sleep(0.5)

print(f"Done: {ROUNDS} rounds sent to {BASE}")
