"""Freeze new candidate stages using the same historical issue chronology as 557."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"regular-hit-1000"
TAIL=HERE.parent/"regular-hit-800"
SPEC=importlib.util.spec_from_file_location("replay1000",PRIOR/"replay.py")
EARLIER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EARLIER)
digest=EARLIER.digest
replace=EARLIER.replace


def project(source):
    body=EARLIER.project(source)
    body=replace(body,"public final class ExtendedTailReplay","public final class JointReplay")
    body=replace(body,"RatePolicies profiles) throws Exception {","JointPolicy profiles,int[] past) throws Exception {")
    body=replace(body,"var profiles=new RatePolicies(previous);","var profiles=new JointPolicy(previous);")
    body=replace(body,"context(out,r,i,h,bridge,profiles);","context(out,r,i,h,bridge,profiles,previous);")
    body=replace(body,"""for (int id=1;id<=1002;id++) {
            boolean control=id>1000;
            int legacy=id==1001?511:557;
            int source=control?(legacy-1)/80:(id-1)/100;
            int compression=control?(legacy-1)%80/8:(id-1)%100/10;
            int mode=control?(legacy-1)%8:(id-1)%10;""","""for (int id=1;id<=2001;id++) {
            boolean control=id==2001;
            int source=control?6:(id-1)/200;
            int compression=control?9:(id-1)%200/20;
            int mode=control?4:(id-1)%20;""")
    body=replace(body,"var key=new RawKey(source,count==0?-1:issued[0]);",
                   "var key=new RawKey(source+(control?10:0),count==0?-1:issued[0]);")
    body=replace(body,"original.add(raw(source,h,issued,count,rawSeed,b));",
                   """original.add(control?raw(source,h,issued,count,rawSeed,b):
                                jointRaw(source,h,past,issued,count,rawSeed,b));""")
    body=replace(body,"boolean usesOther=control?compression==7:compression==5 || compression==8;",
                   "boolean usesOther=!control && compression==5;")
    body=replace(body,"compressNew(pool.values(),compression,h,other,rawSeed);","jointShort(pool.values(),compression,h,other,rawSeed,profiles);")
    body=replace(body,(PRIOR/"compression.inc").read_text(),(HERE/"joint_methods.inc").read_text())
    return body


def run():
    output=HERE/"frozen.bin.gz"
    manifest=HERE/"generation.json"
    if output.exists() or manifest.exists():
        raise FileExistsError("이미 고정한 실험을 덮어쓸 수 없습니다.")
    previous=json.loads((PRIOR/"generation.json").read_bytes())
    assert json.loads((PRIOR/"results.json").read_bytes())["frozen_sha256"]==previous["frozen_sha256"]
    official=PRIOR/"official-draws.json"
    assert digest(official)==previous["official_sha256"]
    inputs=EARLIER.official()
    sources=[TAIL/"TailReplay.java",HERE.parent/"staged-coverage-800/StagedReplay.java",
             HERE.parent/"first-five-400/FirstFiveReplay.java",HERE.parent/"portfolio-grid-200/GridReplay.java"]
    evidence=[*sources,PRIOR/"replay.py",PRIOR/"compression.inc",PRIOR/"results.json",
              HERE/"JointPolicy.java",HERE/"joint_methods.inc",HERE/"replay.py",HERE/"plan.json"]
    hashes={str(p.relative_to(HERE.parent)):digest(p) for p in evidence}
    assert all(hashes[str(p.relative_to(HERE.parent))]==previous["source_sha256"][str(p.relative_to(HERE.parent))] for p in sources)
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-joint-557-") as temp:
        work=Path(temp)
        code=work/"JointReplay.java"
        code.write_text(project(sources[0].read_text()))
        source_hash=digest(code)
        text="round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(inputs.items()))
        history_hash=hashlib.sha256(text.encode()).hexdigest()
        assert history_hash==previous["history_sha256"]
        path=work/"draws.tsv"
        path.write_text(text)
        subprocess.run([jdk/"javac","-proc:none","-d",work,code,HERE/"JointPolicy.java",*sources[1:]],check=True)
        subprocess.run([jdk/"java","-Xmx768m","-cp",work,"JointReplay",path,output],check=True)
    assert hashes=={str(p.relative_to(HERE.parent)):digest(p) for p in evidence}
    with manifest.open("x") as f:
        json.dump(dict(frozen_sha256=digest(output),projected_source_sha256=source_hash,history_sha256=history_hash,
                       official_sha256=digest(official),source_sha256=hashes,
                       controls={"2001":"557"},arms=2001,format=previous["format"].replace("1002 rows","2001 rows")),f,
                  indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    run()
