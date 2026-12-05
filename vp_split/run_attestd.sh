#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/daemon"
exec python3 attestd.py "$@"
