"""Read the sealed candidate archive and audit every case in Java."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from replay import HERE,PRIOR,digest,official


def audit():
    manifest=json.loads((HERE/"generation.json").read_bytes())
    frozen=HERE/"frozen.bin.gz"
    assert digest(frozen)==manifest["frozen_sha256"]
    assert digest(HERE.parent/"regular-hit-1000/official-draws.json")==manifest["official_sha256"]
    assert all(digest(HERE.parent/name)==sha for name,sha in manifest["source_sha256"].items())
    outputs=(HERE/"audit.bin.gz",HERE/"audit-events.tsv",HERE/"audit.json")
    if any(p.exists() for p in outputs):
        raise FileExistsError("기존 감사 결과가 있습니다.")
    history=official()
    draws="round\tgroup\tnumber\tbonus\n"+"".join(f"{r}\t{g}\t{n}\t{b}\n" for r,(g,n,b) in sorted(history.items()))
    numbers="round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(history.items()))
    assert hashlib.sha256(numbers.encode()).hexdigest()==manifest["history_sha256"]
    java=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    source=HERE/"Audit64000.java"
    source_hash=digest(source)
    with tempfile.TemporaryDirectory(prefix="pension-audit64-") as name:
        tmp=Path(name)
        input_file=tmp/"draws.tsv"
        input_file.write_text(draws)
        data,events=tmp/"scores.gz",tmp/"trace.tsv"
        subprocess.run([java/"javac","-proc:none","-d",tmp,source],check=True)
        subprocess.run([java/"java","-Xmx800m","-cp",tmp,"Audit64000",input_file,frozen,data,events],check=True)
        assert digest(source)==source_hash
        for path,target in zip((data,events),outputs[:2],strict=True):
            with path.open("rb") as src,target.open("xb") as dst:
                shutil.copyfileobj(src,dst)
    with outputs[2].open("x") as f:
        json.dump(dict(binary_sha256=digest(outputs[0]),events_sha256=digest(outputs[1]),
                       frozen_sha256=manifest["frozen_sha256"],official_sha256=manifest["official_sha256"],
                       audit_java_sha256=source_hash,audit_py_sha256=digest(Path(__file__))),f,indent=2)
        f.write("\n")


if __name__=="__main__":
    audit()
