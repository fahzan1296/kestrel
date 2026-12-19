#!/usr/bin/env bash
# Kestrel — purity gate: the implementation is Rust 2024 plus shell glue for
# the gates themselves. No other language appears on the build path.
set -uo pipefail

failed=0

# No source files from other languages are allowed in the repository.
if find . \( -name .git -o -name build -o -name target \) -prune -o \
        -type f \( -name '*.py' -o -name '*.pyc' -o -name '*.cp' \) -print | grep -q .; then
    echo "FAIL: non-Rust source files found in repository"
    failed=1
fi

# Build and source files must not reference other language toolchains.
pattern='(^|[^a-z0-9-])(python|pip|poetry|conda)([^a-z0-9-]|$)'
self_file=./tools/check-pure.sh

list_sources() {
    find . \( -name .git -o -name build -o -name target \) -prune -o -type f \
        \( -name 'Makefile' -o -name '*.sh' -o -name '*.rs' -o -name '*.toml' \) -print
}

if list_sources | grep -vxF "$self_file" | xargs grep -niE "$pattern"; then
    echo "FAIL: build or source references a non-Rust toolchain"
    failed=1
fi

if (( failed == 0 )); then
    echo "OK: pure (Rust + shell only)"
fi

exit "$failed"
