#!/usr/bin/env bash
# Kestrel — structure gate: max 5 files per folder and max 250
# SLOC per code file. Blank lines and comments are not counted as SLOC.
#
# VALID COMMENT LINES (after trim): "", "//", "/*", "*", "#". Everything
# else is not a comment and counts as code.
set -uo pipefail

root=${1:-.} # root directory to check (optional argument)
max_files=5 # hard limit on files per folder
max_sloc=250 # hard limit on SLOC per code file
failures=() # collected violation messages

# count SLOC of a code file (blank + comment lines skipped).
sloc_file() {
    local f=$1
    awk '
        { line = $0
          sub(/^[ \t\r]+/, "", line)           # trim leading whitespace
          sub(/[ \t\r]+$/, "", line)           # trim trailing whitespace
          if (line == "") next                  # empty line
          if (line ~ /^\/\//) next              # single-line comment
          if (line ~ /^\/\*/) next              # block comment start
          if (line ~ /^\*/)  next               # block comment content/end
          if (line ~ /^#/)  next                # preprocessor/macro
          n++                                    # active code line
        }
        END { print n + 0 }' "$f"
}

# traverse every folder under root, excluding git/build/target caches.
# Files directly in the folder (git worktree metadata .git pointers not counted).
# Repository root excluded from 5-file limit (all root files valid);
# still subject to SLOC per file.
while IFS= read -r dir; do
    if [ "$dir" = "$root" ]; then
        continue
    fi
    count=$(find "$dir" -maxdepth 1 -type f ! -path '*/.git' | wc -l)
    if (( count > max_files )); then
        failures+=("$dir contains $count files (max $max_files)")
    fi
done < <(find "$root" -type d \( -name .git -o -name build -o -name target -o -name node_modules -o -name __pycache__ \) -prune -o -type d -print)

# traverse every code file checked (Rust, shell, Makefile, TOML).
while IFS= read -r file; do
    n=$(sloc_file "$file") # count SLOC of this file
    if (( n > max_sloc )); then
        failures+=("$file $n SLOC (max $max_sloc)")
    fi
done < <(find "$root" \( -path "$root/.git" -o -path "$root/build" -o -path "$root/tools/target" -o -name __pycache__ \) -prune -o -type f \
    \( -name '*.c' -o -name '*.h' -o -name '*.ld' -o -name '*.sh' -o -name 'Makefile' -o -name '*.py' -o -name '*.rs' \) -print)

if (( ${#failures[@]} == 0 )); then
    echo "OK: structure (max $max_files files/folder, max $max_sloc SLOC/file)"
else
    for f in "${failures[@]}"; do
        echo "FAIL: $f"
    done
fi

exit "${#failures[@]}"