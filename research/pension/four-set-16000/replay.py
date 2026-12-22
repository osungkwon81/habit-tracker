"""Freeze 16,000 alternatives and exact reference replays before scoring."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"four-set-8000"
SPEC=importlib.util.spec_from_file_location("replay8000",PRIOR/"replay.py")
EARLIER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EARLIER)
replace=EARLIER.replace
digest=EARLIER.digest
official=EARLIER.official


def project(source):
    body=EARLIER.project(source)
    edits=[
        ("public final class EightSetReplay","public final class Replay16000"),
        ("EightPolicy change,int[] past) throws Exception {","EightPolicy change,JointFourPolicy joint,int[] past) throws Exception {"),
        ("var change=new EightPolicy(previous);","var change=new EightPolicy(previous);\n        var joint=new JointFourPolicy(previous);"),
        ("context(out,r,i,h,bridge,profiles,sets,change,previous);","context(out,r,i,h,bridge,profiles,sets,change,joint,previous);"),
        ("""for (int id=1;id<=8003;id++) {
            boolean control=id>8000;
            boolean ref557=id==8001, ref585=id==8002, ref2868=id==8003;
            int region=id<=3000?0:id<=6000?1:2;
            int local=id-(region==0?1:region==1?3001:6001);
            int block=region==2?20:30;
            int source=control?(ref557?6:ref585?2:14):local/(10*block);
            int compression=control?(ref2868?13:9):local%(10*block)/block;
            int mode=control?(ref2868?27:4):local%block;""","""for (int id=1;id<=16003;id++) {
            boolean control=id>16000;
            boolean ref557=id==16001, ref585=id==16002, ref319=id==16003;
            int region=id<=6000?0:id<=12000?1:2;
            int local=id-(region==0?1:region==1?6001:12001);
            int block=region==2?40:60;
            int source=control?(ref557?6:ref585?2:1):local/(10*block);
            int compression=control?(ref319?0:9):local%(10*block)/block;
            int mode=control?(ref319?18:4):local%block;"""),
        ("setRaw(source,h,past,issued,count,rawSeed,b)):\n                                rawVariant(region,source,h,past,issued,count,rawSeed,b));",
         "rawVariant(0,source,h,past,issued,count,rawSeed,b)):\n                                sourceForFour(region,source,h,past,issued,count,rawSeed,b));"),
        ("boolean usesOther=!control && region==1 && compression==5;","boolean usesOther=!control && region!=0 && compression==8;"),
        ("setShort(pool.values(),compression,h,other,rawSeed,profiles)):\n                            shortVariant(pool.values(),region,compression,h,other,rawSeed,profiles);",
         "shortVariant(pool.values(),0,compression,h,other,rawSeed,profiles)):\n                            shortForFour(pool.values(),region,compression,h,other,rawSeed,profiles);"),
        ("""ref2868?sets.choose(choices,size,other,issued,count,mode,issueSeed,decks[mode%20/4]):
                            change.pick(choices,size,other,issued,count,region,mode/5,mode%5,plans[mode/5],issueSeed);""",
         """ref319?change.pick(choices,size,other,issued,count,0,3,3,plans[3],issueSeed):
                            joint.next(choices,size,other,issued,count,region,mode/(region==2?5:6),mode%(region==2?5:6),issueSeed);"""),
        ("    private static void writeNumbers",(HERE/"joint_four_methods.inc").read_text()+"\n    private static void writeNumbers"),
        ("Executors.newFixedThreadPool(3)","Executors.newFixedThreadPool(4)"),
    ]
    for a,b in edits: body=replace(body,a,b)
    return body


def run():
    frozen=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("기존 고정 결과가 있습니다.")
    parent=HERE.parent
    prior=json.loads((PRIOR/"generation.json").read_bytes())
    assert json.loads((PRIOR/"results.json").read_bytes())["frozen_sha256"]==prior["frozen_sha256"]
    source=parent/"regular-hit-800/TailReplay.java"
    drivers=[parent/"staged-coverage-800/StagedReplay.java",parent/"first-five-400/FirstFiveReplay.java",
             parent/"portfolio-grid-200/GridReplay.java",parent/"joint-557-2000/JointPolicy.java",
             parent/"four-set-4000/SetPolicy.java",PRIOR/"EightPolicy.java",HERE/"JointFourPolicy.java"]
    files={source,*drivers,PRIOR/"results.json",PRIOR/"replay.py",PRIOR/"variant_methods.inc",
           HERE/"joint_four_methods.inc",HERE/"plan.json",HERE/"replay.py"}
    for name in prior["source_sha256"]:
        if not name.endswith("results.json"):
            files.add(parent/name)
    hashes={str(p.relative_to(parent)):digest(p) for p in sorted(files)}
    for key in hashes.keys() & prior["source_sha256"].keys():
        assert hashes[key]==prior["source_sha256"][key]
    official_path=parent/"regular-hit-1000/official-draws.json"
    assert digest(official_path)==prior["official_sha256"]
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-16k-") as tmp:
        tmp=Path(tmp)
        code=tmp/"Replay16000.java"
        code.write_text(project(source.read_text()))
        projected=digest(code)
        tsv="round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(official().items()))
        history=hashlib.sha256(tsv.encode()).hexdigest()
        assert history==prior["history_sha256"]
        draws=tmp/"draws.tsv"
        draws.write_text(tsv)
        subprocess.run([jdk/"javac","-proc:none","-d",tmp,code,*drivers],check=True)
        subprocess.run([jdk/"java","-Xmx1024m","-cp",tmp,"Replay16000",draws,frozen],check=True)
    assert hashes=={str(p.relative_to(parent)):digest(p) for p in files}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(frozen),projected_source_sha256=projected,source_sha256=hashes,
                       history_sha256=history,official_sha256=digest(official_path),novel_cases=16000,
                       format=prior["format"].replace("8003 rows","16003 rows"),
                       reference={"16001":"557","16002":"585","16003":"319"}),f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    run()
