"""Compare the deployed candidate boards with a repeat-last-digit issuance rule."""
from collections import Counter
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SOURCE=ROOT/"55837-final-issue-345/compare.py"
SPEC=importlib.util.spec_from_file_location("frozen_issue_reference",SOURCE)
REFERENCE=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REFERENCE)
digest=REFERENCE.digest

LABELS=("55837 기준","끝 한 자리 중복 허용")


class RepeatEndingBoard(REFERENCE.CandidateBoard):
    def eligible(self,type_id,issued):
        options=self.short[type_id]
        if not issued:
            return options
        last=REFERENCE.digits(issued[-1])
        suffixes={n%100 for n in issued[-3:]}
        return tuple(n for n in options if n not in issued and n%100 not in suffixes and
                     sum(a!=b for a,b in zip(REFERENCE.digits(n),last))>=3)


def grades(issued,winner):
    one=sum(n%10==winner%10 for n in issued)
    two=sum(n%100==winner%100 for n in issued)
    return dict(seventh=one-two,sixth=two,exact=issued.count(winner),any_prize=one)


def summarize(rows):
    distribution=Counter(row["hits"]["any_prize"] for row in rows)
    total=len(rows)
    actual={key:sum(row["hits"][key] for row in rows) for key in ("seventh","sixth","exact","any_prize")}
    with_hits={key:sum(row["hits"][key]>0 for row in rows) for key in actual}
    multi=[row for row in rows if row["hits"]["any_prize"]>=2]
    return dict(
        contexts=total, exact_distribution=[distribution[n] for n in range(5)], hit_sets=actual,
        conditions_with_hits=with_hits, multi_conditions=len(multi), multi_rounds=sorted({row["round"] for row in multi}),
        multi_seventh=sum(row["hits"]["seventh"]>=2 for row in rows),
        distinct_ending_distribution=dict(Counter(len(set(row["ends"])) for row in rows)),
        theoretical_any=sum(len(set(row["ends"])) for row in rows)/(total*10),
        theoretical_multi=sum(sum(n>=2 for n in Counter(row["ends"]).values()) for row in rows)/(total*10),
        jackpot=[row["jackpot"] for row in rows if row["jackpot"]],
    )


def run():
    manifest=json.loads((REFERENCE.PRIOR/"generation.json").read_bytes())
    frozen_path=REFERENCE.PRIOR/"frozen.bin.gz"
    assert digest(frozen_path)==manifest["frozen_sha256"]
    old=json.loads((ROOT/"55837-final-issue-345/results.json").read_bytes())
    assert old["frozen_sha256"]==manifest["frozen_sha256"]
    assert digest(SOURCE)==old["scorer_sha256"]
    history=REFERENCE.REPLAY.draws()
    numbers=[int(draw[1]) for _,draw in sorted(history.items())]
    rows=[[],[]]
    for r,s,boards in REFERENCE.read_boards(frozen_path,numbers):
        current=boards[0]
        alt=RepeatEndingBoard(current.raw,current.short,current.reference,current.signals,current.seed)
        existing=current.issue("baseline",())
        allowed=alt.issue("baseline",())
        assert existing==list(current.reference), (r,s,"기준 재현 불일치")
        assert len(existing)==len(allowed)==4 and existing[0]==allowed[0], (r,s,"첫 발급과 원본 공유 조건 오류")
        group,winner,_=history[r]
        winner=int(winner)
        for accepted,issued in enumerate((existing,allowed)):
            ends=[n%10 for n in issued]
            assert len({n%100 for n in issued})==4, (r,s,"끝 두 자리 중복")
            if accepted==0:
                assert len(set(ends))==4, (r,s,"기존 끝 한 자리 중복")
            for slot,n in enumerate(issued):
                assert n in current.short[slot%2]
                assert slot==0 or sum(a!=b for a,b in zip(REFERENCE.digits(n),REFERENCE.digits(issued[slot-1])))>=3
            row=dict(round=r,seed=s,ends=ends,issued=[f"{n:06d}" for n in issued],
                     hits=grades(issued,winner),jackpot=REFERENCE.exact_trace(current,r,s,issued,winner))
            if row["jackpot"]:
                row["jackpot"]["group"]=int(group)
            rows[accepted].append(row)
    result={}
    for label,data in zip(LABELS,rows,strict=True):
        assert len(data)==567
        result[label]=dict(overall=summarize(data), latest=summarize([row for row in data if row["round"]==345]), rows=data)
    baseline=result[LABELS[0]]["overall"]["conditions_with_hits"]
    previous=old["results"]["55837"]["cases"][0]["all"]
    assert all(baseline[k]==previous[k] for k in ("seventh","sixth","exact"))
    assert baseline["any_prize"]==previous["regular"]
    output=dict(results=result,source_sha256=digest(SOURCE),frozen_sha256=manifest["frozen_sha256"],
                plan_sha256=digest(HERE/"plan.json"),analysis_sha256=digest(Path(__file__)))
    with (HERE/"results.json").open("x") as f:
        json.dump(output,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    for label,item in result.items():
        print(label,item["overall"])
        print("345:",item["latest"])


if __name__=="__main__":
    run()
