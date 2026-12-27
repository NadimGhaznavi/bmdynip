#!/bin/sh
# Emit the fresh cluster schema. Leave the legacy socket installation unchanged.
set -eu
cd "$(dirname "$0")/../.."
sed -e 's/ CHARACTER SET ascii COLLATE ascii_bin//g' \
    -e '/^CREATE TABLE IF NOT EXISTS DnsAllocation/,$!s/ COLLATE utf8mb4_bin//g' \
    -e 's/DEFAULT CHARSET=utf8mb4;/DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;/g' \
    schema/bmdynip-schema-v1.sql
cat schema/container.sql
