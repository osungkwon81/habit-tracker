#!/bin/bash
set -eu
export JAVA_HOME="/Applications/Android Studio 3.app/Contents/jbr/Contents/Home"
kotlin="/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc"
android="$HOME/Library/Android/sdk/platforms/android-35/android.jar"
src="../../../app/src/main/java/com/habittracker/data/lotto"
mkdir fixed source
cp "$src"/{LottoBalancedI09,LottoLaboratoryPool,LottoHedgePool,LotteryPrizeDiagnostics}.kt source/
printf 'package com.habittracker.data.lotto\n' > source/Batch.kt
sed -n '/^internal object LottoBatchCoverage {/,/^    fun overlapCost(/p' source/LotteryPrizeDiagnostics.kt >>source/Batch.kt
echo '}' >>source/Batch.kt
cp ../313-1253-lab2-final-20261215/draws.tsv draws.tsv
printf '1254\t24\t33\t36\t39\t41\t43\t23\n' >>draws.tsv
shasum -a 256 design.md draws.tsv Freeze.kt freeze.sh source/*.kt >freeze.sha256
"$kotlin/bin/kotlinc" -jvm-target 17 -classpath "$android" -d ref.jar source/Lotto*.kt source/Batch.kt Freeze.kt
"$JAVA_HOME/bin/java" -Xmx2100m -XX:ActiveProcessorCount=5 -cp "ref.jar:$kotlin/lib/kotlin-stdlib.jar:$android" com.habittracker.data.lotto.FreezeKt "$1" >freeze.log
