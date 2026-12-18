#!/bin/sh
# Run from anywhere inside the checkout. Stop on the first failed check.
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python3 tools/build.py
python3 tools/build.py --preview
python3 tests/content.py
python3 tests/publishing.py
python3 tests/domain.py
python3 tests/cloudflare.py
TEST_SITE=dist python3 tests/interactions.py
TEST_SITE=dist python3 tests/first_look.py
TEST_SITE=dist python3 tests/illustrations.py
TEST_SITE=dist python3 tests/discovery.py
TEST_SITE=preview python3 tests/discovery.py
python3 tests/reader.py
TEST_SITE=dist python3 tests/layout.py
TEST_SITE=preview python3 tests/layout.py
git diff --check
