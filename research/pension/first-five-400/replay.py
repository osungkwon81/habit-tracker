"""Run 400 candidate rules and freeze their results before scoring."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"portfolio-grid-200"
BASE=HERE.parent/"portfolio-followup-100"
sys.path.insert(0,str(BASE))
from run import checked_draws,digest

REFERENCES=(PRIOR/"results.json",BASE/"results.json")


def replay():
    frozen=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("기존 실험 결과를 덮어쓸 수 없습니다.")
    official=BASE/"official-draws.json"
    draws=checked_draws(official)
    grid=json.loads((PRIOR/"generation.json").read_bytes())
    base=json.loads((BASE/"generation.json").read_bytes())
    official_hash=digest(official)
    assert official_hash==grid["official_sha256"]==base["official_sha256"]
    sources=[HERE/"FirstFiveReplay.java",PRIOR/"GridReplay.java"]
    evidence=[*sources,HERE/"replay.py",HERE/"plan.json",*REFERENCES]
    hashes={str(p.relative_to(HERE.parent)):digest(p) for p in evidence}
    assert hashes["portfolio-grid-200/GridReplay.java"]==grid["source_sha256"]["GridReplay.java"]
    assert hashes["portfolio-followup-100/results.json"]==grid["prior_results_sha256"]
    assert json.loads(REFERENCES[0].read_bytes())["frozen_sha256"]==grid["frozen_sha256"]
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-first-five-") as tmp:
        work=Path(tmp)
        history=work/"history.tsv"
        history.write_text("round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(draws.items())))
        history_hash=digest(history)
        assert history_hash==grid["history_sha256"]==base["history_sha256"]
        subprocess.run([jdk/"javac","-proc:none","-d",work,*sources],check=True)
        subprocess.run([jdk/"java","-Xmx640m","-cp",work,"FirstFiveReplay",history,frozen],check=True)
    assert hashes=={str(p.relative_to(HERE.parent)):digest(p) for p in evidence}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(frozen),official_sha256=official_hash,history_sha256=history_hash,
                       source_sha256=hashes,prior200_sha256=grid["frozen_sha256"],prior100_sha256=base["frozen_sha256"],
                       format="big endian: round u16, context u8, case u16, attempts u16 + counted 24-bit raw & short arrays per pool, counted 24-bit picks"),
                  f,ensure_ascii=False,indent=2)
        f.write("\n")


if __name__=="__main__":
    replay()
