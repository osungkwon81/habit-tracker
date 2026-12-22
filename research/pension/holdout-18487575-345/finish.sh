set -eu
work=$1
appcheck=$2
python3 -B lock.py
python3 -B release.py
for stage in 1 2 3 4 5 6 7 8 9 10
do
    for track in 0 1 2
    do
        "$work/phase$stage" "$stage" "$track" test
    done
done
python3 -B pack.py
java -Xmx384m -cp "$(cat "$appcheck/cp")" com.habittracker.data.lotto.AuditKt A P H R1 B1 H1 R2 B2 H2 R3 B3 H3 R4 B4 H4 R5 B5 H5 R6 B6 H6 R7 B7 H7 R8 B8 H8 R9 B9 H9 R10 B10 H10
python3 -B summarize.py
