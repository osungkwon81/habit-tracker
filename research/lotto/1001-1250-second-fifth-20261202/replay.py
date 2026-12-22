"""Compare replacement pools with yesterday's applied algorithm under identical draws and seeds."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from collections import Counter
import hashlib
import json
import runpy
import statistics
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "1001-1250-reverse-fifth-20261201"
REFERENCE = PREVIOUS / "run-20261201T142143Z-045217db"
old = runpy.run_path(str(PREVIOUS / "replay.py"))
base, engine, salts = (old[k] for k in ("base", "engine", "salts"))
start, send = (old["original"]["bridge"][k] for k in ("start", "send"))
sha, save, read = (old[k] for k in ("sha", "save", "read"))
mask = old["previous"]["mask"]
stats = runpy.run_path(str(PREVIOUS / "analyze.py"))
focus_labels = ("기존 핵심15", "최근52회 조합", "최근312회 조합", "52·312회 빈도차", "기존 핵심 5개와 비핵심 10개")
keep_rates = (25, 50, 75, 90)
goals = ("정확구간·최대 두 그룹", "정확구간·최소 비중 5~10%", "400개 이상·최소 비중 15%",
         "200개 미만 억제·최소 비중 20%", "기존 원본 1등 가정 혼합·최소 비중 25~30%")
cases = [(f, p, g) for f in focus_labels for p in keep_rates for g in goals]


def as_mask(indices):
    return sum(1 << b for b in indices)


def joint(rows):
    counts = [0] * len(rows)
    remaining = set(range(45))
    for _ in range(15):
        def value(b):
            selected = [counts[i] for i, r in enumerate(rows) if r >> b & 1]
            return sum(h*(h-1)//2 for h in selected), sum(selected), len(selected), -b
        b = max(remaining, key=value)
        remaining.remove(b)
        for i, r in enumerate(rows):
            counts[i] += r >> b & 1
    focus = as_mask(set(range(45)) - remaining)
    swaps = []
    for a in range(45):
        if focus >> a & 1:
            for b in range(45):
                if not (focus >> b & 1):
                    gain = sum((hits == 3 and r >> b & 1 and not (r >> a & 1)) -
                               (hits == 4 and r >> a & 1 and not (r >> b & 1)) for r, hits in zip(rows, counts))
                    swaps.append((gain, -a, -b))
    gain, a, b = max(swaps)
    return focus ^ (1 << -a) ^ (1 << -b) if gain > 0 else focus


def get_inputs():
    refs, manifest = base["get_inputs"]()
    all_main = [mask(row[:6]) for row in engine["load_draws"]()]
    for ref in refs:
        draw = ref["draw"]
        rolling = all_main[draw-313:draw-1]
        assert rolling[-156:] == ref["history"]
        short = rolling[-52:]
        prior_focus = ref["focusMask"]
        recent = [sum(r >> b & 1 for r in short) for b in range(45)]
        long = [sum(r >> b & 1 for r in rolling) for b in range(45)]
        rising = sorted(range(45), key=lambda b: (6*recent[b]-long[b], long[b], -b), reverse=True)
        inner = sorted((b for b in range(45) if prior_focus >> b & 1), key=lambda b: (-recent[b], -long[b], b))
        outer = [b for b in rising if not (prior_focus >> b & 1)]
        panels = [prior_focus, joint(short), joint(rolling), as_mask(rising[:15])]
        for end in range(9, len(outer)):
            panel = as_mask(inner[:5] + outer[:9] + [outer[end]])
            if panel not in panels:
                break
        ref["focuses"] = panels + [panel]
        assert len(set(ref["focuses"])) == 5
        ref["recent"] = short
    return refs, manifest


def run_seed(rep, binary, output, refs):
    audited = set()
    filename = output / f"seed-{rep}.jsonl"
    with ExitStack() as stack:
        proc = start(stack, [binary])
        prior = stack.enter_context((REFERENCE / f"seed-{rep}.jsonl").open())
        logfile = stack.enter_context(filename.open("x"))
        for ref, prior_line in zip(refs, prior, strict=True):
            draw = ref["draw"]
            seed = (0x541936faa08b + draw * 1000003) ^ salts[rep]
            send(proc, " ".join(map(str, (draw, rep, seed, *ref["focuses"], *ref["recent"]))) + "\n")
            assert proc.stdout.readline().split() == ["READY", str(draw), str(rep)]
            old_row = json.loads(prior_line)
            orig = old_row["sources"]["hedge"]
            yesterday = orig["cases"]["40_fair"]
            assert old_row["draw"] == draw and old_row["rep"] == rep and old_row["historyThrough"] == draw-1
            assert proc.stdout.readline().strip() == orig["parentHash"]
            assert proc.stdout.readline().strip() == yesterday["hash"]
            frozen = [proc.stdout.readline().split() for _ in cases]
            assert all(len(p) == 9 and len(p[0]) == 64 for p in frozen)
            assert len({p[0] for p in frozen}) == 100
            # The target's winning numbers are provided only after all 100 pool commitments.
            winning = ref["winning"]
            main, bonus = mask(winning[:6]), mask(winning[6:])
            send(proc, f"{draw} {main} {bonus}\n")
            assert base["line"](proc, 6) == orig["parent"]
            assert base["line"](proc, 6) == yesterday["counts"]
            results = []
            for i, case in enumerate(cases):
                h, overlap, *mix = frozen[i]
                counts = base["line"](proc, 6)
                assert sum(counts) == 12000 and counts[1] <= 1
                keep_size = case[1] * 120
                assert keep_size <= int(overlap) <= 12000
                proportions = list(map(int, mix))
                assert sum(proportions) == 20
                if draw-1001 == (37*i+17+rep*23) % 250:
                    pool = base["line"](proc, 12000)
                    assert len(set(pool)) == 12000 and all(m.bit_count() == 6 and m.bit_length() <= 45 for m in pool)
                    assert base["pool_hash"](pool) == h and engine["grade"](pool, winning) == counts
                    focus = ref["focuses"][i//20]
                    actual = Counter((m & focus).bit_count() for m in pool[keep_size:])
                    expected = {k: w*(12000-keep_size)//20 for k, w in enumerate(proportions) if w}
                    assert actual == expected
                    audited.add(i)
                results.append({"counts":counts, "hash":h, "overlap":int(overlap), "mix":proportions})
            logfile.write(json.dumps({"draw":draw,"historyThrough":draw-1,"rep":rep,"focuses":ref["focuses"],
                "original":orig["parent"],"baseline":yesterday["counts"],"cases":results}, separators=(",",":"))+"\n")
            logfile.flush()
            if rep == 0 and draw % 25 == 0:
                print(f"기준 시드 {draw}회차까지 채점", flush=True)
        proc.stdin.close()
        assert proc.wait() == 0 and len(audited) == 100
    return filename


def summarize(rows):
    def counts(f):
        return [[f(g[seed]) for g in rows] for seed in range(3)]
    baseline = counts(lambda r:r["baseline"])
    original = counts(lambda r:r["original"])
    def metrics(series):
        out = stats["metrics"]([[v[5] for v in s] for s in series], [[v[1] for v in s] for s in series])
        out["joint400plus"] = [sum(v[1] and v[5]>=400 for v in s) for s in series]
        return out
    def diff(a,b,low,high):
        return [sum(low<=a[s][t][5]<=high for s in range(3))-sum(low<=b[s][t][5]<=high for s in range(3)) for t in range(250)]
    records=[]
    for i,(focus,rate,goal) in enumerate(cases):
        series=counts(lambda r:r["cases"][i]["counts"])
        m=metrics(series)
        d=diff(series,baseline,400,500)
        above=diff(series,baseline,400,12000)
        notices=[]
        for seed, games in enumerate(series):
            for t,v in enumerate(games):
                b,o=baseline[seed][t],original[seed][t]
                if v[1] or b[1]:
                    notices.append({"draw":t+1001,"seed":seed,"oldFirst":b[1],"originalFirst":o[1],"first":v[1],"oldFifth":b[5],"fifth":v[5]})
        m.update(id=i+1, focus=focus, retainedPct=rate, goal=goal, bandGain=sum(d), gain400plus=sum(above),
            bandGainFirst125=sum(d[:125]), bandGainLast125=sum(d[125:]), gain400plusFirst125=sum(above[:125]),
            gain400plusLast125=sum(above[125:]), pairedBand=stats["paired_band"](d,100),
            keptBaseline=sum(e["first"]*e["oldFirst"] for e in notices),
            keptOriginal=sum(e["first"]*e["originalFirst"] for e in notices),
            newFirst=sum(e["first"] and not e["oldFirst"] for e in notices), events=notices)
        records.append(m)
    return {"original":metrics(original),"baseline":metrics(baseline),"cases":records,
            "baselineJackpots":[{"draw":t+1001, "seed":s,"fifth":v[5],"originalFirst":original[s][t][1]}
                for s,games in enumerate(baseline) for t,v in enumerate(games) if v[1]],
            "uniquePoolsPerDrawSeed":{"min":min(u:= [len({c["hash"] for c in r["cases"]}) for g in rows for r in g]),
                                      "mean":statistics.mean(u),"max":max(u)},
            "bestBand":max(sum(m["fifth400to500"]) for m in records),
            "best400plus":max(sum(m["fifth400plus"]) for m in records)}


def write_report(out, summary):
    names = ["정확 목표 최다", "400개 이상 최다", "기존 1등 보존 우선", "1등과 400개 이상 동시 최다", "200개 미만 최소"]
    ranks = [lambda m: (sum(m["fifth400to500"]),m["keptBaseline"]),
             lambda m: (sum(m["fifth400plus"]), m["keptBaseline"]),
             lambda m: (m["keptBaseline"], sum(m["fifth400plus"]), sum(m["fifth400to500"])),
             lambda m: (sum(m["joint400plus"]),m["keptBaseline"],sum(m["fifth400plus"])),
             lambda m: (-sum(m["below200"]),m["keptBaseline"])]
    lines=["기존 로또 원본을 바탕으로 새 100개 사례 비교",
        "1001~1250회, 각 T회는 T-1회까지 자료만 사용. 3개 시드에서 각 12,000개의 서로 다른 조합을 채점.",
        "모든 배열은 기준 시드, 추가 시드 A, 추가 시드 B 순서. 3시드는 같은 추첨 250회를 반복한 것.",
        "이미 실험에 사용했던 구간. 1등을 유지한 사례와 집계는 과거 결과이며 최종 10게임의 결과는 아님.",
        "400개 이상, 400~500개(양 끝 포함), 200개 미만은 5등(본번호 정확히 3개) 게임 수의 회차별 조건.",
        "", "비교 기준",str(summary["baseline"]), str(summary["baselineJackpots"]),""]
    def render(m):
        avg=" / ".join(f"{v:.1f}" for v in m["meanFifth"])
        return (f'{m["id"]:03d} | {m["focus"]} | {m["retainedPct"]}% | {m["goal"]} | '
            f'400~500 {m["fifth400to500"]} | 400이상 {m["fifth400plus"]} | 200미만 {m["below200"]} | 평균 {avg} | '
            f'기존 1등 보존 {m["keptBaseline"]} | 새 1등 {m["newFirst"]} | 동시 400+ {m["joint400plus"]}')
    for n,key in zip(names,ranks,strict=True):
        lines.extend([n,*map(render,sorted(summary["cases"],key=key,reverse=True)[:3]),""])
    lines+=["전체 100개 케이스", *map(render,summary["cases"])]
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def main(out, tmp):
    print(out, flush=True)
    previous = read(REFERENCE/"summary.json")
    assert previous["status"] == "complete"
    assert [sha(REFERENCE/f"seed-{s}.jsonl") for s in range(3)] == previous["seedLogHashes"]
    refs, manifest = get_inputs()
    with zipfile.ZipFile(REFERENCE/"source.zip") as z:
        for name in ("sources.hpp","bands.hpp"):
            (tmp/name).write_bytes(z.read(name))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for f in (ROOT/"driver.cpp",ROOT/"replay.py",tmp/"sources.hpp",tmp/"bands.hpp",PREVIOUS/"analyze.py"):
            z.write(f,f.name)
    save(out/"plan.json",{"history":"1001..1250, strict T-1 cut-off; previously examined",
        "reference":"yesterday hedge/40_fair, reconstructed and matched by hash and rank counts on all three seeds",
        "cases":[dict(id=i+1,focus=f,retainedPct=r,goal=g) for i,(f,r,g) in enumerate(cases)],
        "construction":"One common nested outcome-blind permutation of today's reference. Fit exact expected fifth counts from combinatorial hypergeometric strata, donor mixes in 5% increments, then sample distinct sets. Disjoint feasible mix families and distinct focus panels; assert 100 distinct pool hashes each round/seed.",
        "metrics":"Report held prior jackpots, exact 400..500 (primary for historical comparison), >=400, <200, means and jackpots with >=400 or exact 400..500 on the same pool. Conditional calibration weights winning strata under a hypothetical jackpot in the reference, with fair and recent shrinkage.",
        "seeds":salts,"inputSha256":manifest["inputSha256"],"referenceSha256":sha(REFERENCE/"summary.json"),
        "referenceLogs":previous["seedLogHashes"],"binarySha256":sha(binary),"sourceSha256":sha(out/"source.zip")})
    with ProcessPoolExecutor(max_workers=3) as workers:
        jobs=[workers.submit(run_seed,s,binary,out,refs) for s in range(3)]
        logs=[job.result() for job in jobs]
    with ExitStack() as stack:
        files=[stack.enter_context(p.open()) for p in logs]
        rows=[[json.loads(line) for line in rr] for rr in zip(*files,strict=True)]
    assert len(rows)==250 and all([r["draw"] for r in g]==[i]*3 for i,g in enumerate(rows,1001))
    summary=summarize(rows)
    summary.update(status="complete", rawCases=100, distinctDraws=250, seedCount=3,
        independentlyCheckedFullPools=300, variantTicketsGraded=900000000, seedLogHashes=[sha(p) for p in logs])
    y=previous["cells"]["hedge"]["40_fair"]
    for k in ("fifth400to500","fifth400plus","below200","jackpot","jointBand"):
        assert y[k]==summary["baseline"][k], (k, y[k], summary["baseline"][k])
    save(out/"summary.json",summary)
    write_report(out,summary)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    with tempfile.TemporaryDirectory(prefix="lotto-second-") as temp:
        try:
            main(out,Path(temp))
        except BaseException as error:
            save(out/"failure.json",{"status":"incomplete","error":repr(error)})
            raise
