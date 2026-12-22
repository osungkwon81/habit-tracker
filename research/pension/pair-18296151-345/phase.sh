set -eu
phase=$1
work=$2
first=$3
second=$4
clang++ -std=c++17 -O3 -Wall "step$phase.cpp" -o "$work/stage$phase"
for track in T H; do
    end=$first
    if [ "$track" = H ]; then end=$second; fi
    "$work/stage$phase" "$phase" "$track" "$end"
    "$work/stage$phase" "$phase" "$track" replay
done
date -u
