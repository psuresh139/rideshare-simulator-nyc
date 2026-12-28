# First study protocol: baseline-relative service targets

Date: 2026-10-26. Status: implementation and verification authorized; campaign launch remains on hold. See the readiness report. The user adopted the objective and coverage recommendations in the study proposal. No calibration, full-horizon preflight, pilot, confirmation or training has run. Unit tests and a short temporary integration fixture are implementation checks, not study evidence.

## 1. Question and scope

Does replacing the absolute .90 feedback target with a frozen baseline-relative target improve total completion, and does the resulting policy satisfy the adopted service limits? Distinguish this mechanism question from whether the policy deserves adoption over a simpler age control.

Use the existing Midsummer world and `midsummer_frontier_v5.toml` physical parameters: fleets 30/40, independent pickup CV .25, attendance-coupled demand, fixed5 dispatch, existing eight-zone geography, readiness, OD durations, patience, warmup, scoring window and complete drain. Retain the existing deterministic fleet allocation. Verify the resolved physical configuration against v5 rather than silently inheriting new defaults. The new scenario version changes study metadata/seed roles only. No CV .50, shared pickup shocks, new demand correlation, extra geography, rolling feedback, constrained assignment, timing changes or learned model belongs in this study.

Both fleets are planned strata; neither is an unseen transfer test. Policy effects are paired within each fleet using the same exogenous episode and keyed travel randomness. Endogenous vehicle trajectories can differ.

## 2. Four fixed arms

| ID | Score | Target | Role |
|---|---|---|---|
| B | Original baseline, duration coefficient 0, no coverage bonus | None | Service-floor anchor |
| A | Duration .20, long-age .10; existing age-control semantics | None | Strong simple comparator |
| F90 | Duration .10, long-deficit .5, neighborhood-deficit 1 | .90 for both groups | Frozen v5 feedback control |
| FR | Identical to F90 | Fleet-specific calibrated long and neighborhood targets | Sole new candidate |

All arms use fixed5, identical feasibility, physical pickup rules, tie-breaking and outcome definitions. No new coefficient grid or candidate selection. F90/FR retain public long trips (>900 seconds declared passenger duration) and all N1/N2/N3 origins as their only bonus groups. Membership overlap adds both bonuses. The broader adoption audit does not change these memberships.

For group g, at decision time t, use cumulative public counts N_g(t), S_g(t) from requests whose 600-second patience windows have closed, including warmup. The deficit is

\[
d_g(t)=\max\{0,[q_g N_g(t)-S_g(t)]/[N_g(t)+20]\}.
\]

The prior remains 20 at the chosen target; no evidence gives zero deficit. F90 has q_g=.90. FR changes only q_g. Neither uses hidden purpose, future travel, future requests, same-episode baseline outcomes or private releases. A target is a feedback reference, not a guaranteed achieved service level.

## 3. Calibration, freeze and exact run accounting

| Stage | Episodes per fleet | Arms | Runs across two fleets |
|---|---:|---|---:|
| Baseline calibration | 12 | B only | 24 |
| Full-horizon integrity preflight | 1 separate episode | B, A, F90, FR | 8 |
| Pilot | 8 | B, A, F90, FR | 64 |
| Confirmation | 60 | B, A, F90, FR | 480 |
| Total | | | **576** |

There are 568 study runs and eight preflight runs. This replaces the earlier tentative development allocation; it does not add calibration above the ceiling. No adaptive expansion, automatic challenge block or hidden tuning runs. Unit/replay checks are distinct from full-horizon campaign runs and must be logged separately. A failed run is retained; no unbudgeted replacement episode may be added. A substantive repair or rerun needs an explicit protocol amendment and execution decision.

**Target estimator.** For each fleet and each of the two public groups, compute the arithmetic mean of the 12 B episode completion fractions for requests ready in the scoring window, after full drain. Set q_g to that mean exactly, with no subtraction of the adoption margin, no additional shrinkage and no time dependence. Freeze four values and their full precision. The only shrinkage is the existing prior20 inside feedback. The 2/1-point adoption margins are tolerances, not automatic reductions in desired service targets.

Targets deliberately summarize scoring-window baseline service while runtime feedback includes warmup. This preserves the existing history mechanism; it does not assert that the constant target is optimal in every time period. Report this limitation. An alternative warmup-weighted or time-varying calibration would be a separate intervention.

For each target, retain the 12 denominators, fractions, mean, standard deviation and descriptive 95% t interval. Targets must lie in [0,1], including boundary values. A group absent in any calibration episode stops calibration for review rather than silently changing the estimator. No target may be inferred from background labels. A hashed target artifact records source run hashes, physical scenario, fleet, group definition and estimator version. Freeze it before preflight and pilot. Pilot outcomes cannot alter targets, weights or methods.

**Seed contract.** Disjoint roles are calibration 21001–21012, preflight 22001, pilot 23001–23008, and confirmation 24001–24060, shared across fleets. Plan freeze checks existing configuration and artifact protocol/plan metadata; the hashed inventory is retained with the plan. Execution repeats the collision check. Original held-outs 9001–9040 and historical April stay reserved. These are allocations only, not executed episodes. Reject overlaps, prior-used IDs and undeclared roles.

## 4. Outcomes and adopted gates

The population is requests ready within the existing half-open scoring window; warmup requests affect feedback but not scored outcomes. Complete the drain. All failed requests remain in completion denominators and contribute 600 seconds to capped post-request wait. Access/readiness delay stays separate.

For each episode compute total completion fraction, capped all-request wait, and completion fractions for short (≤300 seconds), medium (301–900), long (>900), all neighborhood origins, and background-neighborhood. Duration uses declared OD passenger mean. Neighborhood groups overlap duration groups. Background is evaluation-only. Report counts and duration-by-geography intersections as descriptive diagnostics.

If an audited group is absent, its episode rate is undefined. Because demand is paired, omit that episode for that group in every compared arm, disclose the resulting common n, and estimate the conditional-on-presence episode mean. Do not replace missing rates with zero/one. With fewer than 20 valid paired episodes for any mandatory group, that fleet cannot pass adoption; report insufficient evidence. Do not add replacement seeds.

For candidate X versus B in a fleet, define paired differences Δ as X minus B. Completion differences below are proportions (0.01 = 1 percentage point). Completion-led adoption requires:

1. Estimated mean Δtotal ≥ .005, and evidence that its population mean is >0.
2. Each duration-band mean Δ > −.02 established by a noninferiority test.
3. All-neighborhood and background-neighborhood means Δ > −.01 established separately.
4. Mean Δcapped-wait < +5 seconds established by a noninferiority test.

Statistical boundary equality does not establish a pass. Background failure blocks adoption, not diagnostic publication. An inconclusive bound is distinguished from demonstrated deterioration. Report sensitivity to .005 neighborhood/background margins, but it cannot replace the adopted primary gate. Tail waits and rolling 30-minute outcomes remain descriptive; no tail guarantee is claimed.

## 5. Confirmatory claims and multiplicity

Use paired episode Student-t inference, matching the project's established method. Fixed sample size: 60 confirmation episodes per fleet. No interim efficacy inspection, early significance stopping, method selection, or sample-size adjustment based on confirmation. Report paired two-sided 95% descriptive intervals for all specified contrasts; they are not simultaneous confidence guarantees.

Split the total .05 error budget into two prespecified families:

**Mechanism family (.025):** two two-sided tests of mean total-completion difference FR−F90, one per fleet, null zero; Holm adjustment across the two tests. A significant positive result supports a completion benefit of this target substitution; a significant negative result supports a cost. A nonsignificant result is inconclusive, not equivalence. Coverage and wait differences contextualize the mechanism; a total gain alone does not establish acceptable service.

**Adoption family (.025):** four composite claims, X∈{FR,A} crossed with fleets {30,40}. Within each claim use the maximum of seven one-sided p-values: total improvement, three duration noninferiority tests, two geographic/background noninferiority tests, and wait noninferiority. This intersection-union test requires every component. Holm-adjust the four composite p-values; a pass also requires the .005 estimated total-gain threshold. Within-claim multiplicity adjustment is unnecessary because all components must pass; adjustment across claims is explicit. The two family budgets together bound error at .05 under the test assumptions.

For zero paired variance, use the limiting deterministic decision: p=0 if the mean is strictly on the alternative side, otherwise p=1; equality fails. For mechanism tests, a nonzero constant difference gives p=0, zero gives p=1. Record this handling explicitly.

F90 versus B and FR versus A are descriptive comparisons with paired uncertainty; F90 has no new adoption claim. FR−A cannot be called confirmatory superiority. If A passes and FR does not, retain A as the eligible simple reference. If both pass, default to A unless a documented tradeoff justifies further review; this study alone does not establish a formally tested FR-over-A advantage. If only FR passes, FR is eligible for further review, not automatically superior to A. If neither passes, retain B as the service anchor and report the tradeoffs. Passing one fleet permits only a regime-specific claim; a both-fleet claim requires both passes. No post hoc averaging across fleets.

Inference is conditional on the one independently calibrated, frozen target artifact. It does not measure variability of the entire recalibration procedure. Repeated calibration would require a separate study.

## 6. Pilot, resources and stopping

The eight-episode pilot checks integrity, resources and plausible precision; it is not a selection contest. Publish expected 60-episode descriptive half-widths t(.975,59)·s_pilot/√60 for each primary paired contrast/metric, with the warning that eight-episode variance estimates are uncertain and these widths are not power calculations or multiplicity-adjusted bounds. Do not change the 60-episode count or tolerances to obtain significance. If the precision outlook warrants redesign, pause before confirmation and version the proposal; no confirmation outcomes may be used for that decision.

Execution envelope: at most two workers (the first implementation uses one), one numerical thread each, four-hour active execution cap including calibration/preflight/pilot/confirmation and verification, 3 GB retained-output cap, and at least 4 GB free disk. Reuse v5 batch ceilings: 300 seconds, 150 MB output, 768 MB process memory, 20,000 requests, 150,000 events and 250,000 candidate edges. Batch one episode with its required arms; do not erase diagnostics to fit the cap. These are limits, not estimated runtime or proof of feasibility; preflight/pilot must check them. Future implementation verification has its own recorded budget before any full campaign launch.

Stop the affected stage for seed overlap, public-information leakage, failed replay, physical mismatch, incomplete drain, target/hash mismatch, exhausted resources or missing required outputs. Preserve incomplete records. Never exclude failed episodes and call the reduced campaign complete. Service failure is a valid research result, not a reason to rerun different seeds. No automatic Stage B/C/D or ML run follows this study.

## 7. Required changes before implementation can be considered complete

The implementation now covers these boundaries. The readiness report records verification evidence and the remaining launch holds; the table retains the acceptance contract.

| Boundary | Current implementation | Required change and acceptance evidence |
|---|---|---|
| Feedback parameters | `src/manhattan_matching/scoring.py::ServiceDeficitScorer` has one shared target | Support separate long/neighborhood targets in [0,1]; preserve .90/.90 behavior and zero-weight parity. Test exact deficits, overlap, no-history state and boundary targets. Keep prior20 and memberships unchanged. |
| Method identity and wiring | `evaluation/runner.py::Method` exposes deficit weights; scorer construction uses default target | Carry explicit targets and target provenance through validation, construction, identity and manifests. Different targets must not collide; reject fleet/target mismatches. Preserve old default behavior. |
| Calibration artifact | No separate target artifact in v5 | Generate four target estimates from B calibration only; retain denominators, uncertainty and provenance. Enforce freeze before pilot/confirmation and reject unauthorized data sources. |
| Seed roles/scenario contract | Existing runner validates development/validation ranges | Add explicit calibration/preflight/pilot/confirmation contracts or an equally explicit versioned mapping. Prohibit aliases that accidentally permit role reuse. Preserve locked held-outs and physical configuration. |
| Outcome groups | Metrics already include duration bands and background-neighborhood | Add/verify an explicit all-neighborhood-origin aggregate; it is not merely event-outbound neighborhood. Implement common missing-group handling and all five gate cohorts. |
| Selection and inference | `evaluation/coverage.py` implements v5 grid selection and old margins | Use a new study-specific analyzer with no candidate selection; implement the two test families, fixed thresholds, age review and descriptive sensitivity. Do not overwrite v5 analysis semantics. |
| Orchestration | v5 coverage campaign includes scoring grids and timing/stress blocks | New versioned plan/entrypoint with only four arms, ordered target freeze, 576-run accounting and stop gates. Old campaign outputs stay immutable. |
| Replay/reporting | Existing independent score and physics replay | Extend replay to frozen per-group targets and independently reconstruct all gates. Report mechanism and adoption separately, including failed/inconclusive outcomes. |

Keep `Observation.service_history`, physical simulation and scheduling unchanged unless inspection reveals an actual contract defect; any required departure must be documented before implementation proceeds. Do not smuggle rolling histories, hidden group features or solver constraints into this slice.

## 8. Required artifacts and readiness gates

Before execution: a versioned study manifest with exact seed roles, physical-config/source hashes, arm definitions, statistical rules and resource limits. After calibration: hashed target artifact and audit. Before confirmation: verified preflight/pilot report, precision forecast, frozen manifest and explicit proceed/park record. After execution: complete run index, independent replay/integrity audit, per-fleet paired estimates, multiplicity results, descriptive tradeoff table, and a decision record of eligible/ineligible/inconclusive/parked.

Future validation must cover exact hand-calculated deficit cases; default-target and zero-weight parity; hidden-label independence; target/source/seed rejection; independent cohort reconstruction; deliberately passing/failing/inconclusive gate examples; and complete-drain physical replay. Implementation checks run against unit cases, mocked stage records and a short temporary integration fixture. Full-horizon campaign checks remain unrun.

Implementation and verification are complete subject to the readiness report. Every campaign stage requires an explicit execution flag, and confirmation additionally requires acknowledgement of pilot review. There is no automatic stage chaining. The four-hour limit counts active stage execution and replay, not time waiting for human review. Campaign launch remains a separate user decision.
