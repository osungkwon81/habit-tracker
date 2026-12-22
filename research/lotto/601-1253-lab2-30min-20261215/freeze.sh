#!/bin/bash
set -euo pipefail
work="$1"
mkdir -p "$work"
jdk=$(/usr/libexec/java_home -v 21)
kotlin="/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc"
src="../../../app/src/main/java/com/habittracker/data/lotto"
if [ ! -e draws.tsv ]; then unzip -p ../1001-1253-current-ten-20261207/source.zip draws.tsv > draws.tsv; fi
cp "$src/LottoLaboratoryPool.kt" "$src/LottoHedgePool.kt" "$work/"
shasum -a 256 "$src/LottoLaboratoryPool.kt" "$src/LottoHedgePool.kt" draws.tsv Freeze.kt > freeze.sha256
JAVA_HOME="$jdk" "$kotlin/bin/kotlinc" -jvm-target 17 -d "$work/freeze.jar" "$work/LottoLaboratoryPool.kt" "$work/LottoHedgePool.kt" Freeze.kt
date -u +%s > start.utc
"$jdk/bin/java" -Xmx1800m -XX:ActiveProcessorCount=5 -cp "$work/freeze.jar:$kotlin/lib/kotlin-stdlib.jar" com.habittracker.data.lotto.FreezeKt "$work" "$(( $(cat start.utc) + 1690 ))" > freeze.log
