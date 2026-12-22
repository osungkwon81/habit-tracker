"""Test the one-pair cap before any candidate exploration."""
from collections import Counter
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/"55837-ending-repeat-345"
SPEC=importlib.util.spec_from_file_location("uncapped_issuance",PREVIOUS/"compare.py")
UNCAPPED=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UNCAPPED)
REF=UNCAPPED.REFERENCE
digest=UNCAPPED.digest


class CappedBoard(UNCAPPED.RepeatEndingBoard):
    def eligible(self,type_id,issued):
        remaining=super().eligible(type_id,issued)
        used={n%10 for n in issued}
        if len(used)<len(issued):
            return tuple(n for n in remaining if n%10 not in used)
        return remaining


def load_inputs():
    old=json.loads((PREVIOUS/"results.json").read_bytes())
    path=REF.PRIOR/"frozen.bin.gz"
    assert digest(path)==old["frozen_sha256"]
    assert digest(PREVIOUS/"compare.py")==old["analysis_sha256"]
    history=REF.REPLAY.draws()
    nums=[int(draw[1]) for _,draw in sorted(history.items())]
    return old,path,history,nums


def compare():
    old,path,history,nums=load_inputs()
    base=old["results"]["55837 기준"]
    rows=[]
    for index,(r,s,boards) in enumerate(REF.read_boards(path,nums)):
        board=boards[0]
        variant=CappedBoard(board.raw,board.short,board.reference,board.signals,board.seed)
        group,winner,_=history[r]
        winner=int(winner)
        assert base["rows"][index]["issued"]==[f"{n:06d}" for n in board.reference]
        issued=variant.issue("baseline",())
        assert len(issued)==4 and issued[0]==board.reference[0]
        counts=Counter(n%10 for n in issued)
        assert max(counts.values())<=2 and sum(n==2 for n in counts.values())<=1
        assert len({n%100 for n in issued})==4
        ends=[n%10 for n in issued]
        trace=REF.exact_trace(board,r,s,issued,winner)
        if trace:
            trace["group"]=int(group)
        rows.append(dict(round=r,seed=s,ends=ends,issued=[f"{n:06d}" for n in issued],
                         hits=UNCAPPED.grades(issued,winner),jackpot=trace))
    result=UNCAPPED.summarize(rows)
    base_counts=base["overall"]["hit_sets"]
    hit=result["hit_sets"]
    sufficient=result["multi_conditions"]>0 and hit["sixth"]>=base_counts["sixth"] and hit["exact"]>=base_counts["exact"]
    with (HERE/"core-results.json").open("x") as out:
        json.dump(dict(sufficient=sufficient,core=result,baseline=base["overall"],latest=UNCAPPED.summarize(
            [row for row in rows if row["round"]==345]),rows=rows,frozen_sha256=digest(path),source_sha256=digest(Path(__file__))),
            out,ensure_ascii=False,separators=(",",":"))
        out.write("\n")
    print("기본 비교 목표 충족",sufficient)
    print(result)


if __name__=="__main__":
    compare()
