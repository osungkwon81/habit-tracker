"""Freeze the 128,000 candidate configurations and the three reference replays."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "four-set-64000"
SPEC = importlib.util.spec_from_file_location("replay64000", PRIOR / "replay.py")
EARLIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EARLIER)
replace, digest, official = EARLIER.replace, EARLIER.digest, EARLIER.official


def project(source):
    body = EARLIER.project(source)
    edits = [
        ("public final class Replay64000", "public final class Replay128000"),
        ("SegmentTail segment,int[] past) throws Exception {",
         "SegmentTail segment,WindowPolicy window,int[] past) throws Exception {"),
        ("var segment=new SegmentTail(previous);",
         "var segment=new SegmentTail(previous);\n        var window=new WindowPolicy(previous,segment);"),
        ("context(out,r,i,h,bridge,profiles,sets,change,joint,revised,segment,previous);",
         "context(out,r,i,h,bridge,profiles,sets,change,joint,revised,segment,window,previous);"),
        ("""for (int id=1;id<=64003;id++) {
            boolean control=id>64000;
            boolean ref557=id==64001, ref585=id==64002, ref394=id==64003;
            int region=id<=24000?0:id<=48000?1:2;
            int local=id-(region==0?1:region==1?24001:48001);
            int block=200;
            int source=control?(ref557?6:ref585?2:0):local/(10*block);
            int compression=control?(ref394?3:9):local%(10*block)/block;
            int mode=control?(ref394?33:4):local%block;""",
         """for (int id=1;id<=128003;id++) {
            boolean control=id>128000;
            boolean ref557=id==128001, ref585=id==128002, ref13513=id==128003;
            int region=id<=48000?0:id<=96000?1:2;
            int local=id-(region==0?1:region==1?48001:96001);
            int block=400;
            int source=control?(ref585?2:6):local/(10*block);
            int compression=control?(ref13513?7:9):local%(10*block)/block;
            int mode=control?4:local%block;"""),
        ("source32(0,source,h,past,issued,count,rawSeed,b)):\n                                raw64(region,source,h,past,issued,count,rawSeed,b));",
         "raw64(0,source,h,past,issued,count,rawSeed,b)):\n                                raw128(region,source,h,past,issued,count,rawSeed,b));"),
        ("source+(control?50:12*region)", "source+(ref13513?70:control?50:12*region)"),
        ("short32(pool.values(),0,compression,h,other,rawSeed,profiles)):\n                            short64(pool.values(),region,compression,h,other,rawSeed,profiles);",
         "short64(pool.values(),0,compression,h,other,rawSeed,profiles)):\n                            short128(pool.values(),region,compression,h,other,rawSeed,profiles);"),
        ("""ref394?revised.pick(choices,size,other,issued,count,3,3,issueSeed):
                            segment.pick(choices,size,other,issued,count,mode/10,mode%10,issueSeed);""",
         """ref13513?segment.pick(choices,size,other,issued,count,11,2,issueSeed):
                            window.pick(choices,size,other,issued,count,mode/20,mode%20,issueSeed);"""),
        ("    private static void writeNumbers", (HERE / "methods.inc").read_text() + "\n    private static void writeNumbers"),
    ]
    for before, after in edits:
        body = replace(body, before, after)
    return body


def run():
    frozen = HERE / "frozen.bin.gz"
    manifest = HERE / "generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("고정 파일을 덮어쓸 수 없습니다.")
    root = HERE.parent
    prior = json.loads((PRIOR / "generation.json").read_bytes())
    evidence = json.loads((PRIOR / "audit.json").read_bytes())
    assert evidence["frozen_sha256"] == prior["frozen_sha256"]
    source = root / "regular-hit-800/TailReplay.java"
    drivers = [root / name for name in prior["source_sha256"] if name.endswith(".java") and root / name != source]
    drivers.append(HERE / "WindowPolicy.java")
    files = {source, *drivers, PRIOR / "generation.json", PRIOR / "audit.json", PRIOR / "segment_methods.inc",
             HERE / "methods.inc", HERE / "plan.json", HERE / "replay.py",
             *(root / name for name in prior["source_sha256"] if not name.endswith("results.json"))}
    hashes = {str(p.relative_to(root)): digest(p) for p in sorted(files)}
    assert all(hashes[k] == prior["source_sha256"][k] for k in hashes.keys() & prior["source_sha256"].keys())
    draw_path = root / "regular-hit-1000/official-draws.json"
    assert digest(draw_path) == prior["official_sha256"]
    jdk = Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-128k-") as directory:
        tmp = Path(directory)
        code = tmp / "Replay128000.java"
        code.write_text(project(source.read_text()))
        projected = digest(code)
        import hashlib
        tsv = "round\tgroup\tnumber\n" + "".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(official().items()))
        history = hashlib.sha256(tsv.encode()).hexdigest()
        assert history == prior["history_sha256"]
        draws = tmp / "history.tsv"
        draws.write_text(tsv)
        subprocess.run([jdk/"javac","-proc:none","-d",tmp,code,*drivers],check=True)
        subprocess.run([jdk/"java","-Xmx1800m","-cp",tmp,"Replay128000",draws,frozen],check=True)
    assert hashes == {str(p.relative_to(root)): digest(p) for p in sorted(files)}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(frozen), projected_source_sha256=projected, source_sha256=hashes,
                       official_sha256=digest(draw_path), history_sha256=history, novel_cases=128000,
                       format=prior["format"].replace("64003 rows","128003 rows"),
                       references={"128001":"557","128002":"585","128003":"13513"}), f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    run()
