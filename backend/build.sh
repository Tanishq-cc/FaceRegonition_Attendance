#!/usr/bin/env bash
set -euo pipefail

python -m pip install --upgrade pip
python -m pip install "cmake>=3.25,<4"
python -m pip install -r requirements.txt
python manage.py collectstatic --noinput
