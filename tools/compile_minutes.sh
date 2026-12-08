#!/usr/bin/env bash
# Compile a student's -bydate.tex and its -bytopic.tex. Usage: compile_minutes.sh <path to -bydate.tex>
# On failure, prints the LaTeX error lines and exits 1.
set -u
f="$1"; dir=$(dirname "$f"); bydate=$(basename "$f"); bytopic="${bydate%-bydate.tex}-bytopic.tex"
cd "$dir" || exit 1
for t in "$bydate" "$bytopic"; do
  [ -e "$t" ] || continue
  if ! latexmk -pdf -interaction=nonstopmode -halt-on-error "$t" > "/tmp/$t.log" 2>&1; then
    echo "FAILED: $t"
    grep -A3 '^!' "/tmp/$t.log" | head -20
    exit 1
  fi
  latexmk -c "$t" >/dev/null 2>&1
done
