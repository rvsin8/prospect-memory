"""Check upstream integrity, redo exact pairings, save compact outputs and chart.

Run with Python 3.10+ after the original verify.py and compare.py commands.
Uses the standard library only.
"""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
SRC = REPO / "search-audit"
OUT = ROOT / "evidence"

if not __debug__:
    sys.exit("Run without -O. This audit needs assertions.")
for line in (OUT / "upstream-blobs.txt").read_text().splitlines():
    expected, name = line.split("  ")
    data = (REPO / name).read_bytes()
    assert hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == expected, name
print("All four unmodified source files match their upstream Git blob IDs.")
sys.path.insert(0, str(SRC))
from compare import Problem, ROWS, P, S

runs = json.loads((SRC / "results.json").read_text())
reference = json.loads((OUT / "results.json").read_text())
assert set(map(int, runs)) == set(P["caps"]) == {64, 256, 1024}
split = defaultdict(list)
tuning = set()
for row in ROWS:
    name = row["map"]
    if int(name.split("-")[-1]) < 3:
        tuning.add(name)
        continue
    split[name].append(row)
assert len(tuning) == len(split) == 27 and tuning.isdisjoint(split)
assert len(ROWS) == 162
assert all(sorted(len(r["decoy_group_indices"]) for r in rows) == [0, 2, 6]
           for rows in split.values())

pairs, summary = [], []
for cap in P["caps"]:
    run = runs[str(cap)]
    frozen = reference[str(cap)]
    assert set(run["maps_raw"]) == set(frozen["maps_raw"]) == set(split)
    assert run["maps"] == 27 and run["variants"] == 81
    assert set(map(int, run["tune"])) == set(P["beam_widths"])
    winner = max(run["tune"], key=lambda w: (run["tune"][w][0], -run["tune"][w][1], -int(w)))
    width = int(winner)
    assert width == run["width"] == frozen["width"]
    assert run["tune"] == frozen["tune"]
    group_scores, beam_scores, ng, nb = [], [], [], []
    count = Counter()
    for name, rows in sorted(split.items()):
        for row, logged, original in zip(rows, run["maps_raw"][name],
                                          frozen["maps_raw"][name], strict=True):
            g, b = Problem(row), Problem(row)
            gv, bv = g.group(cap) / S, b.beam(width, cap) / S
            gc, bc = len(g.cache), len(b.cache)
            assert 1 <= gc <= cap and 1 <= bc <= cap
            for record in (logged, original):
                assert [float(gv), gc, float(bv), bc] == [record[i] for i in (0, 1, 3, 4)]
            result = "tie" if gv == bv else "group" if gv > bv else "beam"
            count[result] += 1
            group_scores.append(gv)
            beam_scores.append(bv)
            ng.append(gc)
            nb.append(bc)
            pairs.append(dict(cap=cap, beam_width=width, map=name,
                              decoys=len(row["decoy_group_indices"]),
                              group_exact=str(gv), beam_exact=str(bv),
                              group_evaluations=gc, beam_evaluations=bc, result=result))
    assert count.total() == 81 and count["tie"] == run["beam_exact_ties"]
    assert abs(float(mean(group_scores)) - run["macro_reward"]) < 1e-13
    assert abs(float(mean(beam_scores)) - run["beam_reward"]) < 1e-13
    assert mean(ng) == run["macro_evals"] and mean(nb) == run["beam_evals"]
    summary.append(dict(cap=cap, beam_width=width, ties=count["tie"],
                        group_wins=count["group"], beam_wins=count["beam"],
                        group_mean=float(mean(group_scores)), beam_mean=float(mean(beam_scores)),
                        group_evals=mean(ng), beam_evals=mean(nb)))
    print(f'Cap {cap:,}, width {width}: {count["tie"]} exact ties, '
          f'{count["group"]} group wins, {count["beam"]} beam wins.')
assert len(pairs) == 243 and [r["ties"] for r in summary] == [21, 75, 81]
for file, records in [("paired-results.csv", pairs), ("summary.csv", summary)]:
    with (OUT / file).open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)

# Check every value embedded in the offline interactive report.
page = (ROOT / "index.html").read_text(encoding="utf-8")
packed = page.split("const pairs=", 1)[1].split(";", 1)[0]
by_case, totals = map(json.loads, packed.split(",summary=", 1))
assert totals == summary and len(by_case) == 81
displayed = {}
for name, decoys, scores in by_case:
    for cap, record in zip(P["caps"], scores, strict=True):
        displayed[cap, name, decoys] = record
assert len(displayed) == 243
for row in pairs:
    assert displayed[row["cap"], row["map"], row["decoys"]] == [
        row["group_exact"], row["beam_exact"], row["group_evaluations"],
        row["beam_evaluations"], row["result"]]
print("The interactive report matches all 243 pairings and three summaries.")

from chart import render
(ROOT / "ties.svg").write_text(render(summary), encoding="utf-8")
print("All 243 paired scores and counts match the saved run. Timing is excluded.")
