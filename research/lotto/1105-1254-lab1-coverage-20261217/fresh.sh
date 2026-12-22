#!/bin/bash
set -eu
export JAVA_HOME="/Applications/Android Studio 3.app/Contents/jbr/Contents/Home"
kotlin="/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc"
android="$HOME/Library/Android/sdk/platforms/android-35/android.jar"
mkdir extra
cd extra
mkdir fixed aggregate scratch fit chosen
cp ../draws.tsv ../template-P.tsv ../template-Q.tsv .
printf '본 실험과 별도인 시드 3001~3010. 1105~1254회 동일. 기존, Q-L, D-X, D-V, H-V, G-grow, G-fit, K-fit만 민감도 비교한다. 합산 당첨률과 실험실 자체의 세 구간 연속 상승을 본다. 모델을 다시 고르거나 원래 71시드 결과와 더하지 않는다.\n' >추가비교.md
sed 's/(2001\.\.2016)+(2101\.\.2196)/(3001..3010)/' ../Freeze.kt >Freeze.kt
shasum -a 256 추가비교.md ../결과/summary.json Freeze.kt draws.tsv >lock.sha256
"$kotlin/bin/kotlinc" -jvm-target 17 -classpath "$android" -d ref.jar ../source/Lotto*.kt ../source/Batch.kt Freeze.kt
"$JAVA_HOME/bin/java" -Xmx2100m -XX:ActiveProcessorCount=5 -cp "ref.jar:$kotlin/lib/kotlin-stdlib.jar:$android" com.habittracker.data.lotto.FreezeKt "$1" >freeze.log
date -u +%s >done
