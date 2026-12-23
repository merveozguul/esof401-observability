#!/usr/bin/env bash
# Generates normal requests, client errors (4xx), server errors (5xx) and slow requests.
# Usage: ./scripts/generate_traffic.sh [rounds]   (default 30)
BASE=${BASE_URL:-http://localhost:5000}
ROUNDS=${1:-30}

for i in $(seq 1 "$ROUNDS"); do
  curl -s "$BASE/calculate?op=add&a=$i&b=7"            > /dev/null   # 200
  curl -s "$BASE/calculate?op=multiply&a=$i&b=3"        > /dev/null   # 200
  curl -s "$BASE/convert?value=$i&from=km&to=mi"        > /dev/null   # 200
  curl -s "$BASE/convert?value=$i&from=c&to=f"          > /dev/null   # 200
  curl -s "$BASE/calculate?op=divide&a=1&b=0"           > /dev/null   # 400 (warning log)
  if (( i % 5 == 0 )); then
    curl -s "$BASE/calculate?op=power&a=10&b=1000"      > /dev/null   # 500 (error log)
    curl -s "$BASE/calculate?op=add&a=1&b=1&delay_ms=1500" > /dev/null # slow request
  fi
  sleep 0.5
done
echo "Done: $ROUNDS rounds sent to $BASE"
