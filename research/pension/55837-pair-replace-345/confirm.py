"""Check the preselected substitutions on three new seed contexts per draw."""
import json
from pathlib import Path

from refine import RefinedContext, evaluate as evaluate_refined
from replacement345 import HERE, PRIOR, core, digest, evaluate, extra, panel_baselines, search


def check():
    plan=json.loads((HERE/"plan.json").read_bytes())
    results=json.loads((HERE/"summary.json").read_bytes())
    assert digest(HERE/"search-results.jsonl")==results["result_sha256"]
    assert all(digest(HERE/name)==sha for name,sha in results["sources"].items())
    refinements=json.loads((HERE/"refine-summary.json").read_bytes())
    assert digest(HERE/"refine-results.jsonl")==refinements["results_sha256"]
    assert digest(HERE/"summary.json")==refinements["first_summary_sha256"]
    last=json.loads((PRIOR/"search-results.json").read_bytes())
    prior_new=json.loads((PRIOR/"additional-results.json").read_bytes())
    offsets=plan["new_offsets"]
    assert len(set(offsets))==3 and set(offsets).isdisjoint(prior_new["seeds"]+list(core.REF.OFFSET))
    fresh=HERE/"confirmation-frozen.bin.gz"
    java_sha=extra.generate(fresh,offsets)
    _,_,history,nums=core.load_inputs()
    incumbent=search.Strategy(**last["selected"]["most_multiple"]["summary"]["rule"])
    contexts=[RefinedContext(board,nums[:board.round-1],incumbent) for board in extra.read_extra(fresh,offsets,nums)]
    assert len(contexts)==567
    baselines=panel_baselines([contexts])
    for i in (0,1):
        rows=[c for c in contexts if c.round==345]
        baselines[i][0]["latest"]=panel_baselines([rows])[i][0]["scores"]
    saved,chosen={},{}
    for label,candidate in results["best"].items():
        key=tuple(candidate["config"])
        if key not in saved:
            saved[key]=evaluate(key,[contexts],with_trace=True)
        chosen["replace_"+label]=saved[key]
    for label,candidate in refinements["best"].items():
        key=tuple(candidate["base"]),tuple(candidate["step"])
        if key not in saved:
            saved[key]=evaluate_refined(*key,[contexts],with_trace=True)
        chosen["refine_"+label]=saved[key]
    count=sum(any(c.winner in bucket for bucket in c.board.short) for c in contexts)
    with (HERE/"confirmation.json").open("x") as file:
        json.dump(dict(baselines=baselines,candidates=chosen,offsets=offsets,exact_in_shortlist=count,
                       java_sha256=java_sha,archive_sha256=digest(fresh),summary_sha256=digest(HERE/"summary.json"),
                       refine_summary_sha256=digest(HERE/"refine-summary.json"),
                       scorer_sha256=digest(Path(__file__))),file,ensure_ascii=False,indent=2)
        file.write("\n")
    print("새 시드 기준",baselines,"압축에 1등 남은 조건",count,flush=True)
    for label,summary in chosen.items():
        print(label,summary,flush=True)


if __name__=="__main__":
    check()
