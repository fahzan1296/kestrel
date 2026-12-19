#!/usr/bin/env bash
# Kestrel — no_std gate: the engine core must not depend on the standard
# library, the heap, or the core library. Only the crate's own modules and
# primitive types are allowed. The single permitted `core` reference is the
# panic handler signature, which the compiler fixes to `core::panic::PanicInfo`.
set -uo pipefail

root=${1:-src/core}
failed=0

# Direct std/alloc usage is forbidden anywhere in the engine core.
# `crate::core::...` paths are the crate's own module tree and are allowed.
stdlib_pattern='(^|[^A-Za-z0-9_])(std|alloc)::'

# Any other `core::` path is forbidden; the panic handler is allowed.
core_pattern='(^|[^A-Za-z0-9_])core::'

while IFS= read -r file; do
    if grep -nE "$stdlib_pattern" "$file" | grep -v 'crate::' | grep -vE '^[0-9]+:\s*//' ; then
        echo "FAIL: $file uses std/alloc directly"
        failed=1
    fi

    if grep -nE '^use\s+(std|alloc)\b' "$file"; then
        echo "FAIL: $file imports std/alloc"
        failed=1
    fi

    if grep -nE 'extern\s+crate\s+(std|alloc)\b' "$file"; then
        echo "FAIL: $file declares extern crate std/alloc"
        failed=1
    fi

    if grep -nE "$core_pattern" "$file" | grep -v 'crate::' | grep -v 'core::panic::PanicInfo' | grep -vE '^[0-9]+:\s*//' ; then
        echo "FAIL: $file uses the core crate directly"
        failed=1
    fi
done < <(find "$root" -type f -name '*.rs' | sort)

if (( failed == 0 )); then
    echo "OK: no_std (no std/alloc/core in $root/)"
fi

exit "$failed"
