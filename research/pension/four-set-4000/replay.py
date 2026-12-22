"""Freeze matching first-five results for 4,000 candidates and two reference methods."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"joint-557-2000"
SPEC=importlib.util.spec_from_file_location("replay2000",PRIOR/"replay.py")
EARLIER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EARLIER)
replace=EARLIER.replace
digest=EARLIER.digest
official=EARLIER.EARLIER.official


def project(source):
    body=EARLIER.project(source)
    edits=[
        ("public final class JointReplay","public final class FourSetReplay"),
        ("JointPolicy profiles,int[] past) throws Exception {","JointPolicy profiles,SetPolicy sets,int[] past) throws Exception {"),
        ("var profiles=new JointPolicy(previous);","var profiles=new JointPolicy(previous);\n        var sets=new SetPolicy(previous);"),
        ("for (int i=0;i<5;i++) context(out,r,i,h,bridge,profiles,previous);",
         "for (int i=0;i<3;i++) context(out,r,i,h,bridge,profiles,sets,previous);"),
        ("""for (int id=1;id<=2001;id++) {
            boolean control=id==2001;
            int source=control?6:(id-1)/200;
            int compression=control?9:(id-1)%200/20;
            int mode=control?4:(id-1)%20;""","""int[][] decks=new int[5][];
        for(int i=0;i<5;i++) decks[i]=sets.order(i,base);
        for (int id=1;id<=4002;id++) {
            boolean control=id>4000;
            boolean ref557=id==4001;
            int region=id<=2000?0:1;
            int source=control?(ref557?6:2):(id-1)/200;
            int compression=control?9:(id-1)%200/20+region*10;
            int mode=control?4:(id-1)%20+region*20;"""),
        ("for (int slot=0;slot<(single?1:10);slot++) {","for (int slot=0;slot<5;slot++) {"),
        ("var key=new RawKey(source+(control?10:0),count==0?-1:issued[0]);",
         "var key=new RawKey(source+(control?20:0),count==0?-1:issued[0]);"),
        ("""original.add(control?raw(source,h,issued,count,rawSeed,b):
                                jointRaw(source,h,past,issued,count,rawSeed,b));""",
         """original.add(control?(ref557?raw(source,h,issued,count,rawSeed,b):
                                jointRaw(source,h,past,issued,count,rawSeed,b)):
                                setRaw(source,h,past,issued,count,rawSeed,b));"""),
        ("boolean usesOther=!control && compression==5;","boolean usesOther=!control && compression==14;"),
        ("control?compression:compression+10","control?compression:compression+20"),
        ("""int[] values=control?compress(pool.values(),compression,h,other,rawSeed):
                            jointShort(pool.values(),compression,h,other,rawSeed,profiles);""",
         """int[] values=control?(ref557?compress(pool.values(),compression,h,other,rawSeed):
                            jointShort(pool.values(),compression,h,other,rawSeed,profiles)):
                            setShort(pool.values(),compression,h,other,rawSeed,profiles);"""),
        ("""if (control) {
                    n=pick(list,issued,count,mode,h,b,issueSeed);
                } else {""","""if (ref557) {
                    n=pick(list,issued,count,mode,h,b,issueSeed);
                } else {"""),
        ("n=size==0?-1:profiles.choose(choices,size,other,issued,count,mode,issueSeed);",
         """n=size==0?-1:control?profiles.choose(choices,size,other,issued,count,mode,issueSeed):
                            sets.choose(choices,size,other,issued,count,mode,issueSeed,decks[mode%20/4]);"""),
        ("    private static void writeNumbers",
         (HERE/"set_methods.inc").read_text()+"\n    private static void writeNumbers"),
    ]
    for old,new in edits:
        body=replace(body,old,new)
    return body


def run():
    raw=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if raw.exists() or manifest.exists():
        raise FileExistsError("이미 고정한 실험을 덮어쓸 수 없습니다.")
    parent=HERE.parent
    previous=json.loads((PRIOR/"generation.json").read_bytes())
    assert json.loads((PRIOR/"results.json").read_bytes())["frozen_sha256"]==previous["frozen_sha256"]
    official_path=parent/"regular-hit-1000/official-draws.json"
    assert digest(official_path)==previous["official_sha256"]
    source=parent/"regular-hit-800/TailReplay.java"
    drivers=[parent/"staged-coverage-800/StagedReplay.java",parent/"first-five-400/FirstFiveReplay.java",
             parent/"portfolio-grid-200/GridReplay.java",PRIOR/"JointPolicy.java",HERE/"SetPolicy.java"]
    files=[source,*drivers,HERE/"set_methods.inc",HERE/"replay.py",HERE/"plan.json",
           PRIOR/"replay.py",PRIOR/"joint_methods.inc",PRIOR/"results.json",
           parent/"regular-hit-1000/replay.py",parent/"regular-hit-1000/compression.inc"]
    hashes={str(p.relative_to(parent)):digest(p) for p in files}
    for p in [source,*drivers[:-1]]:
        k=str(p.relative_to(parent))
        assert hashes[k]==previous["source_sha256"][k]
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-4sets-") as tmp:
        work=Path(tmp)
        built=work/"FourSetReplay.java"
        built.write_text(project(source.read_text()))
        projected=digest(built)
        draws="round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(official().items()))
        input_hash=hashlib.sha256(draws.encode()).hexdigest()
        assert input_hash==previous["history_sha256"]
        input_file=work/"draws.tsv"
        input_file.write_text(draws)
        subprocess.run([jdk/"javac","-proc:none","-d",work,built,*drivers],check=True)
        subprocess.run([jdk/"java","-Xmx768m","-cp",work,"FourSetReplay",input_file,raw],check=True)
    assert hashes=={str(p.relative_to(parent)):digest(p) for p in files}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(raw),projected_source_sha256=projected,source_sha256=hashes,
                       history_sha256=input_hash,official_sha256=digest(official_path),
                       format=previous["format"].replace("2001 rows","4002 rows"),
                       novel_cases=4000,controls={"4001":"557","4002":"585"}),f,ensure_ascii=False,indent=2)
        f.write("\n")


if __name__=="__main__":
    run()
