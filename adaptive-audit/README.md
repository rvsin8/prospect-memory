# PROSPECT · stale-route information acquisition

**Synthetic experiment; scoped positive result.** The previous December 28 open-loop search archive remains unchanged. This separate study asks whether a controller can benefit by selecting its next check after receiving an actual reply, not simply by searching more candidate sets offline.

## What happens in the environment?

A tiny route map remembers gates as open; some have become closed since the memory was recorded. Each gate has a calibrated probability of remaining open, check cost, and chance of a failed reply. A route succeeds only when every gate in its required set is open. The planner can check at most three distinct gates, receiving an actual open, closed or failed response from the sampled environment. A failure reveals nothing, costs the same, consumes budget and cannot be retried. A correct route scores +1, an invalid route −1, abstention 0; check costs are subtracted in every case.

The four routes are abstract sets of gates, not a physical navigation simulation. All achievable controllers see the same route topology and calibrated priors. None sees hidden state or preassigned failures until selecting a check. The clairvoyant oracle alone sees all gate states, without check costs; it is a ceiling, not an achievable comparator.

## Frozen design and result

[Protocol](protocol.json) was committed as `e7484c2` before evaluation. The implementation and independent checker were committed locally as `38758e2` before running the held-out split. The authenticated connector mirrored those exact trees after the local run because direct Git push authentication was unavailable; remote commits are not a public preregistration timestamp. [Local freeze Git bundle](evidence/local-freeze.bundle) contains the two original commits and uses existing main commit 5522e96 as prerequisite; inspect with `git bundle verify adaptive-audit/evidence/local-freeze.bundle`. Six design seeds were used only for development; 24 separate held-out map seeds × 100 paired worlds yielded 2,400 episodes per policy. Check failures are preassigned independently of policy, so all controllers face the same hidden world and potential replies. The fixed-optimal comparator exhausts **all** subsets of up to three checks and can choose not to check. Its terminal choice adapts to replies, but its chosen set cannot. The random fixed-set comparator is stronger than an arbitrary guess: its check count maximizes the expected utility of a uniformly random subset of that size on each map.

| Policy | Net utility | Success | Failure | Abstain | Checks | Check cost | Exact expected net |
|---|---:|---:|---:|---:|---:|---:|---:|
| Adaptive | .68370 | 81.83% | 5.42% | 12.75% | 1.2375 | .08047 | .67408 |
| Fixed optimal | .65125 | 78.92% | 6.46% | 14.63% | 1.1250 | .07333 | .64885 |
| Fixed random | .54553 | 76.67% | 14.25% | 9.08% | 1.1250 | .07863 | .53284 |
| No check | .50000 | 70.83% | 20.83% | 8.33% | 0 | 0 | .49875 |
| Clairvoyant | .84375 | 84.38% | 0% | 15.63% | 0 | 0 | .83959 |

Primary paired advantage over the strongest matched open-loop baseline: **.03245** utility, 95% map-cluster bootstrap **[.01922, .04807]** (10,000 draws), exact model expectation **.02522**. This meets the frozen decision rule (positive interval lower bound and exact gain ≥ .02). Two of 24 map-level empirical differences are negative; five are zero. The adaptive controller spent more in check costs, not fewer. The frozen comparator forces completion of its set; the primary contrast therefore combines adaptive stopping and next-gate identity selection. The mechanism control below separates these. Its advantage in these tasks was avoiding some failed decisions and finding routes when fixed acquisition would abstain, after accounting for information cost.

Example: held-out map 1002, gate 4 checked first in both episodes. Episode 2 yielded open; the controller stopped and successfully took route 0 after one check (net .96). Episode 0 yielded closed; it instead checked gates 0 and 2, then abstained (net −.16), after the second gate check revealed a closed gate. This is an observed branch of a sequential policy, not a hypothetical transcript. See [all 12,000 raw records](evidence/episodes.csv) and [map definitions/exact utilities](evidence/maps.json).

## Adversarial reviewer control: stopping explains almost all of the gain

After the preregistered run, an independent code reviewer asked whether the benefit came from choosing a new gate based on a reply or merely stopping when further checks were no longer useful. We therefore added a **post-hoc**, separately identified mechanism control: exhaust all fixed permutations of up to three gates, let each order stop after any reply, and select the order with greatest exact expected utility. The result was .67377178 versus .67407657 for full adaptive selection and .64885380 for the frozen forced-set comparator. Adaptive stopping recovered .02491798 of the .02522277 exact gain. The incremental benefit attributable to permitting next-gate identity changes beyond optimal fixed-order stopping was only **.00030479**, positive on four of 24 maps. This is far below the original .02 practical threshold; the experiment does NOT establish a material identity-selection advantage. This comparison is exploratory, not a new frozen test, and it leaves the original gate and outcomes untouched. [Runnable control](stopping_sensitivity.py) · [All 24 exact map results](evidence/stopping-sensitivity.json).

## Algorithm and verification

For posterior state s (unqueried, open, closed or failed per gate), terminal utility T(s) is the maximum of abstention and the expected reward of available route commitments. With a remaining budget b, the exact finite decision recurrence is:

```
V(s,b) = max(T(s), max_i [-c_i + sum_r P(r|s,i) V(s+i:r,b-1)])
V(s,0) = T(s)
```

Only unqueried gates are candidates; each recursive step consumes one check. Independence makes the observed gate state or original prior sufficient for the product of gate-open probabilities. Python Fraction arithmetic keeps expected values exact. The fixed comparator enumerates all legal subsets and integrates over their reply combinations, without selectively stopping. Clairvoyance is an upper bound under the specified utility. Memoization is useful for five bits and budget three but does not establish efficiency at large state spaces.

The independent checker imports no planner or simulator; it enumerates all hidden worlds, forms posterior weights by filtering/normalizing, recomputes the exact adaptive recurrence and all fixed subsets, then independently checks every action, revealed reply, route outcome, cost, net utility, RNG draw, stop decision and pair. Eight unit tests cover no budget, impossible route, failed/expensive checks, reply-dependent actions, no retry and hidden-bit noninterference. The old nonadaptive verifier still passes 224 exact score and three macro-optimality checks.

Run offline from repository root, Python 3.10+ with assertions enabled:

```sh
sh adaptive-audit/reproduce.sh
```

This reproduces the held-out data into a temporary directory, compares every archived byte, and independently verifies raw data and model utilities. [Summary](evidence/summary.json) · [SHA-256 manifest](evidence/SHA256SUMS).

## Limitations and next decision

The experiment demonstrates a value-of-information advantage in a specifically calibrated synthetic model. This is not a learned policy, real agent memory benchmark, novel theorem, user study, or evidence of production performance. The baseline is exact, so an adaptive optimum weakly dominating an optimal open-loop set is a property of the mathematical model; the measured **size** of that benefit and resource tradeoff are the empirical question. The design uses independent Bernoulli gates, exact observation probabilities known to agents, no correlated staleness or temporal drift, no retries, and only four abstract routes. Map-level cluster bootstrap measures variability over generated maps; it is not a confidence statement for people or real deployments.

**Stop at this scoped positive result.** Before broader claims: freeze a model with correlated stale facts and miscalibrated priors, compare cost-matched scalable heuristics under multiple budgets, then obtain independent reproduction and a consented real task study. No claims beyond the present synthetic environment are cleared.
