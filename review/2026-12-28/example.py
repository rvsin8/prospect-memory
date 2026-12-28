"""A single synthetic check map at all three pre-specified caps. Python 3.10+."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "search-audit"))
from compare import Problem, ROWS, S

case, = (r for r in ROWS if r["map"] == "4-low-3" and r["decoy_group_indices"] == [1, 5])
print("Map 4-low-3  |  two decoys (indices 1 and 5)")
print("   Cap   Method    Score          Value     Subsets   First best fact set")
# Widths are from the tuning split, never chosen for this individual case.
for cap, width in [(64, 1), (256, 1), (1024, 4)]:
    for method in ("group", "beam"):
        problem = Problem(case)
        value = (problem.group(cap) if method == "group"
                 else problem.beam(width, cap))
        mask = next(a for a, v in problem.cache.items() if v == value)
        checks = [i for i in range(64) if mask >> i & 1]
        reward = value / S
        print(f"{cap:6,}   {method:6}   {str(reward):>8}     {float(reward):.6f}"
              f"     {len(problem.cache):>5}     {checks}")
