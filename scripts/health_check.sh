#! /usr/bin/env sh

set -e

echo "checking"
# No -f, and `|| true`: under set -e a failed curl stopped the script before the alert.
status="$(curl -sw '%{http_code}' "https://dev.tacomawatersheds.com/ping?worker=true" -o /dev/null || true)"
echo $status
if [ ${status[0]} == "200" ]; then
  echo "DEV OK"
else
  echo "DEV NOT RESPONDING"
  make alert-dev-unreachable
fi

status="$(curl -sw '%{http_code}' "https://tacomawatersheds.com/ping?worker=true" -o /dev/null || true)"
echo $status
if [ ${status[0]} == "200" ]; then
  echo "PROD OK"
else
  echo "PROD NOT RESPONDING"
  make alert-prod-unreachable
fi
