"""Freeze the 64,000 candidate variants and three historical reference paths."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"four-set-32000"
SPEC=importlib.util.spec_from_file_location("replay32000",PRIOR/"replay.py")
EARLIER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EARLIER)
replace=EARLIER.replace
digest=EARLIER.digest
official=EARLIER.official


def project(source):
    body=EARLIER.project(source)
    edits=[
        ("public final class Replay32000","public final class Replay64000"),
        ("SelectiveTail revised,int[] past) throws Exception {","SelectiveTail revised,SegmentTail segment,int[] past) throws Exception {"),
        ("var revised=new SelectiveTail(previous);","var revised=new SelectiveTail(previous);\n        var segment=new SegmentTail(previous);"),
        ("context(out,r,i,h,bridge,profiles,sets,change,joint,revised,previous);",
         "context(out,r,i,h,bridge,profiles,sets,change,joint,revised,segment,previous);"),
        ("""for (int id=1;id<=32003;id++) {
            boolean control=id>32000;
            boolean ref557=id==32001, ref585=id==32002, ref6918=id==32003;
            int region=id<=12000?0:id<=24000?1:2;
            int local=id-(region==0?1:region==1?12001:24001);
            int block=region==2?80:120;
            int source=control?(ref557?6:ref585?2:1):local/(10*block);
            int compression=control?(ref6918?5:9):local%(10*block)/block;
            int mode=control?(ref6918?17:4):local%block;""","""for (int id=1;id<=64003;id++) {
            boolean control=id>64000;
            boolean ref557=id==64001, ref585=id==64002, ref394=id==64003;
            int region=id<=24000?0:id<=48000?1:2;
            int local=id-(region==0?1:region==1?24001:48001);
            int block=200;
            int source=control?(ref557?6:ref585?2:0):local/(10*block);
            int compression=control?(ref394?3:9):local%(10*block)/block;
            int mode=control?(ref394?33:4):local%block;"""),
        ("sourceForFour(1,source,h,past,issued,count,rawSeed,b)):\n                                source32(region,source,h,past,issued,count,rawSeed,b));",
         "source32(0,source,h,past,issued,count,rawSeed,b)):\n                                raw64(region,source,h,past,issued,count,rawSeed,b));"),
        ("var key=new RawKey(source+(control?40:10*region),count==0?-1:issued[0]);",
         "var key=new RawKey(source+(control?50:12*region),count==0?-1:issued[0]);"),
        ("shortForFour(pool.values(),1,compression,h,other,rawSeed,profiles)):\n                            short32(pool.values(),region,compression,h,other,rawSeed,profiles);",
         "short32(pool.values(),0,compression,h,other,rawSeed,profiles)):\n                            short64(pool.values(),region,compression,h,other,rawSeed,profiles);"),
        ("""ref6918?joint.next(choices,size,other,issued,count,1,2,5,issueSeed):
                            revised.pick(choices,size,other,issued,count,mode/10,mode%10,issueSeed);""",
         """ref394?revised.pick(choices,size,other,issued,count,3,3,issueSeed):
                            segment.pick(choices,size,other,issued,count,mode/10,mode%10,issueSeed);"""),
        ("    private static void writeNumbers",(HERE/"segment_methods.inc").read_text()+"\n    private static void writeNumbers"),
    ]
    for a,b in edits: body=replace(body,a,b)
    return body


def run():
    frozen=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("고정 파일을 덮어쓸 수 없습니다.")
    parent=HERE.parent
    prior=json.loads((PRIOR/"generation.json").read_bytes())
    assert json.loads((PRIOR/"results.json").read_bytes())["frozen_sha256"]==prior["frozen_sha256"]
    source=parent/"regular-hit-800/TailReplay.java"
    drivers=[
        parent/"staged-coverage-800/StagedReplay.java",parent/"first-five-400/FirstFiveReplay.java",
        parent/"portfolio-grid-200/GridReplay.java",parent/"joint-557-2000/JointPolicy.java",
        parent/"four-set-4000/SetPolicy.java",parent/"four-set-8000/EightPolicy.java",
        parent/"four-set-16000/JointFourPolicy.java",PRIOR/"SelectiveTail.java",HERE/"SegmentTail.java",
    ]
    files={source,*drivers,PRIOR/"results.json",PRIOR/"replay.py",PRIOR/"tail32_methods.inc",
           HERE/"segment_methods.inc",HERE/"plan.json",HERE/"replay.py"}
    for name in prior["source_sha256"]:
        if not name.endswith("results.json"):
            files.add(parent/name)
    hashes={str(p.relative_to(parent)):digest(p) for p in sorted(files)}
    assert all(hashes[k]==prior["source_sha256"][k] for k in hashes.keys() & prior["source_sha256"].keys())
    draw_path=parent/"regular-hit-1000/official-draws.json"
    assert digest(draw_path)==prior["official_sha256"]
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-64k-") as tmp:
        tmp=Path(tmp)
        code=tmp/"Replay64000.java"
        code.write_text(project(source.read_text()))
        projected=digest(code)
        tsv="round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(official().items()))
        history=hashlib.sha256(tsv.encode()).hexdigest()
        assert history==prior["history_sha256"]
        draws=tmp/"history.tsv"
        draws.write_text(tsv)
        subprocess.run([jdk/"javac","-proc:none","-d",tmp,code,*drivers],check=True)
        subprocess.run([jdk/"java","-Xmx1600m","-cp",tmp,"Replay64000",draws,frozen],check=True)
    assert hashes=={str(p.relative_to(parent)):digest(p) for p in files}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(frozen),projected_source_sha256=projected,source_sha256=hashes,
                       official_sha256=digest(draw_path),history_sha256=history,novel_cases=64000,
                       format=prior["format"].replace("32003 rows","64003 rows"),
                       references={"64001":"557","64002":"585","64003":"394"}),f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    run()
