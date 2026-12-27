#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "${CODESPACES:-}" != true ]]; then
  echo "Run this script only in the GitHub Codespaces environment." >&2
  exit 1
fi
sudo service mariadb start
python cloud/init.py
source instance/cloud.env
exec python -m gunicorn --bind 0.0.0.0:5003 --workers 1 --threads 4 --timeout 45 app:app
