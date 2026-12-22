set -eu
work=$1
phase=$2
stop=$3
clang++ -std=c++17 -O3 -Wall "s$phase.cpp" -o "$work/phase$phase"
start=$(date +%s)
for track in 0 1 2
do
    end=$((start+(stop-start)*(track+1)/3))
    "$work/phase$phase" "$phase" "$track" "$end"
done
date -u
