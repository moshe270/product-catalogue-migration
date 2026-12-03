#!/usr/bin/env bash
set -e
python3 src/migrate.py
python3 -m unittest discover -s tests -v
