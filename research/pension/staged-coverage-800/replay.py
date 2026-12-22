"""Run and freeze the 800-case panel independently of scoring."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"portfolio-followup-100"
GRID=HERE.parent/"portfolio-grid-200"
PRIOR=HERE.parent/"first-five-400"
sys.path.insert(0,str(BASE))
from run import checked_draws,digest


def replay():
    frozen=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("실험 고정 파일이 이미 있습니다.")
    official=BASE/"official-draws.json"
    draws=checked_draws(official)
    previous=json.loads((PRIOR/"generation.json").read_bytes())
    assert digest(official)==previous["official_sha256"]
    sources=[HERE/"StagedReplay.java",PRIOR/"FirstFiveReplay.java",GRID/"GridReplay.java"]
    documents=[HERE/"replay.py",HERE/"plan.json",PRIOR/"results.json",BASE/"results.json"]
    file_hashes={str(p.relative_to(HERE.parent)):digest(p) for p in [*sources,*documents]}
    for source in sources[1:]:
        name=str(source.relative_to(HERE.parent))
        assert file_hashes[name]==previous["source_sha256"][name]
    assert json.loads((PRIOR/"results.json").read_bytes())["frozen_sha256"]==previous["frozen_sha256"]
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-staged-coverage-") as tmp:
        work=Path(tmp)
        history=work/"history.tsv"
        history.write_text("round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(draws.items())))
        history_hash=digest(history)
        assert history_hash==previous["history_sha256"]
        subprocess.run([jdk/"javac","-proc:none","-d",work,*sources],check=True)
        subprocess.run([jdk/"java","-Xmx768m","-cp",work,"StagedReplay",history,frozen],check=True)
    assert file_hashes=={str(p.relative_to(HERE.parent)):digest(p) for p in [*sources,*documents]}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(frozen),official_sha256=digest(official),history_sha256=history_hash,
                       previous_frozen_sha256=previous["frozen_sha256"],files_sha256=file_hashes,
                       format="BE: round u16, context u8, raw count u16 and raw pools (opposite i32, attempts u16, counted 24-bit values), short count u16 and pools (raw index and counted 24-bit values), 800 rows (raw+short u16 pairs, counted 24-bit issued numbers); 65535 is absent"),
                  f,ensure_ascii=False,indent=2)
        f.write("\n")


if __name__=="__main__":
    replay()
