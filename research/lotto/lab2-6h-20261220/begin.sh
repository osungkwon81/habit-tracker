#!/bin/bash
set -eu
src=../../../app/src/main/java/com/habittracker/data/lotto
prev=../1105-1254-lab1-coverage-20261217
pre3=../1106-1255-lab3-20261219
if [ ! -f start.time ]; then
  mkdir records data results logs base boards
  for t in LottoLaboratoryPool LottoHedgePool; do cmp "$src/$t.kt" "$prev/source/$t.kt"; done
  cp "$pre3/draws.tsv" draws.tsv
  cp "$pre3/signals.bin" signals.bin
  cp ../313-1253-lab2-final-20261215/R5.tsv base/
  cp "$prev"/source/{Batch,LottoLaboratoryPool,LottoHedgePool}.kt base/
  date +%s > start.time
  shasum -a 256 base/*.kt base/R5.tsv 실험계획.md Reference.kt begin.sh start.time draws.tsv signals.bin "$prev"/{common,exact}.hpp "$pre3"/{learn.cpp,signals.py,arms.hpp,geometry.hpp} ../30games-9h-20261220/{groups,couple}.hpp ../30games-9h-20261220/blind.cpp > pin.sha256
fi
export JAVA_HOME="/Applications/Android Studio 3.app/Contents/jbr/Contents/Home"
kotlin="/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc"
android="$HOME/Library/Android/sdk/platforms/android-35/android.jar"
if [ ! -f reference.jar ]; then
 "$kotlin/bin/kotlinc" -jvm-target 17 -classpath "$android" -d reference.jar base/*.kt Reference.kt
fi
"$JAVA_HOME/bin/java" -Xmx1800m -XX:ActiveProcessorCount=4 -cp "reference.jar:$kotlin/lib/kotlin-stdlib.jar:$android" com.habittracker.data.lotto.ReferenceKt >>logs/lab1
shasum -a 256 data/*.tsv > references.sha256
date +%s > reference.done
