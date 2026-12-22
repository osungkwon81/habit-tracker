#!/bin/bash
set -eu
mkdir -p result/main result/reserve
while [ ! -f base.done ]; do
    if [ "$(date +%s)" -gt "$(($(cat start.time)+1250))" ]; then exit 41; fi
    sleep 8
done
shasum -a 256 -c base.sha256 > result/base.check
shasum -a 256 -c train.sha256
./runner main 1106 1255 2101 2200 >main.log
./runner reserve 1106 1255 3001 3010 >reserve.log
date +%s > deck.done
./count main 2101 2200 2 > exact-1.log &
p1=$!
./count main 2102 2200 2 > exact-2.log &
p2=$!
wait "$p1"
wait "$p2"
./count reserve 3001 3010 1 > exact-more.log
date +%s >exact.done
