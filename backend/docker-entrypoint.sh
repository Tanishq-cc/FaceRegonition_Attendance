#!/bin/sh
set -e

mkdir -p /app/media
chown appuser:appuser /app/media
exec gosu appuser "$@"
