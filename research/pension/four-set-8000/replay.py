"""Freeze 8,000 first-four/first-five cases and three exact reference arms."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"four-set-4000"
SPEC=importlib.util.spec_from_file_location("replay4000",PRIOR/"replay.py")
EARLIER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EARLIER)
replace=EARLIER.replace
digest=EARLIER.digest
official=EARLIER.official


def project(source):
    body=EARLIER.project(source)
    edits=[
        ("public final class FourSetReplay","public final class EightSetReplay"),
        ("SetPolicy sets,int[] past) throws Exception {","SetPolicy sets,EightPolicy change,int[] past) throws Exception {"),
        ("var sets=new SetPolicy(previous);","var sets=new SetPolicy(previous);\n        var change=new EightPolicy(previous);"),
        ("context(out,r,i,h,bridge,profiles,sets,previous);","context(out,r,i,h,bridge,profiles,sets,change,previous);"),
        ("""for (int id=1;id<=4002;id++) {
            boolean control=id>4000;
            boolean ref557=id==4001;
            int region=id<=2000?0:1;
            int source=control?(ref557?6:2):(id-1)/200;
            int compression=control?9:(id-1)%200/20+region*10;
            int mode=control?4:(id-1)%20+region*20;""","""int[][] plans=new int[6][];
        for(int i=0;i<6;i++) plans[i]=change.targetOrder(i,base);
        for (int id=1;id<=8003;id++) {
            boolean control=id>8000;
            boolean ref557=id==8001, ref585=id==8002, ref2868=id==8003;
            int region=id<=3000?0:id<=6000?1:2;
            int local=id-(region==0?1:region==1?3001:6001);
            int block=region==2?20:30;
            int source=control?(ref557?6:ref585?2:14):local/(10*block);
            int compression=control?(ref2868?13:9):local%(10*block)/block;
            int mode=control?(ref2868?27:4):local%block;"""),
        ("var key=new RawKey(source+(control?20:0),count==0?-1:issued[0]);",
         "var key=new RawKey(source+(control?40:10*region),count==0?-1:issued[0]);"),
        ("""original.add(control?(ref557?raw(source,h,issued,count,rawSeed,b):
                                jointRaw(source,h,past,issued,count,rawSeed,b)):
                                setRaw(source,h,past,issued,count,rawSeed,b));""",
         """original.add(control?(ref557?raw(source,h,issued,count,rawSeed,b):
                                ref585?jointRaw(source,h,past,issued,count,rawSeed,b):
                                setRaw(source,h,past,issued,count,rawSeed,b)):
                                rawVariant(region,source,h,past,issued,count,rawSeed,b));"""),
        ("boolean usesOther=!control && compression==14;","boolean usesOther=!control && region==1 && compression==5;"),
        ("control?compression:compression+20","control?compression:compression+20+region*10"),
        ("""int[] values=control?(ref557?compress(pool.values(),compression,h,other,rawSeed):
                            jointShort(pool.values(),compression,h,other,rawSeed,profiles)):
                            setShort(pool.values(),compression,h,other,rawSeed,profiles);""",
         """int[] values=control?(ref557?compress(pool.values(),compression,h,other,rawSeed):
                            ref585?jointShort(pool.values(),compression,h,other,rawSeed,profiles):
                            setShort(pool.values(),compression,h,other,rawSeed,profiles)):
                            shortVariant(pool.values(),region,compression,h,other,rawSeed,profiles);"""),
        ("""n=size==0?-1:control?profiles.choose(choices,size,other,issued,count,mode,issueSeed):
                            sets.choose(choices,size,other,issued,count,mode,issueSeed,decks[mode%20/4]);""",
         """n=size==0?-1:ref585?profiles.choose(choices,size,other,issued,count,mode,issueSeed):
                            ref2868?sets.choose(choices,size,other,issued,count,mode,issueSeed,decks[mode%20/4]):
                            change.pick(choices,size,other,issued,count,region,mode/5,mode%5,plans[mode/5],issueSeed);"""),
        ("    private static void writeNumbers",(HERE/"variant_methods.inc").read_text()+"\n    private static void writeNumbers")
    ]
    for old,new in edits:
        body=replace(body,old,new)
    return body


def run():
    frozen=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if frozen.exists() or manifest.exists():
        raise FileExistsError("기존 고정 기록을 덮어쓸 수 없습니다.")
    parent=HERE.parent
    prior=json.loads((PRIOR/"generation.json").read_bytes())
    assert json.loads((PRIOR/"results.json").read_bytes())["frozen_sha256"]==prior["frozen_sha256"]
    official_path=parent/"regular-hit-1000/official-draws.json"
    assert digest(official_path)==prior["official_sha256"]
    source=parent/"regular-hit-800/TailReplay.java"
    drivers=[parent/"staged-coverage-800/StagedReplay.java",parent/"first-five-400/FirstFiveReplay.java",
             parent/"portfolio-grid-200/GridReplay.java",parent/"joint-557-2000/JointPolicy.java",PRIOR/"SetPolicy.java",
             HERE/"EightPolicy.java"]
    inputs=[source,*drivers,PRIOR/"results.json",PRIOR/"replay.py",PRIOR/"set_methods.inc",
            parent/"joint-557-2000/replay.py",parent/"joint-557-2000/joint_methods.inc",
            parent/"regular-hit-1000/replay.py",parent/"regular-hit-1000/compression.inc",
            HERE/"variant_methods.inc",HERE/"plan.json",HERE/"replay.py"]
    hashes={str(x.relative_to(parent)):digest(x) for x in inputs}
    for name,previous in prior["source_sha256"].items():
        if name in hashes: assert hashes[name]==previous
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-8k-") as tmp:
        tmp=Path(tmp)
        code=tmp/"EightSetReplay.java"
        code.write_text(project(source.read_text()))
        class_hash=digest(code)
        tsv="round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(official().items()))
        history=hashlib.sha256(tsv.encode()).hexdigest()
        assert history==prior["history_sha256"]
        draws=tmp/"draws.tsv"
        draws.write_text(tsv)
        subprocess.run([jdk/"javac","-proc:none","-d",tmp,code,*drivers],check=True)
        subprocess.run([jdk/"java","-Xmx896m","-cp",tmp,"EightSetReplay",draws,frozen],check=True)
    assert hashes=={str(x.relative_to(parent)):digest(x) for x in inputs}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(frozen),projected_source_sha256=class_hash,source_sha256=hashes,
                       official_sha256=digest(official_path),history_sha256=history,novel_cases=8000,
                       format=prior["format"].replace("4002 rows","8003 rows"),
                       reference={"8001":"557","8002":"585","8003":"2868"}),f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    run()
