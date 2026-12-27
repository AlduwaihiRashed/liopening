#!/bin/sh
cd "$(dirname "$0")" || exit 1
if ! python3 --version >/dev/null 2>&1; then
  echo "Python 3 is missing. Get it free from https://www.python.org/downloads/"
  exit 1
fi
exec python3 app.py
