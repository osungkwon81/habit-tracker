"""Audit each final sequence, compare exact duplicates and score the fixed archive."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from replay import HERE, PRIOR, digest, official


def audit():
    manifest=json.loads((HERE/"generation.json").read_bytes())
    old=json.loads((PRIOR/"generation.json").read_bytes())
    frozen=HERE/"frozen.bin.gz"
    previous=PRIOR/"frozen.bin.gz"
    official_path=HERE.parent/"regular-hit-1000/official-draws.json"
    assert digest(frozen)==manifest["frozen_sha256"]
    assert digest(previous)==old["frozen_sha256"]
    assert digest(official_path)==manifest["official_sha256"]
    assert all(digest(HERE.parent/name)==sha for name,sha in manifest["source_sha256"].items())
    outputs=[HERE/p for p in ("audit.bin.gz","audit-events.tsv","duplicates.tsv","audit.json")]
    if any(p.exists() for p in outputs):
        raise FileExistsError("이미 보존된 채점입니다.")
    history=official()
    draws="round\tgroup\tnumber\tbonus\n"+"".join(f"{r}\t{g}\t{n}\t{b}\n" for r,(g,n,b) in sorted(history.items()))
    numbers="round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(history.items()))
    assert hashlib.sha256(numbers.encode()).hexdigest()==manifest["history_sha256"]
    java=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    sources=[HERE/p for p in ("Audit128000.java","Dedup128.java","audit.py")]
    hashes={p.name:digest(p) for p in sources}
    with tempfile.TemporaryDirectory(prefix="pension-audit128-") as name:
        folder=Path(name)
        draw_file=folder/"draws.tsv"
        draw_file.write_text(draws)
        scores,events,duplicates=[folder/p.name for p in outputs[:3]]
        subprocess.run([java/"javac","-proc:none","-d",folder,*sources[:2]],check=True)
        commands=[
            [java/"java","-Xmx400m","-cp",folder,"Dedup128",previous,frozen,duplicates],
            [java/"java","-Xmx600m","-cp",folder,"Audit128000",draw_file,frozen,scores,events]
        ]
        with subprocess.Popen(commands[0]) as dedup, subprocess.Popen(commands[1]) as scorer:
            assert dedup.wait()==0, "발급 번호 중복 비교 실패"
            print("564개 조건의 발급 순서 중복 비교 완료",flush=True)
            assert scorer.wait()==0, "채점 실패"
        assert hashes=={p.name:digest(p) for p in sources}
        for src,dst in zip((scores,events,duplicates),outputs[:3],strict=True):
            with src.open("rb") as read,dst.open("xb") as write:
                shutil.copyfileobj(read,write)
    with outputs[-1].open("x") as out:
        json.dump(dict(output_sha256={p.name:digest(p) for p in outputs[:3]}, source_sha256=hashes,
                       frozen_sha256=manifest["frozen_sha256"],prior_frozen_sha256=old["frozen_sha256"],
                       official_sha256=manifest["official_sha256"]),out,indent=2)
        out.write("\n")


if __name__=="__main__":
    audit()
