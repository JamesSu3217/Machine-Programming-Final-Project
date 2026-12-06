#!/usr/bin/env bash
# One-time setup: installs WebPPL locally (into ./node_modules) and runs the self-test.
set -e
cd "$(dirname "$0")"

if ! command -v node >/dev/null 2>&1; then
  echo "Node.js is required. On a Mac: 'brew install node', or download the installer from https://nodejs.org"
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is required (3.8 or newer)."
  exit 1
fi
echo "node $(node --version) | $(python3 --version)"

npm install --no-audit --no-fund
echo
python3 selftest.py
