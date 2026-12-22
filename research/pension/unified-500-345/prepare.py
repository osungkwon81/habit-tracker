"""Cross-check the Android reference port against nine previously frozen panels."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import time

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
REVIEW = PARENT / "55837-swap-review-345"
sys.path.insert(0, str(REVIEW))
import review


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare():
    start = time.monotonic()
    old, frozen, draws, numbers = review.PREVIOUS.core.load_inputs()
    assert set(draws) == set(range(1, 346))
    assert all(1 <= int(g) <= 5 and len(n) == 6 and n.isdigit() for g, n, _ in draws.values())
    stage = PARENT / "55837-raw-short-345"
    inputs = json.loads((stage / "generation.json").read_text())
    history = "round\tgroup\tnumber\n" + "".join(
        f"{r}\t{g}\t{n}\n" for r, (g, n, _) in sorted(draws.items()))
    assert hashlib.sha256(history.encode()).hexdigest() == inputs["history_sha256"]
    with (HERE / "history.txt").open("x") as out:
        out.write(history)
    later = json.loads((REVIEW / "holdout.json").read_text())
    extra = REVIEW / "holdout-frozen.bin.gz"
    assert digest(extra) == later["held_archive_sha256"]
    assert digest(frozen) == inputs["frozen_sha256"]
    rule = later["results"]["복수 당첨 상위"]["rule"]
    latest = json.loads((review.SWAP / "summary.json").read_text())["best"]["top"]["config"]
    pair = json.loads((review.PAIR / "search-results.json").read_text())["selected"]["most_multiple"]["summary"]["rule"]
    incumbent = review.PREVIOUS.search.Strategy(**pair)
    original = (review.PREVIOUS.search.HistoryBoard(r, s, rows[0], numbers[r-1])
                for r, s, rows in review.REF.read_boards(frozen, numbers))
    panels = [original, review.PREVIOUS.extra.read_extra(extra, later["offsets"], numbers)]
    audit = []
    for index, panel in enumerate(panels):
        raw_hash = hashlib.sha256()
        issue_hash = hashlib.sha256()
        metrics = [0] * 6
        count = 0
        for context in panel:
            board = review.Board(context, incumbent, tuple(latest), numbers[:context.round-1], context.seed_index)
            path, outcome = board.choose(tuple(rule))
            for a, b in zip(board.board.raw, board.board.short, strict=True):
                raw_hash.update(struct.pack(">300I", *a, *b))
            issue_hash.update(struct.pack(">4I", *path))
            for j, value in enumerate(outcome):
                metrics[j] += value
            count += 1
        expected = later["results"]["복수 당첨 상위"]["held" if index else "discovery"]
        if not index:
            expected = expected[0]
        assert count == expected["contexts"] and dict(zip(review.METRICS, metrics)) == expected["scores"]
        audit.append(dict(contexts=count, rawAndShort=raw_hash.hexdigest(), issued=issue_hash.hexdigest(),
                          scores=expected["scores"], offsets=later["offsets"] if index else review.REF.OFFSET))
    source = PARENT.parent.parent / "app/src/main/java/com/habittracker"
    records = [REVIEW/"holdout.json", REVIEW/"review.py", review.SWAP/"run.py",
               review.PAIR/"search.py", stage/"generation.json", stage/"plan.json",
               source/"ui/lotto/PensionLotteryGeneratorViewModel.kt",source/"data/lotto/LotteryCandidateArchive.kt"]
    with (HERE / "reference.json").open("x") as out:
        json.dump(dict(panels=audit, baseRule=pair, priorRule=latest, rule=rule, history=digest(HERE/"history.txt"),
                       hashes={str(p.relative_to(PARENT.parent.parent)):digest(p) for p in records},
                       elapsed=time.monotonic()-start), out, ensure_ascii=False, indent=2)
    print(audit, pair, latest, rule, flush=True)


if __name__ == "__main__":
    prepare()
