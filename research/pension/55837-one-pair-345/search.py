"""Explore one-pair issuance rules for a bounded amount of local compute."""
from collections import Counter
from dataclasses import dataclass
import hashlib
from itertools import product
import json
import random
from time import monotonic

from core import HERE, REF, UNCAPPED, digest, load_inputs

GATES=("always","same_type","other_type","last_50","last_20","long_wait","recent_common",
       "recent_rare","two_options","three_options","strong_suffix","low_overlap")
MULTIPLIERS=(20,35,50,65,80,90,100,115,130,150,175,220)
MASKS=((2,),(3,),(4,),(2,3),(2,4),(3,4),(2,3,4))
INSIDE=("baseline",*REF.METHODS)


@dataclass(frozen=True)
class Strategy:
    slots: tuple
    multiplier: int
    gate: str
    inside: str

    def report(self):
        return dict(slots=self.slots,multiplier=self.multiplier,gate=self.gate,inside=self.inside)


class HistoryBoard:
    def __init__(self,r,s,board,winner):
        self.round=r
        self.seed_index=s
        self.board=board
        self.winner=winner
        self.cache={}
        short=board.signals.short
        self.frequency=tuple(sum(short[n] for n in range(d,100,10)) for d in range(10))

    def weighted_options(self,path):
        old=self.cache.get(tuple(path))
        if old is not None:
            return old
        last=REF.digits(path[-1])
        suffixes={n%100 for n in path}
        options={}
        for value in self.board.short[len(path)%2]:
            if value%100 in suffixes:
                continue
            if sum(a!=b for a,b in zip(REF.digits(value),last))<3:
                continue
            options.setdefault(value%10,[]).append(value)
        result=tuple(sorted(options.items()))
        if len(self.cache)<160:
            self.cache[tuple(path)]=result
        return result

    def allow(self,gate,digit,path,choices,draw_seed):
        if gate=="always": return True
        if gate=="same_type": return any(i%2==len(path)%2 and n%10==digit for i,n in enumerate(path))
        if gate=="other_type": return any(i%2!=len(path)%2 and n%10==digit for i,n in enumerate(path))
        if gate=="last_50": return ((draw_seed^0x4A7815)//17)%100<50
        if gate=="last_20": return ((draw_seed^0x4A7815)//17)%100<20
        if gate=="long_wait": return self.board.signals.last[digit]>=27
        if gate=="recent_common": return self.frequency[digit]>=3
        if gate=="recent_rare": return self.frequency[digit]<=2
        if gate=="two_options": return len({n%100 for n in choices})>=2
        if gate=="three_options": return len({n%100 for n in choices})>=3
        if gate=="strong_suffix": return max(self.board.signals.middle[n%100] for n in choices)>=2
        if gate=="low_overlap": return any(n//10%10 not in {v//10%10 for v in path} for n in choices)
        raise ValueError(gate)

    def issue(self,rule):
        path=[self.board.reference[0]]
        ends=[path[0]%10]
        for slot in range(2,5):
            seed=self.board.seed+16+slot
            options=self.weighted_options(path)
            can_pair=slot in rule.slots and len(set(ends))==len(ends)
            candidates,weights=[],[]
            for digit,values in options:
                weight=self.board.signals.last[digit]
                if digit in ends:
                    if not can_pair or not self.allow(rule.gate,digit,path,values,seed):
                        continue
                    weight=max(1,(weight*rule.multiplier+50)//100)
                candidates.append((digit,values))
                weights.append(weight)
            if not candidates:
                return tuple(path)
            rng=REF.JavaRandom(seed^REF.SALT)
            digit,choices=REF.choose(candidates,weights,rng)
            method=rule.inside if can_pair else "baseline"
            n=self.board.within(method,choices,path,(slot-1)%2,rng)
            path.append(n)
            ends.append(digit)
        return tuple(path)


def classify(numbers,winner):
    endings=[n%10 for n in numbers]
    assert len(set(n%100 for n in numbers))==4
    assert len(set(endings))>=3 and max(Counter(endings).values())<=2
    last=sum(n%10==winner%10 for n in numbers)
    sixth=sum(n%100==winner%100 for n in numbers)
    return (last>=2,last-sixth,sixth,int(winner in numbers),last>0,len(set(endings))==3)


def add(tallies,values):
    for i,count in enumerate(values):
        tallies[i]+=count


def pack(values,complete):
    keys=("multi","seventh","sixth","exact","any","pairs")
    return dict(zip(keys,values,strict=True),complete=complete)


def evaluate(rule,contexts):
    totals=[0]*6
    early=[0]*6
    latest=[0]*6
    full=0
    raw=bytearray()
    for case in contexts:
        issued=case.issue(rule)
        for n in issued:
            raw.extend(n.to_bytes(3,"big"))
        raw.extend(b"\xff\xff\xff"*(4-len(issued)))
        if len(issued)!=4:
            continue
        full+=1
        values=classify(issued,case.winner)
        add(totals,values)
        if case.round<=279:
            add(early,values)
        if case.round==345:
            add(latest,values)
    late=[a-b for a,b in zip(totals,early,strict=True)]
    return dict(rule=rule.report(),all=pack(totals,full),early=pack(early,369),late=pack(late,198),
                latest=pack(latest,3),fingerprint=hashlib.sha256(raw).hexdigest())


def current_metrics(old):
    return [pack([sum(row["hits"]["any_prize"]>=2 for row in these),
                  *[sum(row["hits"][k] for row in these) for k in ("seventh","sixth","exact")],
                  sum(row["hits"]["any_prize"]>0 for row in these),0],len(these))
            for these in (old,[row for row in old if row["round"]<=279],[row for row in old if row["round"]>=280])]


def verify_representatives(result,contexts):
    rule=Strategy(**result["rule"])
    rows=[]
    for case in contexts:
        issued=case.issue(rule)
        row=dict(round=case.round,seed=case.seed_index,ends=[n%10 for n in issued],hits=UNCAPPED.grades(issued,case.winner),
                 jackpot=REF.exact_trace(case.board,case.round,case.seed_index,issued,case.winner))
        rows.append(row)
    actual=UNCAPPED.summarize(rows)
    assert actual["multi_conditions"]==result["all"]["multi"]
    assert actual["hit_sets"]["sixth"]==result["all"]["sixth"]
    assert actual["hit_sets"]["exact"]==result["all"]["exact"]
    return actual


def configured():
    baseline=[Strategy(slots,multiplier,gate,"baseline") for slots,multiplier,gate in product(MASKS,MULTIPLIERS,GATES)]
    rest=[Strategy(*case) for case in product(MASKS,MULTIPLIERS,GATES,INSIDE[1:])]
    rng=random.Random(345558371)
    rng.shuffle(baseline)
    rng.shuffle(rest)
    # Mix approaches in each batch, so a time limit does not only compare one kind of candidate.
    for i,candidate in enumerate(rest):
        if i<len(baseline)*6 and i%6==0:
            yield baseline[i//6]
        yield candidate


def run():
    original,path,history,nums=load_inputs()
    core=json.loads((HERE/"core-results.json").read_bytes())
    assert not core["sufficient"]
    assert core["frozen_sha256"]==digest(path)
    plan=json.loads((HERE/"search-plan.json").read_bytes())
    contexts=[HistoryBoard(r,s,boards[0],int(history[r][1])) for r,s,boards in REF.read_boards(path,nums)]
    baseline,baseline_early,baseline_late=current_metrics(original["results"]["55837 기준"]["rows"])
    assert len(contexts)==baseline["complete"]==567
    start=monotonic()
    deadline=start+plan["budgetSeconds"]
    completed=[]
    fingerprints={}
    gates=Counter()
    budget_reached=False
    for rule in configured():
        if monotonic()>=deadline:
            budget_reached=True
            break
        row=evaluate(rule,contexts)
        completed.append(row)
        gates[rule.gate]+=1
        fingerprints.setdefault(row["fingerprint"],row)
        if len(completed)%250==0:
            print(f"{monotonic()-start:.0f}초 · {len(completed)}개 설정 · {len(fingerprints)}개 발급 결과",flush=True)
    search_seconds=monotonic()-start
    eligible=[row for row in fingerprints.values() if row["all"]["complete"]==567]
    qualified=[row for row in eligible if row["all"]["multi"]>0 and row["all"]["sixth"]>=baseline["sixth"] and row["all"]["exact"]>=baseline["exact"]]
    early_qualified=[row for row in eligible if row["early"]["multi"]>0 and row["early"]["sixth"]>=baseline_early["sixth"]]
    def comparison(row,period,fields):
        return tuple(row[period][k] for k in fields)
    selected=dict(
        most_multiple=max(qualified,key=lambda x:comparison(x,"all",("multi","sixth","any","seventh")),default=None),
        broad_coverage=max(qualified,key=lambda x:comparison(x,"all",("any","sixth","multi","seventh")),default=None),
        most_sixth=max(qualified,key=lambda x:comparison(x,"all",("sixth","multi","any","seventh")),default=None),
        early_choice=max(early_qualified,key=lambda x:comparison(x,"early",("multi","sixth","any","seventh")),default=None),
    )
    details={key:dict(summary=case,verified=verify_representatives(case,contexts)) for key,case in selected.items() if case is not None}
    output=dict(elapsed_seconds=search_seconds,deadline_reached=budget_reached,tested=len(completed),
                distinct=len(fingerprints),complete=len(eligible),qualified=len(qualified),baseline=baseline,
                baseline_early=baseline_early,baseline_late=baseline_late,gate_counts=gates,
                selected=details,cases=completed,source_sha256=digest(HERE/"search.py"),
                plan_sha256=digest(HERE/"search-plan.json"),frozen_sha256=digest(path))
    with (HERE/"search-results.json").open("x") as f:
        json.dump(output,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    print("완료",round(search_seconds,1),len(completed),len(fingerprints),"조건 충족",len(qualified),flush=True)
    for key,case in details.items():
        print(key,case["summary"]["rule"],case["summary"]["all"],case["summary"]["late"],case["verified"]["jackpot"],flush=True)


if __name__=="__main__":
    run()
