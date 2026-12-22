"""Evaluate the original-panel results again with independently seeded candidate boards."""
from collections import Counter
import gzip
import json
from pathlib import Path
import random
from struct import Struct
import subprocess
import sys
import tempfile
from time import monotonic

from core import HERE, REF, digest, load_inputs
from search import HistoryBoard, Strategy, add, classify, pack, verify_representatives


def generate(path,offsets):
    raw_replay=REF.PRIOR
    previous=raw_replay.parent/"four-set-128000"
    manifest=json.loads((previous/"generation.json").read_bytes())
    root=HERE.parent
    assert all(digest(root/name)==sha for name,sha in manifest["source_sha256"].items())
    original=root/"regular-hit-800/TailReplay.java"
    prior_sources=[root/name for name in manifest["source_sha256"] if name.endswith(".java") and root/name!=original]
    inherited=REF.REPLAY.SOURCE.project(original.read_text()).split("    private static void context(",1)[0]
    fallback=(raw_replay/"ReplayStages.inc").read_text()
    tail=fallback.replace("arm<4","arm<1",1).replace("context<3","context<EXTRA_SEEDS.length",1)
    tail=tail.replace("+SEED_OFFSET[context]","+EXTRA_SEEDS[context]",1)
    assert tail!=fallback and "arm<1" in tail and "context<EXTRA_SEEDS.length" in tail and "+EXTRA_SEEDS[context]" in tail
    seeds="    private static final int[] EXTRA_SEEDS={"+",".join(map(str,offsets))+"};\n"
    body=inherited.replace("public final class Replay128000","public final class ExtraReplay",1)+seeds+tail
    jdk=Path("/Applications/Android Studio 3.app/Contents/jbr/Contents/Home/bin")
    with tempfile.TemporaryDirectory(prefix="pension-extra-seeds-") as tmp:
        tmp=Path(tmp)
        code=tmp/"ExtraReplay.java"
        code.write_text(body)
        tsv=tmp/"draws.tsv"
        tsv.write_text("round\tgroup\tnumber\n"+"".join(f"{r}\t{g}\t{n}\n" for r,(g,n,_) in sorted(REF.REPLAY.draws().items())))
        output=tmp/"extra.gz"
        subprocess.run([jdk/"javac","-proc:none","-d",tmp,code,*prior_sources],check=True)
        subprocess.run([jdk/"java","-Xmx384m","-cp",tmp,"ExtraReplay",tsv,output],check=True)
        with path.open("xb") as f:
            f.write(output.read_bytes())
        return digest(code)


def read_extra(frozen,offsets,nums):
    header=Struct(">HB")
    with gzip.open(frozen,"rb") as file:
        for r in range(157,346):
            signals=REF.DrawSignals(nums[:r-1])
            for seed,offset in enumerate(offsets,1):
                assert header.unpack(file.read(3))==(r,seed-1)
                raw,short=[],[]
                for _ in range(2):
                    raw.append(REF.read_nums(file,250))
                    short.append(REF.read_nums(file,50))
                    assert set(short[-1])<=set(raw[-1])
                reference=REF.read_nums(file,4)
                seed_base=(0x145B2+r*1_000_003+offset)*32
                board=REF.CandidateBoard(raw,short,reference,signals,seed_base)
                assert board.issue("baseline",())==list(reference)
                yield HistoryBoard(r,seed,board,nums[r-1])
        assert file.read(1)==b""


def metrics(rule,contexts):
    totals=[0]*6
    today=[0]*6
    complete=0
    for ctx in contexts:
        output=ctx.issue(rule)
        if len(output)!=4:
            continue
        complete+=1
        result=classify(output,ctx.winner)
        add(totals,result)
        if ctx.round==345:
            add(today,result)
    return dict(all=pack(totals,complete),today=pack(today,6))


def run(recover=False):
    plan=json.loads((HERE/"additional-seeds.json").read_bytes())
    search=json.loads((HERE/"search-results.json").read_bytes())
    assert search["source_sha256"]==digest(HERE/"search.py")
    assert search["plan_sha256"]==digest(HERE/"search-plan.json")
    _,original,_,nums=load_inputs()
    assert search["frozen_sha256"]==digest(original)
    offsets=plan["offsets"]
    assert len(set(offsets))==len(offsets)==6 and set(offsets).isdisjoint(REF.OFFSET)
    frozen=HERE/"extra-frozen.bin.gz"
    java_sha=None if recover else generate(frozen,offsets)
    contexts=list(read_extra(frozen,offsets,nums))
    target=6*189
    assert len(contexts)==target
    baseline_rule=Strategy((),100,"always","baseline")
    for ctx in contexts:
        assert ctx.issue(baseline_rule)==ctx.board.reference
    baseline=metrics(baseline_rule,contexts)
    available=sum(any(ctx.winner in shortlist for shortlist in ctx.board.short) for ctx in contexts)
    candidates={}
    chosen=search["selected"]
    for item in chosen.values():
        row=item["summary"]
        candidates.setdefault(row["fingerprint"],row)
    selected_keys=set(candidates)
    # Every original output has one representative. Repeated rules stay in the original archive.
    shuffled=search["cases"][:]
    random.Random(345061).shuffle(shuffled)
    for row in shuffled:
        if recover and (row["all"]["sixth"]<search["baseline"]["sixth"] or not row["all"]["multi"] or not row["all"]["exact"]):
            continue
        candidates.setdefault(row["fingerprint"],row)
    results={}
    budget=max(0,560-search["elapsed_seconds"])
    start=monotonic()
    timed_out=False
    for key,row in candidates.items():
        if key not in selected_keys and monotonic()-start>=budget:
            timed_out=True
            break
        rule=Strategy(**row["rule"])
        results[key]=metrics(rule,contexts)
        if len(results)%200==0:
            print(f"{monotonic()-start:.0f}초 · 새 시드 {len(results)}개 설정",flush=True)
    elapsed=monotonic()-start
    chosen_summary={label:dict(original=case["summary"],additional=results[case["summary"]["fingerprint"]])
                    for label,case in chosen.items()}
    stable=[dict(rule=candidates[key]["rule"],original=candidates[key]["all"],additional=value)
            for key,value in results.items() if candidates[key]["all"]["complete"]==567 and candidates[key]["all"]["multi"]>0
            and candidates[key]["all"]["sixth"]>=search["baseline"]["sixth"] and candidates[key]["all"]["exact"]>=1
            and value["all"]["complete"]==target and value["all"]["multi"]>0 and value["all"]["sixth"]>=baseline["all"]["sixth"]]
    stable.sort(key=lambda row:(min(row["original"]["multi"],row["additional"]["all"]["multi"]/2),
                               row["original"]["sixth"]+row["additional"]["all"]["sixth"]/2),reverse=True)
    output=dict(seeds=offsets,contexts=target,complete=len(results),recovery=recover,elapsed_seconds=elapsed,
                total_exploration_seconds=elapsed+search["elapsed_seconds"],deadline_reached=timed_out,
                baseline=baseline,exact_available=available,selected=chosen_summary,stable_count=len(stable),
                stable=stable[:8],archive_sha256=digest(frozen),java_source_sha256=java_sha,source_sha256=digest(Path(__file__)),
                input_sha256=digest(HERE/"search-results.json"),cases=results)
    with (HERE/"additional-results.json").open("x") as f:
        json.dump(output,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    print("새 시드 완료",len(results),round(elapsed,1),"합계",round(output["total_exploration_seconds"],1),flush=True)
    print("기준",baseline,"압축에 1등 있는 경우",available,"양쪽 6등 기준 충족",len(stable),flush=True)
    for label,item in chosen_summary.items():
        print(label,item["original"]["rule"],item["additional"],flush=True)
    if stable:
        print("기존·추가 시드 충족 상위",stable[0],flush=True)


if __name__=="__main__":
    run(recover="--recover" in sys.argv[1:])
