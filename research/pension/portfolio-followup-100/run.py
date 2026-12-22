"""Cross-check public draws, replay without target draw access, and freeze output."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
YESTERDAY = HERE.parent / "filter-relaxation-100"
SEED = ROOT / "app/src/main/java/com/habittracker/data/lotto/PensionLotterySeedData.kt"
ADDITIONAL = HERE.parent / "157-343-signal-check/additional-draws.tsv"
ARCHIVED = YESTERDAY / "frozen.jsonl.gz"
SOURCES = [HERE / "PortfolioReplay.java", YESTERDAY / "GateRaw.java",
           HERE.parent / "raw-to-final/StageReplay.java", HERE.parent / "raw-to-final/StageKernel.java",
           HERE.parent / "157-328-suffix-scope/SuffixReplay.java"]
OFFICIAL = "https://www.dhlottery.co.kr/pt720/selectPstPt720WnList.do"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_draws(path):
    bundled = re.findall(r"(?m)^\s*(\d+),([1-5]),(\d{6})$", SEED.read_text())
    additional = [line.split("\t") for line in ADDITIONAL.read_text().splitlines()[1:]]
    local = {int(r): (g, n) for r, g, n in [*bundled, *additional]}
    public = json.loads(path.read_bytes())["data"]["result"]
    draws = {v["psltEpsd"]: (v["wnBndNo"], v["wnRnkVl"], v["bnsRnkVl"]) for v in public
             if v["psltEpsd"] <= 343}
    if (set(draws) != set(range(1, 344)) or {r: d[:2] for r,d in draws.items()} != local
            or any(re.fullmatch(r"[0-9]{6}", d[2]) is None for d in draws.values())):
        raise ValueError("공식 번호와 저장소 이력이 다릅니다.")
    return draws


def run(path):
    draws = checked_draws(path)
    sdk = Path.home() / "Library/Android/sdk"
    jdk = Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
    classes = ROOT / "app/build/tmp/kotlin-classes/debug"
    stdlib = next((Path.home() / ".gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.0").glob("*/kotlin-stdlib-2.2.0.jar"))
    frozen = HERE / "frozen.bin.gz"
    manifest = HERE / "generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("이미 고정된 실험 결과를 덮어쓸 수 없습니다.")
    archive_hash = digest(ARCHIVED)
    assert archive_hash == json.loads((YESTERDAY/"generation.json").read_bytes())["frozen_sha256"]
    files = [*SOURCES, HERE/"plan.json", HERE/"run.py", SEED, ADDITIONAL,
             *[classes / "com/habittracker/ui/lotto" / (name + "Kt.class")
               for name in ("PensionLotteryGeneratorViewModel", "PensionLotteryViewModel")]]
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in files}
    with tempfile.TemporaryDirectory(prefix="pension-portfolio-") as tmp:
        work = Path(tmp)
        classpath = ":".join(map(str, (work, classes, stdlib, sdk / "platforms/android-35/android.jar")))
        json_sources = []
        for src in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
            body = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", src.read_text())
            body = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", body)
            target = work / src.name
            target.write_text(body)
            json_sources.append(target)
        assert len(json_sources) == 6
        history = work / "history.tsv"
        history.write_text("round\tgroup\tnumber\n" + "".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(draws.items())))
        history_hash = digest(history)
        subprocess.run([jdk/"bin/javac", "-proc:none", "-cp", classpath, "-d", work, *json_sources, *SOURCES],check=True)
        subprocess.run([jdk/"bin/java", "-Xmx650m", "-cp", classpath, "com.habittracker.ui.lotto.PortfolioReplay",history,frozen],check=True)
    if any(digest(ROOT/name) != expected for name,expected in hashes.items()):
        raise ValueError("실행 소스가 중간에 변경됐습니다.")
    with manifest.open("x") as f:
        json.dump({"official_url":OFFICIAL,"official_sha256":digest(path),"history_sha256":history_hash,
                   "previous_frozen_sha256":archive_hash,"frozen_sha256":digest(frozen),
                   "evidence_sha256":hashes,"binary":"big endian: round u16, context u8, case u8, 1 or 2 pools (attempts u16 + counted 24-bit raw and short arrays), counted 24-bit picks"},
                  f,ensure_ascii=False,indent=2)
        f.write("\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
