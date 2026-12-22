"""Run a retrospective Lotto comparison on the desktop using the app's Kotlin generator."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draws", type=Path, help="TSV: round, six numbers, optional bonus")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("output", type=Path, help="new research directory")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    classes = root / "app/build/tmp/kotlin-classes/debug"
    if args.output.exists() or not classes.is_dir() or not args.draws.is_file():
        parser.error("새 결과 경로, 추첨 TSV, 기존 앱의 debug Kotlin 클래스가 필요합니다.")
    def kotlin_version(studio):
        build = studio / "plugins/Kotlin/kotlinc/build.txt"
        version = re.match(r"\d+(?:\.\d+)*", build.read_text()) if build.is_file() else None
        return tuple(map(int, version[0].split("."))) if version else ()

    studios = sorted(Path("/Applications").glob("Android Studio*.app/Contents"), key=kotlin_version, reverse=True)
    compiler = os.environ.get("KOTLINC") or shutil.which("kotlinc") or next(
        (s / "plugins/Kotlin/kotlinc/bin/kotlinc" for s in studios if (s / "plugins/Kotlin/kotlinc/bin/kotlinc").is_file()), None)
    if not compiler:
        parser.error("KOTLINC에 Kotlin 컴파일러 경로를 지정해 주세요.")
    compiler = Path(compiler).resolve()
    java_home = os.environ.get("JAVA_HOME") or next(
        (str(s / "jbr/Contents/Home") for s in studios if (s / "jbr/Contents/Home/bin/java").is_file()), None)
    java = str(Path(java_home) / "bin/java") if java_home else "java"
    env = {**os.environ, **({"JAVA_HOME": java_home} if java_home else {})}
    sdk = Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or Path.home() / "Library/Android/sdk")
    android = sdk / "platforms/android-35/android.jar"
    stdlib = compiler.parents[1] / "lib/kotlin-stdlib.jar"
    domain = Path("app/src/main/java/com/habittracker/data/lotto")
    sources = [domain / name for name in ("LottoNumberGenerator.kt", "LottoHedgePool.kt", "LottoLaboratoryPool.kt", "LottoRoundPortfolio.kt",
               "LotteryPrizeDiagnostics.kt", "LottoDesignRecordJson.kt")] + [Path("tools/LottoHistoricalReplay.kt")]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lotto-replay-") as temp:
        tmp = Path(temp)
        jar = tmp / "replay.jar"
        subprocess.run([compiler, "-jvm-target", "17", "-module-name", "lottery_replay",
                        f"-Xfriend-paths={classes}", "-classpath", os.pathsep.join(map(str, (classes, android))),
                        *sources, "-d", jar], cwd=root, env=env, check=True)
        support = tmp / "support.jar"
        with zipfile.ZipFile(support, "w", zipfile.ZIP_DEFLATED) as binary:
            for name in ("data/lotto/LotteryPatternModel", "data/lotto/MiddleFrequencyGapComparison",
                         "data/lotto/LotteryResearchInput", "data/lotto/LotteryProduct",
                         "data/local/entity/LottoDrawEntity", "data/local/entity/PensionLotteryDrawEntity"):
                base = classes / "com/habittracker" / name
                for item in [base.with_suffix(".class"), *base.parent.glob(base.name + "$*.class")]:
                    binary.write(item, item.relative_to(classes))
        evidence = tmp / "implementation.zip"
        with zipfile.ZipFile(evidence, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sources + [Path("tools/run_lotto_replay.py"), domain / "MiddleFrequencyGapComparison.kt",
                                   domain / "LotteryPatternEvolution.kt"]:
                archive.write(root / path, str(path))
            for path in (jar, support):
                archive.write(path, path.name)
            runtime = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (stdlib, android)}
            runtime["java"] = subprocess.run([java, "-version"], capture_output=True, text=True, check=True).stderr.strip()
            archive.writestr("runtime.json", json.dumps(runtime, ensure_ascii=False))
        subprocess.run([java, "-Xmx1g", "-cp", os.pathsep.join(map(str, (jar, support, stdlib, android))),
                        "com.habittracker.data.lotto.LottoHistoricalReplayKt", args.draws, str(args.first),
                        str(args.last), args.output, evidence], check=True)


if __name__ == "__main__":
    main()
