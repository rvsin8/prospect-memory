"""Reconstruct the frozen decision from raw outcomes without importing the study."""
import hashlib
import json
import math
from collections import Counter, defaultdict
from fractions import Fraction
from random import Random
from statistics import mean

FILES = {"episodes.csv", "maps.json", "summary.json"}


def verify_receipts(folder):
    seen = set()
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        if name not in FILES or name in seen:
            raise ValueError("Invalid or repeated manifest entry")
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Digest mismatch for {name}")
        seen.add(name)
    if seen != FILES:
        raise ValueError("Missing receipt for " + ", ".join(sorted(FILES - seen)))


def reconstruct(rows, maps, policies):
    by_policy = defaultdict(list)
    pairs = defaultdict(dict)
    for r in rows:
        policy = r["policy"]
        key = (int(r["map_seed"]), int(r["episode"]))
        if policy in pairs[key]:
            raise ValueError("Duplicate policy in a paired world")
        pairs[key][policy] = Fraction(r["net"])
        by_policy[policy].append(r)
    if any(set(pair) != set(policies) for pair in pairs.values()):
        raise ValueError("Incomplete policy pairing")
    metrics = {}
    for policy in policies:
        records = by_policy[policy]
        counts = Counter(r["result"] for r in records)
        metrics[policy] = {
            "net": float(mean(Fraction(r["net"]) for r in records)),
            "cost": float(mean(Fraction(r["cost"]) for r in records)),
            "checks": mean(int(r["checks"]) for r in records),
            **{k: counts[k]/len(records) for k in ("success", "failure", "abstain")},
            "failed_queries": sum(reply == "failed" for r in records
                                  for _, reply in json.loads(r["trace"])),
            "exact_net": float(mean(Fraction(m["expected"][policy]) for m in maps)),
        }
    delta = defaultdict(list)
    for (seed, _), pair in pairs.items():
        delta[seed].append(pair["adaptive"] - pair["fixed-optimal"])
    differences = [float(mean(delta[m["seed"]])) for m in maps]
    # Match the frozen ranks while sampling indices independently of study.py.
    rng = Random(6031)
    n = len(maps)
    boot = sorted(math.fsum(differences[int(rng.random()*n)] for _ in range(n))/n
                  for _ in range(10_000))
    exact = mean(Fraction(m["expected"]["adaptive"]) -
                 Fraction(m["expected"]["fixed-optimal"]) for m in maps)
    passed = boot[250] > 0 and exact >= Fraction(1, 50)
    return dict(maps=n, episodes=len(pairs), metrics=metrics,
                paired_difference=mean(differences), exact_difference=float(exact),
                cluster_bootstrap_95=[boot[250], boot[9749]], map_differences=differences,
                decision="scoped synthetic improvement" if passed else
                         "inconclusive or below practical threshold")


def compare(expected, actual, path="summary"):
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or actual.keys() != expected.keys():
            raise ValueError(f"Field mismatch at {path}")
        for key, value in expected.items():
            compare(value, actual[key], path + "." + key)
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            raise ValueError(f"Length mismatch at {path}")
        for i, value in enumerate(expected):
            compare(value, actual[i], f"{path}[{i}]")
    elif isinstance(expected, float):
        if type(actual) not in (int, float) or not math.isclose(
                expected, actual, rel_tol=0, abs_tol=1e-12):
            raise ValueError(f"Numeric mismatch at {path}")
    elif type(expected) != type(actual) or expected != actual:
        raise ValueError(f"Mismatch at {path}")
