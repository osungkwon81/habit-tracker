#!/bin/bash
set -eu
prev=../1105-1254-lab1-coverage-20261217
pre3=../1106-1255-lab3-20261219
mkdir -p input logs records results
if [ ! -e start.time ]; then date +%s >start.time; fi
src=../../../app/src/main/java/com/habittracker/data/lotto
for t in LottoBalancedI09 LottoLaboratoryPool LottoHedgePool LotteryPrizeDiagnostics; do cmp "$src/$t.kt" "$prev/source/$t.kt"; done
(cd "$prev" && shasum -a 256 -c freeze.sha256) >logs/source
(cd "$pre3" && shasum -a 256 -c base.sha256 && shasum -a 256 -c oldbase.sha256 && shasum -a 256 -c inputs.sha256) >logs/reuse
cp "$pre3/draws.tsv" draws.tsv
cp "$pre3/signals.bin" signals.bin
shasum -a 256 Board.kt prepare.sh 설계.md start.time draws.tsv signals.bin "$prev"/source/*.kt "$prev"/{common,exact}.hpp "$pre3"/{arms,geometry}.hpp >plan.sha256
export JAVA_HOME="/Applications/Android Studio 3.app/Contents/jbr/Contents/Home"
kotlin="/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc"
android="$HOME/Library/Android/sdk/platforms/android-35/android.jar"
"$kotlin/bin/kotlinc" -jvm-target 17 -classpath "$android" -d anchor.jar "$prev"/source/Lotto*.kt "$prev"/source/Batch.kt Board.kt
"$JAVA_HOME/bin/java" -Xmx1850m -XX:ActiveProcessorCount=4 -cp "anchor.jar:$kotlin/lib/kotlin-stdlib.jar:$android" com.habittracker.data.lotto.BoardKt "$prev" "$pre3" >logs/anchor
shasum -a 256 input/*.tsv >input.sha256
date +%s >input.done
