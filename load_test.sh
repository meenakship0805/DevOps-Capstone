#!/usr/bin/env bash
# Generates mixed traffic so the dashboards and alerts have data.
URL="${1:-http://localhost:5000}"
for i in $(seq 1 200); do
  curl -s "$URL/" >/dev/null
  curl -s "$URL/order/$((RANDOM % 500))" >/dev/null
  if (( i % 5 == 0 )); then curl -s "$URL/slow" >/dev/null; fi
  if (( i % 7 == 0 )); then curl -s "$URL/error" >/dev/null; fi
done
echo "Sent traffic to $URL"
