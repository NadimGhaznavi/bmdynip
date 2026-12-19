#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONPATH PYTHONHOME BMDYNIP_TEST_DB_SOCKET BMDYNIP_TEST_CHROME BMDYNIP_CONTAINER
venv=$(mktemp -d)
trap 'rm -rf -- "$venv"' EXIT
python3.13 -m venv "$venv"
"$venv/bin/python" -m pip install --only-binary=:all: --require-hashes -r deploy/container/requirements.txt
"$venv/bin/python" -m pip check
"$venv/bin/python" -B -m unittest discover -s tests -q
