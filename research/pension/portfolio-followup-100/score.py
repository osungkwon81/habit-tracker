"""Verify all frozen stages and score by independent draw and by random seed."""
from collections import Counter, defaultdict
import gzip
import hashlib
from html import escape
import json
from math import comb
import struct

from run import HERE, YESTERDAY, ARCHIVED, checked_draws, digest

SEGMENTS = ("sequence", "replicate", "third", "appeared", "cold")
STAGES = ("raw", "short", "final")
DEPTHS = (1, 2, 3, 4, 5, 6)
SIZES = (5, 10)
TYPES = ("APPEARED", "COLD_MIX")


def unpack_numbers(stream):
    n, = struct.unpack(">H", stream.read(2))
    raw = stream.read(3*n)
    assert len(raw) == 3*n
    return [(raw[i]<<16) | (raw[i+1]<<8) | raw[i+2] for i in range(0, len(raw), 3)]


def ordered_hash(values):
    return hashlib.sha256(",".join(f"{n:06d}" for n in values).encode()).hexdigest()


def distance(a,b):
    return sum(i != j for i,j in zip(f"{a:06d}",f"{b:06d}"))


def verify(pools, picks, previous):
    if len(picks) > 1:
        assert len(pools) == 2
    for typ,(attempts,raw,short) in enumerate(pools):
        assert 0 <= len(short) <= 50 and len(raw) <= 250 and 20000 >= attempts >= len(raw)
        assert len(set(raw)) == len(raw) and len(set(short)) == len(short) and set(short) <= set(raw)
        assert all(0 <= n < 1_000_000 and n not in previous for n in raw)
        if len(raw) == 250 and len(short) != 50:
            raise ValueError("250개 확보 뒤 압축 실패")
        if typ == 1 and raw:
            assert picks and all(n != picks[0] and n % 10 != picks[0] % 10 and distance(n,picks[0]) >= 3 for n in raw)
    assert len(set(picks)) == len(picks)
    for j,n in enumerate(picks):
        short = pools[j%2][2]
        assert n in short
        prior = picks[:j]
        banned = {p%100 for p in prior[-3:]}
        use = Counter(p%10 for p in prior)
        if prior:
            assert n%10 != prior[-1]%10 and distance(n,prior[-1]) >= 3
        assert n%100 not in banned
        feasible = [m for m in short if m not in prior and m%100 not in banned and
                    (not prior or m%10 != prior[-1]%10 and distance(m,prior[-1]) >= 3)]
        assert use[n%10] == min(use[m%10] for m in feasible)


def prior_controls():
    controls = {}
    with gzip.open(ARCHIVED, "rt") as f:
        for line in f:
            row = json.loads(line)
            seg = row["segment"]
            if row["arm"] != 36 or seg in ("pending", "phone"):
                continue
            if seg == "historical":
                seg = SEGMENTS[3 + TYPES.index(row["type"])]
            key = row["round"], SEGMENTS.index(seg)
            assert key not in controls
            controls[key] = row
    assert len(controls) == 925
    return controls


def check_control(pools,picks,saved):
    if "pools" in saved:
        old_pools = [saved["pools"][t] for t in TYPES if t in saved["pools"]]
        issued = saved["picks"]
    else:
        old_pools = [saved]
        issued = [] if saved["selected"] is None else [saved["selected"]]
    assert picks == list(map(int,issued))
    for (attempts,raw,short), orig in zip(pools,old_pools,strict=True):
        assert attempts == orig["attempts"]
        assert ordered_hash(raw) == orig["raw_hash"]
        assert ordered_hash(short) == orig["short_hash"]


def threshold(row, ordinary):
    if not row:
        return 0
    fifth = ordinary % 100000
    fourth = fifth % 10000
    third = fourth % 1000
    for modulus,ending,depth in ((1000000,ordinary,6),(100000,fifth,5),(10000,fourth,4),
                                 (1000,third,3),(100,third%100,2),(10,third%10,1)):
        if any(n % modulus == ending for n in row):
            return depth
    return 0


def paired(ref, alt):
    gain, loss = len(alt-ref), len(ref-alt)
    n = gain+loss
    p = min(1.,2*sum(comb(n,k) for k in range(min(gain,loss)+1))/2**n)
    return {"gain":gain,"loss":loss,"delta_pp":100*(gain-loss)/185,
            "p_exact":p,"p_bonferroni_200":min(1.,200*p)}


def run(path):
    frozen = HERE / "frozen.bin.gz"
    manifest = json.loads((HERE/"generation.json").read_bytes())
    assert digest(frozen) == manifest["frozen_sha256"]
    assert digest(ARCHIVED) == manifest["previous_frozen_sha256"]
    assert digest(path) == manifest["official_sha256"]
    history = checked_draws(path)
    controls = prior_controls()
    details = defaultdict(lambda: dict(completed=0,raw_complete=0,short_complete=0,
                                      raw=Counter(),short=Counter(),final=Counter(),
                                      exact={s:[] for s in STAGES},bonus={s:[] for s in STAGES}))
    jackpot_events, records = [], 0
    prefix = {int(history[r][1]) for r in range(1,157)}
    with gzip.open(frozen, "rb") as f:
        for r in range(157,342):
            group, n, b = history[r]
            ordinary, bonus = int(n), int(b)
            for seg in (3, 0, 1, 2):
                contexts = (3, 4) if seg == 3 else (seg,)
                cases = []
                for _ in range(101 * len(contexts)):
                    round_no, context, case = struct.unpack(">HBB",f.read(4))
                    assert round_no == r and context in contexts, (r, contexts, round_no, context)
                    cases.append((context,case))
                    pools = []
                    for _ in range(2 if context<3 else 1):
                        attempts, = struct.unpack(">H",f.read(2))
                        pools.append((attempts,unpack_numbers(f),unpack_numbers(f)))
                    picks = unpack_numbers(f)
                    verify(pools,picks,prefix)
                    if case == 0:
                        check_control(pools,picks,controls[(r,context)])
                    key = SEGMENTS[context]
                    raw = [v for _,pool,_ in pools for v in pool]
                    short = [v for _,_,pool in pools for v in pool]
                    raw_best, short_best = threshold(raw,ordinary), threshold(short,ordinary)
                    assert 0 <= len(picks) <= (10 if context<3 else 1)
                    for size in SIZES if context<3 else (1,):
                        d = details[(case,key,size)]
                        d["completed"] += len(picks) >= size
                        d["raw_complete"] += all(len(q[1]) == 250 for q in pools)
                        d["short_complete"] += all(len(q[2]) == 50 for q in pools)
                        selected = picks[:size] if len(picks) >= size else []
                        depth = threshold(selected,ordinary)
                        for stage, best, values in zip(STAGES,(raw_best,short_best,depth),(raw,short,selected)):
                            d[stage].update([best])
                            if best == 6:
                                d["exact"][stage].append(r)
                            if bonus in values:
                                d["bonus"][stage].append(r)
                        if depth == 6 and (size==10 or context>=3):
                            slot=picks.index(ordinary)
                            _,pool,shortlist=pools[slot%2]
                            jackpot_events.append({"case":case,"context":key,"round":r,"group":int(group),
                                                   "number":n,"raw_position":pool.index(ordinary)+1,
                                                   "short_position":shortlist.index(ordinary)+1,"issue_position":slot+1})
                    records += 1
                expected = [(c,i) for i in range(101) for c in contexts]
                assert cases == expected
            prefix.add(ordinary)
        assert f.read(1) == b""
    assert records==925*101
    assert len(details)==808
    old = json.loads((YESTERDAY/"results.json").read_bytes())
    assert old["frozen_sha256"] == manifest["previous_frozen_sha256"]
    for size in SIZES:
        for seg in SEGMENTS[:3]:
            audited = details[(0,seg,size)]["exact"]
            assert audited == old["methods"]["36"][f"{seg}{size}"]["rounds6"]
            assert details[(0,seg,size)]["bonus"] == old["methods"]["36"][f"{seg}{size}"]["rounds_bonus"]
    rows = {}
    comparisons = {}
    for arm in range(101):
        rows[str(arm)] = {f"{seg}{size}":details[(arm,seg,size)] for seg in SEGMENTS
                          for size in (SIZES if seg in SEGMENTS[:3] else (1,))}
        comparisons[str(arm)] = {f"{size}":paired(set(details[(0,"sequence",size)]["exact"]["final"]),
                                                 set(details[(arm,"sequence",size)]["exact"]["final"])) for size in SIZES}
    nominees = {}
    for size in SIZES:
        def order(arm):
            counts = [sum(r<=279 for r in details[(arm,s,size)]["exact"]["final"]) for s in SEGMENTS[:2]]
            return min(counts),sum(counts),-arm
        best = max(range(1,101), key=order)
        nominees[str(size)] = best if order(best)[0]>=1 else None
    summary = {"cases":100,"historical_contexts":925,"records":records,
               "verified_case36_contexts":len(controls),"results":rows,"events":jackpot_events,
               "nominees":nominees,"vs_36_seed1":comparisons,"frozen_sha256":manifest["frozen_sha256"]}
    with (HERE/"results.json").open("x") as f:
        json.dump(summary,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    render(summary,old)


def render(report, old):
    plan = json.loads((HERE/"plan.json").read_bytes())
    html = ["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>연금복권 100개 생성 실험</title>
<style>body{font:16px system-ui,sans-serif;color:#17302e;background:#f3f7f6;max-width:1160px;margin:36px auto;padding:0 20px}h1{font-size:30px}h2{margin-top:36px}table{border-collapse:collapse;width:100%;background:#fff}th,td{padding:8px 11px;text-align:left;border-bottom:1px solid #d6dfdd}th{background:#e5efec}td:last-child{white-space:nowrap}small,p{line-height:1.58}a{color:#155f53}summary{cursor:pointer}</style>
<h1>연금복권 생성 방식 100개 비교</h1><p>157~341회 · 공통 시드 3개 · 두 유형의 단독 370건 · 250개 → 50개 → 최종 5개 및 10개</p>
<p>일반 1등의 조와 여섯 자리가 일치해야 1등입니다. 아래 결과는 모든 조 공통 여섯 자리 추천의 과거 재생입니다. 같은 회차의 여러 시드는 반복 재생입니다.</p>"""]
    html.append("<p>157~279회에서 시드 1·2 모두 최종 여섯 자리가 일치한 후보는 "
                + "/".join(f"{k}개 발급 {v if v else '없음'}" for k,v in report["nominees"].items())+"</p>")
    def counts(d,c): return " → ".join(str(len(d[c][s])) for s in STAGES)
    def row(label, cells): return "<tr><td>"+escape(label)+"</td>"+"".join(f"<td>{escape(str(c))}</td>" for c in cells)+"</tr>"
    html.append("<h2>최종 일반 여섯 자리 일치</h2><table><thead><tr><th>방식</th><th>회차</th><th>시드·조건</th><th>여섯 자리</th><th>원본 순번</th><th>압축 순번</th><th>발급 순번</th></tr></thead><tbody>")
    for e in report["events"]:
        label = "어제 36번" if e["case"] == 0 else f"오늘 {e['case']}번"
        html.append(row(label,[e["round"],e["context"],f"{e['group']}조 {e['number']}",e["raw_position"],e["short_position"],e["issue_position"]]))
    html.append("</tbody></table>")
    html.append("<h2>전체 케이스</h2><p>각 칸은 일반 여섯 자리의 원본 → 압축 → 최종 적중 회차 수입니다. 두 유형 단독은 각각 185건입니다.</p>")
    html.append("<table><thead><tr><th>케이스</th><th>원본과 선택 규칙</th>" +
                "".join(f"<th>{name}</th>" for name in ("시드 1 · 10개","시드 2 · 10개","시드 3 · 10개","출현형 단독","혼합형 단독")) +
                "</tr></thead><tbody>")
    keys = [s+"10" for s in SEGMENTS[:3]] + [s+"1" for s in SEGMENTS[3:]]
    uniform = old["methods"]["-999"]
    html.append(row("어제 자유 균등",["기본 번호 제약을 적용하지 않은 균등 대조군",
                    *[counts(uniform[s],"rounds6") for s in keys[:3]],"—","—"]))
    for i in range(101):
        label = str(i) if i else "어제 36번"
        desc = (plan["raw"][(i-1)//10]+" / "+plan["downstream"][(i-1)%10] if i else
                "기존 통계와 여섯 자리 균등 교대 / 50개 균등 압축 및 적격 번호 균등 발급")
        values = report["results"][str(i)]
        html.append(row(label,[desc,*[counts(values[k],"exact") for k in keys]]))
    html.append("</tbody></table><p>상세 회차, 보너스, 끝자리 일치 및 5개 발급 자료는 <a href='results.json'>전체 결과 JSON</a>에 있습니다.</p></html>")
    with (HERE/"comparison.html").open("x") as f:
        f.write("\n".join(html))


if __name__ == "__main__":
    run(HERE/"official-draws.json")
