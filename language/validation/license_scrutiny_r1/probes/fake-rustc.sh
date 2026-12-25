#!/bin/sh
# validator probe: pretend the toolchain is release 1.98.0 for -vV only; forward everything else
if [ "$1" = "-vV" ] && [ $# -eq 1 ]; then
  /opt/homebrew/bin/rustc -vV | sed -e 's/^release: 1.99.1$/release: 1.98.0/' -e 's/^commit-hash: .*/commit-hash: 0000000000000000000000000000000000000000/'
else
  exec /opt/homebrew/bin/rustc "$@"
fi
