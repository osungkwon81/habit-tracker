#!/bin/bash
set -eu
export JAVA_HOME="/Applications/Android Studio 3.app/Contents/jbr/Contents/Home"
kotlin="/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc"
android="$HOME/Library/Android/sdk/platforms/android-35/android.jar"
prev=../1105-1254-lab1-coverage-20261217
sed -e 's/(2001\.\.2016)+(2101\.\.2171)+(3001\.\.3010)+(2172\.\.2200)/(3301..3316)+(3321..3336)+(3341..3356)/' \
    -e 's/val first=if(p<2101)955 else 1106/val first=505+150*((p-3301)\/20)/' \
    -e 's/if(p<=2171 || p>=3001)/if(p<3301)/' Anchor.kt > Replay.kt
shasum -a 256 Replay.kt earlier.sh 보조점검.md > earlier.sha256
"$kotlin/bin/kotlinc" -jvm-target 17 -classpath "$android" -d replay.jar "$prev"/source/Lotto*.kt "$prev"/source/Batch.kt Replay.kt
while [ ! -f base.done ]; do
 if [ "$(date +%s)" -gt "$(($(cat start.time)+1250))" ]; then exit 42; fi
 sleep 9
done
"$JAVA_HOME/bin/java" -Xmx1550m -XX:ActiveProcessorCount=4 -cp "replay.jar:$kotlin/lib/kotlin-stdlib.jar:$android" com.habittracker.data.lotto.ReplayKt "$prev" > earlier.log
shasum -a 256 base/33*.tsv >oldbase.sha256
for k in 0 1 2; do
    first=$((505+150*k))
    p=$((3301+20*k))
    cp result/main.codes result/older$k.codes
    mkdir result/older$k
    ./runner older$k $first $((first+149)) $p $((p+15)) > older$k.log
done
date +%s >old.done
