"""Freeze 32,000 cases and replay the three reference configurations on the same input."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"four-set-16000"
SPEC=importlib.util.spec_from_file_location("replay16000",PRIOR/"replay.py")
EARLIER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EARLIER)
replace=EARLIER.replace
digest=EARLIER.digest
official=EARLIER.official


def project(source):
    body=EARLIER.project(source)
    edits=[
        ("public final class Replay16000","public final class Replay32000"),
        ("JointFourPolicy joint,int[] past) throws Exception {","JointFourPolicy joint,SelectiveTail revised,int[] past) throws Exception {"),
        ("var joint=new JointFourPolicy(previous);","var joint=new JointFourPolicy(previous);\n        var revised=new SelectiveTail(previous);"),
        ("context(out,r,i,h,bridge,profiles,sets,change,joint,previous);","context(out,r,i,h,bridge,profiles,sets,change,joint,revised,previous);"),
        ("""for (int id=1;id<=16003;id++) {
            boolean control=id>16000;
            boolean ref557=id==16001, ref585=id==16002, ref319=id==16003;
            int region=id<=6000?0:id<=12000?1:2;
            int local=id-(region==0?1:region==1?6001:12001);
            int block=region==2?40:60;
            int source=control?(ref557?6:ref585?2:1):local/(10*block);
            int compression=control?(ref319?0:9):local%(10*block)/block;
            int mode=control?(ref319?18:4):local%block;""","""for (int id=1;id<=32003;id++) {
            boolean control=id>32000;
            boolean ref557=id==32001, ref585=id==32002, ref6918=id==32003;
            int region=id<=12000?0:id<=24000?1:2;
            int local=id-(region==0?1:region==1?12001:24001);
            int block=region==2?80:120;
            int source=control?(ref557?6:ref585?2:1):local/(10*block);
            int compression=control?(ref6918?5:9):local%(10*block)/block;
            int mode=control?(ref6918?17:4):local%block;"""),
        ("rawVariant(0,source,h,past,issued,count,rawSeed,b)):\n                                sourceForFour(region,source,h,past,issued,count,rawSeed,b));",
         "sourceForFour(1,source,h,past,issued,count,rawSeed,b)):\n                                source32(region,source,h,past,issued,count,rawSeed,b));"),
        ("boolean usesOther=!control && region!=0 && compression==8;",
         "boolean usesOther=!control && compression==4;"),
        ("shortVariant(pool.values(),0,compression,h,other,rawSeed,profiles)):\n                            shortForFour(pool.values(),region,compression,h,other,rawSeed,profiles);",
         "shortForFour(pool.values(),1,compression,h,other,rawSeed,profiles)):\n                            short32(pool.values(),region,compression,h,other,rawSeed,profiles);"),
        ("""ref319?change.pick(choices,size,other,issued,count,0,3,3,plans[3],issueSeed):
                            joint.next(choices,size,other,issued,count,region,mode/(region==2?5:6),mode%(region==2?5:6),issueSeed);""",
         """ref6918?joint.next(choices,size,other,issued,count,1,2,5,issueSeed):
                            revised.pick(choices,size,other,issued,count,mode/10,mode%10,issueSeed);"""),
        ("    private static void writeNumbers",(HERE/"tail32_methods.inc").read_text()+"\n    private static void writeNumbers"),
        ("Executors.newFixedThreadPool(4)","Executors.newFixedThreadPool(6)"),
    ]
    for a,b in edits: body=replace(body,a,b)
    return body


def run():
    frozen=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("이미 고정된 실험이 있습니다.")
    parent=HERE.parent
    prior=json.loads((PRIOR/"generation.json").read_bytes())
    assert json.loads((PRIOR/"results.json").read_bytes())["frozen_sha256"]==prior["frozen_sha256"]
    source=parent/"regular-hit-800/TailReplay.java"
    drivers=[parent/"staged-coverage-800/StagedReplay.java",parent/"first-five-400/FirstFiveReplay.java",
             parent/"portfolio-grid-200/GridReplay.java",parent/"joint-557-2000/JointPolicy.java",
             parent/"four-set-4000/SetPolicy.java",parent/"four-set-8000/EightPolicy.java",
             PRIOR/"JointFourPolicy.java",HERE/"SelectiveTail.java"]
    files={source,*drivers,PRIOR/"results.json",PRIOR/"replay.py",PRIOR/"joint_four_methods.inc",
           HERE/"tail32_methods.inc",HERE/"plan.json",HERE/"replay.py"}
    for name in prior["source_sha256"]:
        if not name.endswith("results.json"):
            files.add(parent/name)
    hashes={str(p.relative_to(parent)):digest(p) for p in sorted(files)}
    for key in hashes.keys() & prior["source_sha256"].keys():
        assert hashes[key]==prior["source_sha256"][key]
    official_path=parent/"regular-hit-1000/official-draws.json"
    assert digest(official_path)==prior["official_sha256"]
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-32k-") as tmp:
        tmp=Path(tmp)
        code=tmp/"Replay32000.java"
        code.write_text(project(source.read_text()))
        projected=digest(code)
        tsv="round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(official().items()))
        history=hashlib.sha256(tsv.encode()).hexdigest()
        assert history==prior["history_sha256"]
        draws=tmp/"draws.tsv"
        draws.write_text(tsv)
        subprocess.run([jdk/"javac","-proc:none","-d",tmp,code,*drivers],check=True)
        subprocess.run([jdk/"java","-Xmx1400m","-cp",tmp,"Replay32000",draws,frozen],check=True)
    assert hashes=={str(p.relative_to(parent)):digest(p) for p in files}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(frozen),projected_source_sha256=projected,source_sha256=hashes,
                       official_sha256=digest(official_path),history_sha256=history,novel_cases=32000,
                       format=prior["format"].replace("16003 rows","32003 rows"),
                       references={"32001":"557","32002":"585","32003":"6918"}),f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    run()
