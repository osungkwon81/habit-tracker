set -eu
work=$1
python3 -B review.py H4 T4
python3 -B isolated.py "$work" A P T1 T2 T3 T4 H1 H2 H3 H4
"$work/virtual" "$work/virtual.dat" "$work/layers.dat" final
python3 -B make_report.py
node check_report.js
date -u
