#!/bin/bash
set -euo pipefail
prev=../1105-1254-lab1-coverage-20261217
src=../../../app/src/main/java/com/habittracker/data/lotto
export JAVA_HOME="/Applications/Android Studio 3.app/Contents/jbr/Contents/Home"
kotlin="/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc"
android="$HOME/Library/Android/sdk/platforms/android-35/android.jar"
mkdir base result
date +%s > start.time
for t in LottoBalancedI09 LottoLaboratoryPool LottoHedgePool LotteryPrizeDiagnostics; do
 cmp "$prev/source/$t.kt" "$src/$t.kt"
done
(cd "$prev" && shasum -a 256 -c freeze.sha256)
cp "$prev/draws.tsv" draws.tsv
printf '1255\t4\t14\t16\t23\t31\t45\t27\n' >> draws.tsv
shasum -a 256 설계.md start.sh start.time draws.tsv Anchor.kt "$prev"/source/*.kt "$prev"/{exact,common}.hpp "$prev"/fixed/*.tsv "$prev"/extra/fixed/*.tsv > inputs.sha256
"$kotlin/bin/kotlinc" -jvm-target 17 -classpath "$android" -d anchor.jar "$prev"/source/Lotto*.kt "$prev"/source/Batch.kt Anchor.kt
"$JAVA_HOME/bin/java" -Xmx1600m -XX:ActiveProcessorCount=4 -cp "anchor.jar:$kotlin/lib/kotlin-stdlib.jar:$android" com.habittracker.data.lotto.AnchorKt "$prev" > base.log
shasum -a 256 base/*.tsv > base.sha256
date +%s >base.done
