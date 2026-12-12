#!/bin/bash
set -eu
# Source configure.sh before invoking from repository root. All results go to a new or resumable directory.
out=${1:-.local/reproduced}
mkdir -p "$out"/{main,dose,checks}
for t in Lift Stack Door PickPlaceCan PickPlaceBread NutAssemblySquare NutAssemblyRound TwoArmLift TwoArmHandover; do
    python bench.py run "$t" 1000 1100 "$out/main"
    python residual.py "$t" 1000 1025 "$out/dose"
    python audit.py logs "$out/checks" "$t"
done
for suite in object spatial goal; do
    for i in {0..9}; do python audit.py logs "$out/checks" "$suite$i"; done
done
python blind_check.py logs "$out/pairs"
for t in Door NutAssemblyRound; do python decompose.py "$t" 1000 1100 "$out/main" "$out/components"; done
python reset_check.py "$out/door_reset.csv"
for w in {0..5}; do python matched.py logs "$out/matched" "$w"; done
