#!/bin/bash
set -eu
work=$1
sed '/^int main(int argc/,$d' select.cpp > "$work/frozen.hpp"
clang++ -std=c++17 -mcpu=native -O3 -I. -I"$work" coverage.cpp -o "$work/coverage"
python3 -u coverage.py "$work" > coverage.log
