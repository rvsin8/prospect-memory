# PROSPECT Memory · Which facts should an agent check together?

**Archive this comparison.** At the highest search limit, a tuned beam and a search over known fact groups earned identical rewards on all 81 synthetic variants. The group method reached that score with fewer candidate evaluations. A smaller limit exposed a difference in reward.

Open [index.html](index.html) in a browser from a local checkout to explore every case and limit offline.

![The number of ties rose from 21 to 75 to 81 across the three limits.](ties.svg)

## What changed as the search limit grew?

| Maximum subsets per method | Beam width | Ties | Group wins | Beam wins | Mean reward, group / beam | Mean subsets scored, group / beam |
|---:|---:|---:|---:|---:|---:|---:|
| 64 | 1 | 21 | 60 | 0 | 3.789518 / 3.559198 | 9.30 / 61.81 |
| 256 | 1 | 75 | 6 | 0 | 3.789518 / 3.783798 | 9.30 / 138.15 |
| 1,024 | 4 | 81 | 0 | 0 | 3.789518 / 3.789518 | 9.30 / 458.26 |

Each row uses the **same 81 cases**. The limit is a ceiling on distinct candidate subsets scored, including the empty subset. Both methods share that ceiling. Their actual work differs. Beam width was selected separately for each ceiling, so the last row changes both the cap and the tuned width. A reward tie alone gives no guarantee about speed, chosen checks or performance elsewhere.

## Why the tie makes sense

Imagine asking whether a remembered fact is still valid. Here each artificial fact can take one of three values. Checking it asks whether it equals zero. The simulator charges 0.05 per fact checked. A partly checked group leaves the group's outcome uniformly uncertain. Finishing a group can therefore be worth much more than checking one more unrelated fact.

The group method tries complete groups and any pairwise unions that fit. The beam adds one fact at a time, keeps promising partial sets and prioritizes candidates close to completing a high-value group. Both methods know the dependency map, use the same exact reward rule and may choose to check nothing. At the largest limit, the beam found sets worth just as much in every case. Both choose their full set of checks before any replies arrive.

The development fixture has 64 facts and eight groups of four, five or six facts per map. It allows at most one more check than the group size. Tuning used 27 maps to select among widths 1, 4 and 16. Checking used 27 different maps with three versions each, containing zero, two or six lower-value groups. The three versions of each map are related.

## A case you can inspect

From the repository root, run `python -B review/2026-12-28/example.py`. On map `4-low-3` with two lower-value groups, group search tried nine candidate subsets. It found a score of 1669/405 (4.120988) with facts 14, 17, 19 and 40. At 64 evaluations, the beam's best option was to check nothing for 10/3 (3.333333). With a cap of 256 it matched the reward using a different set. At 1,024 it matched the same four facts after 389 candidate evaluations. See [the full trace](evidence/example.log).

## Reproduce offline

Use Python 3.10 or newer with assertions enabled. No packages or network access are needed. Run these commands from the repository root.

```sh
python -B search-audit/verify.py
python -B search-audit/compare.py
python -B review/2026-12-28/example.py
python -B review/2026-12-28/audit.py
```

The original verifier checked all 32 + 64 + 128 subsets of three small two-group problems against direct enumeration. All 224 scores and the three group-search optima matched. Those optimum checks apply only to the small problems. The original comparison regenerates `search-audit/results.json`. The added audit verifies the source files against their recorded Git blob IDs, recomputes all 243 pairs using exact fractions with the upstream scorer, checks the saved scores, evaluation counts and interactive report, then rebuilds the CSV files and chart. Timings vary and are excluded from the pass criteria.

[Original verifier log](evidence/verify.log) · [Comparison log](evidence/compare.log) · [Saved raw run](evidence/results.json) · [Exact pairings](evidence/paired-results.csv) · [Summary](evidence/summary.csv) · [Audit log](evidence/paired-audit.log)

## Research decision

**Contribution.** I compared two ways to search for useful fact checks, gave them the same structural information and scoring rule, and tested the scorer against direct enumeration. The strongest result is how much work each method needed to reach a given reward.

**Scope.** The earlier retention study considered which records to keep under a storage budget. This later audit studied which facts to check under a search budget. The two outcomes are separate. The search comparison uses synthetic development fixtures. It does not establish adaptive performance or benefits to real users.

**Decision.** Stop this comparison and archive the evidence. A separate study would need fresh, unseen tasks, a controller able to change its next check after a reply, and a matched baseline. With consenting participants, measure task accuracy, avoidable interruptions, elapsed time and the cost of acting on stale information.

[Source snapshot](https://github.com/rvsin8/prospect-memory/tree/43ca0822949466e6799b243ae93f15f85c072611/search-audit) · [Protocol](https://github.com/rvsin8/prospect-memory/blob/43ca0822949466e6799b243ae93f15f85c072611/search-audit/protocol.json) · [First commit](https://github.com/rvsin8/prospect-memory/commit/e1b659d8ceee7078c57d5a99034ee6fdf2b14904)

The replay reads four code and input files directly from the repository’s [search-audit directory](../../search-audit). Their Git blob IDs are pinned in [the source manifest](evidence/upstream-blobs.txt). The example, pairing checks, figure and evidence files were added for the December 28, 2026 replay.
