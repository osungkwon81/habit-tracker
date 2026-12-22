"""Generate fixed candidate and issue dictionaries for the regular-hit study."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"portfolio-followup-100"
GRID=HERE.parent/"portfolio-grid-200"
OLDER=HERE.parent/"first-five-400"
PRIOR=HERE.parent/"staged-coverage-800"
APP=HERE.parent/"filter-relaxation-100"
sys.path.insert(0,str(BASE))
from run import checked_draws,digest


def replay():
    frozen=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("이미 보존된 실험 결과입니다.")
    official=BASE/"official-draws.json"
    draws=checked_draws(official)
    prior=json.loads((PRIOR/"generation.json").read_bytes())
    references=json.loads((APP/"generation.json").read_bytes())
    official_hash=digest(official)
    assert official_hash==prior["official_sha256"]
    sources=[HERE/"TailReplay.java",PRIOR/"StagedReplay.java",OLDER/"FirstFiveReplay.java",GRID/"GridReplay.java"]
    evidence=[*sources,HERE/"plan.json",HERE/"replay.py",PRIOR/"results.json",APP/"generation.json"]
    hashes={str(p.relative_to(HERE.parent)):digest(p) for p in evidence}
    assert all(hashes[str(p.relative_to(HERE.parent))]==prior["files_sha256"][str(p.relative_to(HERE.parent))] for p in sources[1:])
    assert json.loads((PRIOR/"results.json").read_bytes())["frozen_sha256"]==prior["frozen_sha256"]
    assert digest(PRIOR/"frozen.bin.gz")==prior["frozen_sha256"]
    assert digest(APP/"frozen.jsonl.gz")==references["frozen_sha256"]
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-regular-hit-") as temp:
        work=Path(temp)
        history=work/"draws.tsv"
        history.write_text("round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(draws.items())))
        history_hash=digest(history)
        assert history_hash==prior["history_sha256"]
        subprocess.run([jdk/"javac","-proc:none","-d",work,*sources],check=True)
        subprocess.run([jdk/"java","-Xmx650m","-cp",work,"TailReplay",history,frozen],check=True)
    assert hashes=={str(p.relative_to(HERE.parent)):digest(p) for p in evidence}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(frozen),official_sha256=official_hash,history_sha256=history_hash,
                       comparison800_sha256=prior["frozen_sha256"],app_and_uniform_sha256=references["frozen_sha256"],
                       sources_sha256=hashes,format=prior["format"]),f,ensure_ascii=False,indent=2)
        f.write("\n")


if __name__=="__main__":
    replay()
