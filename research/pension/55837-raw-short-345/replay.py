"""Freeze the same four generation paths for 157–345 and the three existing seeds."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PRIOR = ROOT/"four-set-128000"
SPEC = importlib.util.spec_from_file_location("replay128000", PRIOR/"replay.py")
SOURCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SOURCE)
digest = SOURCE.digest


def draws():
    plan = json.loads((HERE/"plan.json").read_bytes())
    official = SOURCE.official()
    assert set(official) == set(range(1,345))
    latest = plan["draw345"]
    official[345] = latest["group"],latest["number"],latest["bonus"]
    return official


def replay():
    output = HERE/"frozen.bin.gz"
    manifest = HERE/"generation.json"
    if output.exists() or manifest.exists():
        raise FileExistsError("기존 실행 기록")
    previous = json.loads((PRIOR/"generation.json").read_bytes())
    assert all(digest(ROOT/name)==value for name,value in previous["source_sha256"].items())
    results = json.loads((PRIOR/"results.json").read_bytes())
    previous_draws = ROOT/"regular-hit-1000/official-draws.json"
    assert digest(previous_draws)==previous["official_sha256"]
    anchor = ROOT/"regular-hit-800/TailReplay.java"
    dependencies = [ROOT/name for name in previous["source_sha256"] if name.endswith(".java") and ROOT/name!=anchor]
    inputs = [HERE/name for name in ("replay.py","plan.json","ReplayStages.inc")]
    inputs += [PRIOR/"generation.json",PRIOR/"results.json",previous_draws]
    input_hashes = {str(path.relative_to(ROOT)):digest(path) for path in inputs}
    jdk = Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-stage-345-") as tmp:
        tmp = Path(tmp)
        current = SOURCE.project(anchor.read_text())
        prefix,remainder = current.split("    private static void context(",1)
        assert "id<=128003" in remainder
        code = tmp/"ReplayStages.java"
        code.write_text(prefix.replace("public final class Replay128000","public final class ReplayStages",1)+(HERE/"ReplayStages.inc").read_text())
        code_hash = digest(code)
        tsv = tmp/"draws.tsv"
        tsv.write_text("round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(draws().items())))
        draw_hash = digest(tsv)
        archive = tmp/"frozen.bin.gz"
        subprocess.run([jdk/"javac","-proc:none","-d",tmp,code,*dependencies],check=True)
        subprocess.run([jdk/"java","-Xmx384m","-cp",tmp,"ReplayStages",tsv,archive],check=True)
        with output.open("xb") as frozen:
            frozen.write(archive.read_bytes())
    with manifest.open("x") as f:
        json.dump(dict(rounds=[157,345], contexts=567, cases=4, frozen_sha256=digest(output),
                       java_sha256=code_hash, history_sha256=draw_hash, inputs=input_hashes,
                       reference_case=results["best"]["nearest"]), f,indent=2)
        f.write("\n")


if __name__ == "__main__":
    replay()
