"""Reuse the frozen 800-case generator and replace only the new panel's compression and issue policies."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"regular-hit-800"
CORE=HERE.parent/"staged-coverage-800"
BASE=HERE.parent/"portfolio-followup-100"
sys.path.insert(0,str(BASE))
from run import checked_draws,digest


def official():
    original=checked_draws(BASE/"official-draws.json")
    public=json.loads((HERE/"official-draws.json").read_bytes())["data"]["result"]
    raw={d["psltEpsd"]:(d["wnBndNo"],d["wnRnkVl"],d["bnsRnkVl"]) for d in public if d["psltEpsd"]<=344}
    if set(raw)!=set(range(1,345)) or any(raw[r]!=orig for r,orig in original.items()):
        raise ValueError("1~343회 이전 기록과 공식 스냅샷이 다릅니다.")
    if not all(re.fullmatch("[0-9]{6}",n) for n in raw[344][1:]) or raw[344][0] not in "12345":
        raise ValueError("344회 데이터 오류")
    return raw


def replace(source,a,b):
    if source.count(a)!=1:
        raise ValueError("이전 생성 소스가 예상한 구성과 다릅니다: "+a)
    return source.replace(a,b)


def project(source):
    source=replace(source,"public final class TailReplay","public final class ExtendedTailReplay")
    source=replace(source,"int context,History h,Bridge b) throws Exception {",
                   "int context,History h,Bridge b,RatePolicies profiles) throws Exception {")
    source=replace(source,"for (int id=1;id<=800;id++) {\n            int source=(id-1)/80,compression=(id-1)%80/8,mode=(id-1)%8;",
                   """for (int id=1;id<=1002;id++) {
            boolean control=id>1000;
            int legacy=id==1001?511:557;
            int source=control?(legacy-1)/80:(id-1)/100;
            int compression=control?(legacy-1)%80/8:(id-1)%100/10;
            int mode=control?(legacy-1)%8:(id-1)%10;""")
    source=replace(source,"var shortKey=new ShortKey(poolId,compression,compression==7?opposing:NONE);",
                   """boolean usesOther=control?compression==7:compression==5 || compression==8;
                    var shortKey=new ShortKey(poolId,control?compression:compression+10,usesOther?opposing:NONE);""")
    source=replace(source,"compressed.add(new Shortlist(poolId,compress(pool.values(),compression,h,other,rawSeed)));",
                   """int[] values=control?compress(pool.values(),compression,h,other,rawSeed):
                            compressNew(pool.values(),compression,h,other,rawSeed);
                        compressed.add(new Shortlist(poolId,values));""")
    source=replace(source,"int n=pick(compressed.get(shortIds[type]).values(),issued,count,mode,h,b,single?rawSeed:rawSeed+16);",
                   """int[] list=compressed.get(shortIds[type]).values();
                long issueSeed=single?rawSeed:rawSeed+16;
                int n;
                if (control) {
                    n=pick(list,issued,count,mode,h,b,issueSeed);
                } else {
                    int[] choices=new int[50];
                    int size=(int)b.eligible.invoke(null,list,issued,count,choices);
                    int[] other=opposing==NONE?null:compressed.get(opposing).values();
                    n=size==0?-1:profiles.choose(choices,size,other,issued,count,mode,issueSeed);
                }""")
    source=replace(source,"var h=new History(Arrays.copyOf(all,r-1),bridge);",
                   """int[] previous=Arrays.copyOf(all,r-1);
        var h=new History(previous,bridge);
        var profiles=new RatePolicies(previous);""")
    source=replace(source,"context(out,r,i,h,bridge);","context(out,r,i,h,bridge,profiles);")
    for a,b in (("lines.size()!=344","lines.size()!=345"),("int[] all=new int[343];","int[] all=new int[344];"),
                ("i<=343","i<=344"),("r<=341","r<=344"),("next<=341","next<=344")):
        source=replace(source,a,b)
    return replace(source,"    private static void writeNumbers",
                   (HERE/"compression.inc").read_text()+"\n    private static void writeNumbers")


def replay():
    output=HERE/"frozen.bin.gz"
    proof=HERE/"generation.json"
    if output.exists() or proof.exists():
        raise FileExistsError("이미 보존된 실험입니다.")
    data=official()
    previous=json.loads((PRIOR/"generation.json").read_bytes())
    sources=[PRIOR/"TailReplay.java",CORE/"StagedReplay.java",
             HERE.parent/"first-five-400/FirstFiveReplay.java",HERE.parent/"portfolio-grid-200/GridReplay.java"]
    evidence=[*sources,HERE/"RatePolicies.java",HERE/"compression.inc",HERE/"replay.py",HERE/"plan.json"]
    hashes={str(p.relative_to(HERE.parent)):digest(p) for p in evidence}
    assert all(hashes[str(p.relative_to(HERE.parent))]==previous["sources_sha256"][str(p.relative_to(HERE.parent))] for p in sources)
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-reg1000-") as tmp:
        work=Path(tmp)
        generated=work/"ExtendedTailReplay.java"
        generated.write_text(project(sources[0].read_text()))
        projected=digest(generated)
        header="round\tgroup\tnumber\n"
        lines=[f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(data.items())]
        common=header+"".join(lines[:-1])
        import hashlib
        assert hashlib.sha256(common.encode()).hexdigest()==previous["history_sha256"]
        draws=work/"draws.tsv"
        draws.write_text(common+lines[-1])
        history=digest(draws)
        subprocess.run([jdk/"javac","-proc:none","-d",work,generated,HERE/"RatePolicies.java",*sources[1:]],check=True)
        subprocess.run([jdk/"java","-Xmx768m","-cp",work,"ExtendedTailReplay",draws,output],check=True)
    assert hashes=={str(p.relative_to(HERE.parent)):digest(p) for p in evidence}
    with proof.open("x") as f:
        json.dump(dict(frozen_sha256=digest(output),projected_source_sha256=projected,
                       official_sha256=digest(HERE/"official-draws.json"),history_sha256=history,
                       compared_app_sha256=previous["app_and_uniform_sha256"],previous_results_sha256=digest(PRIOR/"results.json"),
                       source_sha256=hashes,arms=1002,format=previous["format"].replace("800 rows","1002 rows")),f,
                  indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    replay()
