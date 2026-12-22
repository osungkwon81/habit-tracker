#!/bin/bash
set -eu
work="$1"
clang++ -std=c++17 -mcpu=native -O3 -I. -I"$work" null.cpp -o "$work/null"
shasum -a 256 "$work/null" null.cpp 동시비교.md > null-lock.sha256
end=$(( $(cat start.utc) + 1780 ))
while [ ! -f special-lock.json ]; do
   if [ "$(date +%s)" -ge "$end" ]; then exit 2; fi
   sleep 2
done
"$work/null" "$work" "$end" > null.log
