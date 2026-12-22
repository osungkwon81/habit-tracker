#!/bin/bash
set -eu
src=../../../app/src/main/java/com/habittracker/data/lotto
export JAVA_HOME="/Applications/Android Studio 3.app/Contents/jbr/Contents/Home"
kotlin="/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc"
android="$HOME/Library/Android/sdk/platforms/android-35/android.jar"
shasum -a 256 "$src"/{LottoLaboratoryPool,LottoHedgePool}.kt base/Batch.kt ThirdReference.kt third.sh > third.sha256
"$kotlin/bin/kotlinc" -jvm-target 17 -classpath "$android" -d third.jar base/Batch.kt "$src"/{LottoLaboratoryPool,LottoHedgePool}.kt ThirdReference.kt
"$JAVA_HOME/bin/java" -Xmx900m -XX:ActiveProcessorCount=2 -cp "third.jar:$kotlin/lib/kotlin-stdlib.jar:$android" com.habittracker.data.lotto.ThirdReferenceKt
