"""Freeze the new exploration before looking up any of its scores."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "portfolio-followup-100"
sys.path.insert(0, str(PRIOR))
from run import checked_draws, digest


def replay():
    frozen=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("기존 실행을 덮어쓸 수 없습니다.")
    official=PRIOR/"official-draws.json"
    draws=checked_draws(official)
    previous=json.loads((PRIOR/"generation.json").read_bytes())
    if digest(official) != previous["official_sha256"] or digest(PRIOR/"frozen.bin.gz") != previous["frozen_sha256"]:
        raise ValueError("직전 실험 당첨 이력·후보 원본 해시가 다릅니다.")
    code=HERE/"GridReplay.java"
    hashes={p.name:digest(p) for p in (code,HERE/"plan.json",HERE/"replay.py")}
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-grid-") as temp:
        work=Path(temp)
        history=work/"history.tsv"
        history.write_text("round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(draws.items())))
        history_hash=digest(history)
        if history_hash != previous["history_sha256"]:
            raise ValueError("직전 실험과 입력 회차가 다릅니다.")
        subprocess.run([jdk/"javac","-proc:none","-d",work,code],check=True)
        subprocess.run([jdk/"java","-Xmx512m","-cp",work,"GridReplay",history,frozen],check=True)
    if hashes != {name:digest(HERE/name) for name in hashes}:
        raise ValueError("실행 이후 소스 해시 검증 실패")
    with manifest.open("x") as f:
        json.dump({"official_sha256":digest(official),"history_sha256":history_hash,
                   "previous_frozen_sha256":previous["frozen_sha256"],"official_url":previous["official_url"],
                   "source_sha256":hashes,"prior_results_sha256":digest(PRIOR/"results.json"),
                   "frozen_sha256":digest(frozen),
                   "java":subprocess.check_output([jdk/"java","--version"],text=True).splitlines()[0],
                   "format":previous["binary"]},f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    replay()
