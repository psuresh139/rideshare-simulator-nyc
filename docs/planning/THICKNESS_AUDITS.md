# Manhattan thickness · 27 December 2026 UTC

## 18:07:35–18:09 · scope and preflight

100-minute window ends 19:47:35 UTC. Opus planning first, then Astra execution. Three concurrent agents maximum including coordinator. The previous split study stays intact. New analysis uses January 9 to February 1 development data, with no March or April access. At 18:08:18 PBS reported an RTX 3060 with 11,074 MiB free. The two prior GPU smoke tests used synthetic eligibility only. Require actual GPU evidence, synchronized timing, and CPU parity. Do not transplant the old 300-second smoke threshold.

## 18:09 · descriptive comparison design

Use the 12 January 9 to February 1 Tuesday–Thursday dates in the prior development sample. Compute taxi-zone outflow over inflow using completed interzone rides by request date including external endpoints. For a fixed density ranking use pooled arrivals per square km on the first six dates, then measure both providers on the last six. Compare the 20 busiest and 20 quietest of 61 zones, with and without external endpoints, and give counts. Calculate separate period views for context. No inference about true attempted demand or idle supply.

## 18:11–18:13 UTC · protocol and independent oracle

Opus wrote the protocol before the two Astra builds began. The primary hypotheses and five PBS input hashes are in THICKNESS_FREEZE.md, written at 18:12:23. The observed comparison above concerns the earlier development dates only. The new simulation comparisons will also use the previously seen February dates. No blind test is claimed.

The local first attempt to build the flow panel stalled and was terminated (exit 143). The corrected script ran on PBS and produced 5,856 unique rows. Period totals and all internal-flow balances passed. A full-day ranking changes when external endpoints are removed, so retain both scopes.

At 18:13:07 the independent oracle on PBS enumerated all 729 three-rider, two-car cost matrices with entries absent, 30 or 480 seconds. Across 19,683 insertions, exact re-solving agreed with both the alternating-path reachability test for a cardinality increase and the deleted-rider formula for total benefit. It rejected duplicate, suboptimal and illegal assignments. This validates the mathematical identity on small graphs only. Check production data separately.

## 18:17:44–18:17:57 UTC · first recurring audit

All three G0 digests match the prior portable parity file. The five PBS inputs agree with the freeze. Independently checked 28,102 scored requests, 3,161 missed-rider graphs and 526,976 changed records over the first 48 forks. Reconciled each fork's gains, losses, switches and net. Reconstructed all 3,161 Hall sets from the exported untrimmed certificates, including 26 clipped for display. Of these, 2,158 involve a shared shortage. The largest contains 39 riders. These checks use exported edges. Independently regenerate the physical alternatives from the baseline ledger before claiming completeness. Show clipping counts and the fork time. The recorded-flow page passed zone selection and Lyft afternoon counts at 390 and 940 px after moving the phone legend below the map.

## 18:18:55 UTC · completeness of the exported first-decision graphs

Independent single-thread saved-ledger check on the Mac while PBS CPU was occupied. Rebuilt positions and availability through 41,560 assignments, including warm-up and tail. Using road costs and rider speeds, recomputed 3,142,611 candidate pairs across the complete first-batch witnesses. Every allowed edge and partner matched the proof file. All 3,161 focal labels agreed (2,158 shared shortage, 564 app restriction, 439 no feasible car). These are simulated first decisions for riders ultimately missed on February 6 under split dispatch. A certificate does not uniquely determine which rider goes unmatched.

## 18:19:58 UTC · cross-study parity

Compared the new evenings.csv against the sealed split release run table by day, fleet and arm. All 72 event hashes match exactly for pooled, split and half-shared at 4,000 and 6,000 across the twelve dates, with maximum absolute wait discrepancy 0. The older file served only for validation after the new runs. The UI changes policy at a later fork following split warm-up. Do not present that experiment as if the full evening had started pooled.

## 18:21 UTC · rule-change examples

Checked 10291, 10703 and 10781 against graph edges, rider records and the 17:00 pooled changes. Flagged that 9957 is a warm-up competitor and absent from the scored cohort. Sent examples to the UI owner. The descriptive STORIES.md separates one 17:00 policy change from grouped rider-specific ten-minute forks. Never subtract a 17:00 loss count from mixed-start gains.

## 18:23–18:26 UTC · core checks and supplementary GPU experiment

A separate shortest residual path solver validated 3,740 deletions and 1,500 insertions on 500 saved graphs. At 18:25:30 the set checker matched 16,704 global Hall witnesses over 576 states and 21,080,520 active edge appearances. The C++ and CUDA gain paths report bit equality. A 64-state GPU link batch took 49.2 ms vs 146.9 on CPU. A single state was slower on GPU, 1.10 vs 0.60 ms. The 4,000-car street sweep took 94.43 ms vs 3,918.20, after device initialization. These are specific operations.

The additional CUDA cardinality sweep ran in a separate folder under both GPU locks, one host thread alongside the five authorized CPU workers. The GPU lane used its standard two locks after the first attempt also requested the occupied CPU lane and exited without starting. All six chunks passed. We measured 10,517,760 state × label × rule evaluations and 14,400 sampled SciPy comparisons. This includes repeated pooled controls. Shared-access monotonicity, input and output hashes and pooled cardinalities passed. Keep the exploratory surface separate from the primary hypotheses. Equal 2-, 3- and 4-app labels use common random ranks but the 3-app partition is not nested in the other two.

The observed reversal of H2 coincides with an existing shortage. At 4,000 cars the low and high bands match 6.55 and 25.99 of every 100 waiting appearances at the sampled pooled instants. There are fewer successful matches available to lose in the low band. These are repeated snapshots of queues, not two-hour completion rates, and this descriptive comparison does not establish causation.

## 18:27:43–18:27:50 UTC · G3 and first-date driver placements

All 732 required interventions and the no-change and placebo digest checks are present. Recomputed eight fields directly from sparse event patches for every February 6 zone intervention. All 488 values agreed, including wait totals inside and outside, both app deltas, and introduced-car counts. Separate worlds sum to 2,080 trips taken by added cars and 638 net extra trips. Never interpret their sum as a simultaneous intervention. H3 over 12 dates is 0.795 [0.557, 1.030], which does not clear the criterion. H4's 4,000-car point estimate is 0.643. Keep the snapshot and two-hour policies distinct. G3 passed before 19:05, so explicitly assumed participation and competition scenarios may proceed.

## 18:31 UTC · exploratory interoperability design

After seeing the primary results, ask how many temporary cross-app driver permissions suffice to recover pooled cardinality. On each of 576 frozen states minimize the count of off-app edges subject to maximum cardinality. One assignment uses each car at most once. Compare this optimized count with random access granted to exactly as many distinct drivers, both among all idle cars and among cars with a blocked option, 20 draws each. Report effects in states with a pooled advantage and preserve the zero-gap cases. No time minimization, persistent subscriptions, strategic behavior or dynamic policy claimed. This does not change H1–H4.

## 18:32–18:36 UTC · minimum permissions and second fleet

The sparse optimizer found a pooled advantage in 329 of 576 states. In 43, the minimum number of permissions exceeded the gap. A feasible dual of equal value checked each optimum. For the shortest example with a gap of one and two permissions required, the first exploratory search used a stale reverse assignment from another snapshot. Discarded that output, rebuilt the reverse map from the selected state and added a direct independent SciPy check of all 153 single-car permissions and all 11,628 pairs. Only 5079 with 8339 restores 37 matches on February 20 at 18:35. This is a selected illustration. Avoid extrapolating its uniqueness to the other snapshots.

The dynamic panel now includes both fleets. The 6,000-car descriptive net/own ratio is 0.333 [0.219, 0.447] and the cross-policy rank correlation is 0.463, below the 0.5 target predeclared for 4,000. Do not extrapolate 4,000 performance to 6,000.

## 18:38 UTC · zone effects and handoff

Checked the 18:37:35 slot at 18:38:16. Independently reconciled all 122 fleet-zone net changes with both gains minus losses and the sum across apps to 1e-9. The 12-date pointwise interval includes zero for city trips in 0/61 zones at 4,000 and 10/61 at 6,000. For outside wait totals those counts are 12 and 20. Do not treat a zone rank as a precise policy recommendation or these intervals as simultaneous. The explorer handoff covers both fleets. Rebuild links after adding the participation scenarios and report, then repeat offline checks.

## 18:39 UTC · sensitivity and full fork ledger

Rebuilt H4 from integer street counts and daily zone interventions. The two point correlations agree to 1e-10. Exploratory paired date resampling gives central 95% ranges 0.262–0.694 at 4,000 and 0.163–0.579 at 6,000. Leaving out one evening at a time gives 0.579–0.690 and 0.376–0.540. These are stability diagnostics. The frozen criterion uses only the point estimate. After switching the independent replay check to incremental JSON reading, all 109 forks and 1,085,829 change records passed. Of 3,161 rider graphs, 26 clip the witness in the display export. Use the full certificate file for proof.

## 18:42 UTC · exploratory sensitivity of H2 to dispatch ties

After seeing the sign reversal, bound the daily low-minus-high contrast across eligible assignments in the saved states. Optimize the contrast in both directions, first keeping maximum cardinality and minimum total pickup seconds, then dropping the pickup objective while retaining maximum cardinality. Hold zone groups, all graphs and daily denominators fixed. Compare with the recorded statistic. This concerns which riders can be chosen in a single batch and does not rerun later states.

## 18:43 UTC · exact assignment bounds and common priorities

All 4,608 extrema across 576 states passed a feasible dual check and cardinality checks. Preserving both objectives, low minus high is between −1.176 and −1.077 points at 4,000 and between −1.084 and −1.001 at 6,000. Dropping the seconds objective permits both signs with extreme, opposing priorities in the two arms. Those bounds do not imply a common rule reverses H2.

Exploratory follow-up on these saved graphs only. Apply the same bonus for serving a low-band request in both arms, choosing from −480, −240, −120, −60, −30, −15, 0, 15, 30, 60, 120, 240, 480 pickup seconds. Always maximize match count first, then minimize pickup time less the bonus, then minimize actual pickup time. Measure the mean extra seconds per assignment, service redistribution and daily contrast. The zone groups use all 12 dates, so this is a retrospective illustration. No dynamic or implemented policy claim.

## 18:44–18:47 UTC · data handoff

The 18:43:25 compute handoff released the CPU reservation early. The secondary C/D grid began at 18:43:31 on PBS under the CPU lock with five workers. At 18:47:03 their summed resident memory was below 2.3 GiB. Checked all 62 entries across the decision freeze, compute source and data manifests on the receiving machine. No mismatches. The full independent export audit reports 45,941 rider removals and 3,355,560 midpoint checks. Keep the schematic fixture clearly marked and outside the displayed results.

The 14,976 common-priority assignments all passed a dual equality test and retained the original match counts. Monotonicity and bounds on pickup costs passed for adjacent credits. Both fleets retained a negative point contrast at all 13 credits. Zero credit gives −1.091 at 4,000 instead of −1.160 because equal pickup totals allow different assignments. Retain the frozen estimator. See PRIORITY.md for the difference.

## 18:47:48 UTC · paired car histories

Read the baseline arrays and sparse pooled patch independently of the page builder. Car 4689 had the same four dispatches before 17:00. It became available at 17:01:23. At 17:01:30 the baseline assigned it to 10216. Pooled dispatch assigned it to 10291, picked up at 17:03:23 after 145 seconds, and released it at 17:23:00 for 14303. Show the other assignments alongside this story. Do not attribute the whole city difference to the chosen rider.

Also reconciled all 1,440 one-car records against the six ordered zone positions and 20 draws per date. The six zones were selected using ten-car outcomes. All six paired day intervals for one car minus ten per car include zero. Do not claim linearity or rank generalization. Two complete C/D dates had arrived by this check. Hold all comparisons until the balanced checks pass.

## 18:49 UTC · investigating zero scored trips

Among 1,440 one-car interventions, 161 have zero own trips in the scoring window. In 127 of those, at least one scored rider changes served status. Check every zero-own case by reconstructing the same event digest, finding the first differing dispatch and checking for pre-17:00 requests served after the new car arrives. A nonparticipating car affecting dispatch without ever taking a trip would need separate examination. Also trace the 240 displayed Midtown North examples to explain first-batch versus later changes. No new supply draws or policy changes. This audit uses PBS after the C/D lock is released and before 19:20.

## 18:50 UTC · secondary controls for H1

H1 already passes its matched link-count comparison. To test whether the incidence of lost links matters, randomize feasible links within each rider independently while keeping that rider's exact number of visible cars, then separately within each car keeping its exact number of riders. These are two different controls. Neither preserves both sets of degrees. Use 256 randomizations per side and state, all 576 saved states. Check every degree, maximum-cardinality bounds, and sampled SciPy re-solves. Report paired equal-day contrasts with the app rule on the same scale as H1. Physical travel links never move. Do not replace the prespecified test or describe these cuts as strategic market behavior.

## 18:52–18:53 UTC · degree controls

RTX 3060 evaluated 294,912 masks, with 5,760 SciPy sample checks and per-vertex degree equality for every mask. Rechecked output, source and runner digests, pool upper bounds and rider isolation after transfer. The rider-degree control recovers 3.66 and 7.96 matches per 24 snapshots versus the app rule. The driver-degree control recovers 1.87 and 6.12. Each condition fixes a different side of the graph. Never add them or interpret them as separate causal shares of H1. Data are in reports/thickness/degrees/.

## 18:55–18:56 UTC · C and D

All 12 development dates passed 81 cells each. Independently recomputed service means from the 972 records, checked all final C residuals with SciPy interpolation, and reproduced all D paths with a second logit implementation. All 1,215 C and 75 D runs settled. There were 54 and 5 bound contacts. Every pooled share sweep had identical event hashes. At k=20 the pooled driver share nonetheless reached 31% through random cohort activity differences. Keep that placebo visible.

A full interaction sweep caught invalid x coordinates on the switching chart. Its series used only one starting share. Fixed the filter to plot all starts, kept the selected outcome in the cards, and reran all 1,290 settings at widths 390 and 1,150. Both passed. The one-car grid also passed all 1,440 cases at width 390.

## 18:57:48 UTC · zero-trip anomaly resolved

The trace job finished at 18:57:35. Matched every one of 364 requested day-zone-draw keys, event digests, gains, losses and net totals back to one.csv. In all 127 zero-own cases with changed served status, the added car served someone who requested before 17:00. Of 161 zero-own cases, 155 involved an earlier request, two involved only tail requests and four never dispatched the new car. Every first change coincided with first use of the new car. No untouched car changed a dispatch. This is a boundary effect. Own trips count requests in the scoring window, so the net-to-own measure is not the fraction of an added driver's trips that were new. State that caveat prominently. Midtown North draw zero on Feb 6 first serves a 16:59:56 request at the 17:00 batch, saving 43 pickup seconds with no count gain. Later 170 riders gain and 170 lose service. Keep draw indices clear.

At 18:57 local swap had risen since 18:45 and then stabilized. Deferred additional local numerical batches and routed the trace work to the reserved PBS CPU. The UI owner has the final companion files and the same resource guidance.

## 18:58 UTC · additional measurement on the same event streams

After seeing the pre-17:00 effect in the one-car checks, recompute the 1,464 ten-car event digests and add a separate measurement for riders already in the queue at 17:00. Include pre-17:00 requests with age below 600 seconds and no earlier dispatch. Compare original and expanded ratios using identical dates, zones, arms and paired resamples. Publish separately. No new treatment, outcome-based omissions or revisions to H3. The compute owner has the CPU reservation and must finish by 19:17.

## 19:01–19:05 UTC · release rehearsal

K9 verification at 19:01:11 covered 100 rider-rule comparisons, 29 car histories, 122 fleet-zone rows, 30 street cases and 1,826 share cells. The receipt pins the 4,041,128-byte explorer. Local swap rose during browser tests, then declined. Stopped a redundant direct package check (exit 143) and staged an allow-listed local copy for reproducibility as cloud-backed files were being downloaded on demand. The first staging attempt treated a file's changing cloud inode as a content change. Switched to size and modification time during staging, with content hashes for the package.

In a fresh local copy, 26 saved-output checks and generators ran between 19:04:41 and 19:05:17. The report tree compared byte for byte. A shell wrapper then tried to assign zsh's read-only status variable, so I independently repeated the directory comparison at 19:05:28. No differences. Tested all six formatted note sections at 390 pixels and verified 160 local study links. This rehearsal excluded the pending backlog diagnostic. No routing caches or new simulations were used in the rehearsal.

## 19:07:37 UTC · hourly checkpoint

Started the fresh read-only Opus review against the staged files. The UI worker had returned, leaving the coordinator, boundary worker and reviewer as the only concurrent roles. The new single-command reproduction passed at 19:06:44. Independently subtracted split service counts from pooled counts for all 24 date-fleet pairs. At 4,000 they range from 164 to 384, at 6,000 from 0 to 725. On February 13 both 6,000-car runs serve 25,284 of 25,285, yet the wait means differ by 16.80 seconds. Keep service and wait side by side and distinguish the 16:00 warm-up policy from the 17:00 fork. The staged 207-file candidate has 166 verified links and does not yet include the queue extension.

## 19:08 UTC · switching placebo sensitivity

The assumed high-sensitivity pooled rule moved the simulated B share from 25% to 31% even though pooled dispatch was byte-identical across label shares. Use only the 12 saved development date grids. Drop each date once and recompute each of the 75 declared trajectories. Record min/max terminal shares across date omissions and counts of nonconvergence and boundary contact. Also enforce equal activity for the two randomly labeled pooled cohorts as an analytic control. No changing k, clipping or any other assumption. Treat this as sensitivity to the service estimates, without market adoption or tipping claims.

## 19:09:41–19:12 UTC · hourly review reconciled

Opus independently reproduced the main comparisons and flagged the H2 denominator, the spread of single-car effects, placement variation, pooled cohort noise, the then-pending queue measurement and UI scope. Checked all six concerns. The H2 contrast on summed pooled matches is −7.61 and +0.78 points, with intervals [−10.64, −4.58] and [−1.04, 2.58]. Equal daily percentages instead give −7.78 and +0.93. The 4,000 low group gained 29 matches on summed counts. These differ from the frozen per-waiting-appearance analysis and answer different questions. Verified 414 negative and 146 unchanged one-car totals. Ratios are 1.10 for singles and 0.84 for the six corresponding ten-car groups. The UI owner received the weighting, queue and placement caveats. The report now lists pooled switching at both sensitivities, the one-draw design and H3 daily spread. All 900 leave-one-date-out paths settled. Equalizing the activity input restored the 25% reference under pooling.

At 19:11:38 the new backlog file matched its transfer digest. Verified seven backlog measures for all 61 first-date placements directly against the original event patches, plus all 1,464 event and primary count identities. Expanding H3 to the preexisting queue reduces the 4,000 ratio by 0.051 [−0.094, −0.017]. The 6,000 change is −0.0025 [−0.0085, 0.0016]. Both are secondary. The original conclusion remains.

An independent dense minimum-cost check of the two-permission example showed that its shortest chain was valid for cardinality but a different first rider saved 132 pickup seconds. Updated the example to 30071 instead of 30072. It still unlocks the same unique pair. Independent checks now verify optimal cost and match count in every toggle state. Total pickup seconds go from 7,756 to 8,276. The increment is 520.

## 19:15:22 UTC · G4 numerical freeze

The 100 CSV, NPZ, JSON, JSONL and gzip files under reports/thickness are listed in THICKNESS_RESULTS.sha256, including the separate schematic development fixture. Its SHA-256 as a manifest is 8d09fca53f2213ac72ca458fb4903bf08d6141d10865a71bb6e28d28f99e1d4d. No further research runs or retuning. The 19:13:36 UI receipt covers the updated weighting and placement caveats, queue cutoff, direct case links and formatted report. Explorer SHA-256 bb62cf20506fbe84fb32cab0bba75128eec02058fb813cd91087828324deb576. The release checker verifies the receipt and all manifests.

At 19:15 UTC the companion sweeps passed at both 390 and 1,150 CSS pixels. Checked four bridge settings against the revised minimum-time example, 1,008 observed counts and 61 clicks, 1,290 scenarios, 1,440 single-car cells and six research sections. No browser console errors or horizontal overflow. The corrected two-driver demonstration uses 260, 421 and 161 seconds. Study files are separate from the earlier split release.

## 19:17:41 UTC · package rehearsal and numerical coverage

Checked the results manifest digest against the 19:15:22 freeze and compared every listed name with the complete staged set of CSV, NPZ, JSON, JSONL and gzip files. Exactly 100 unique paths and no omissions. The full verification command, now including the queue sensitivity, completed at 19:16:28 with a byte-for-byte report tree match.

The initial test package link check compared a macOS temporary /var path with its canonical /private/var counterpart. I normalized the base before checking containment. At 19:17:02 the repeat passed 186 study references in both the source and copied tree. A temporary ZIP passed every SHA-256 check, external unzip integrity testing and an independent manifest pass. Keep the decision and results manifests locked. Only release verification, review fixes and closeout remain. CPU and GPU jobs have ended.

## 19:27:40 UTC · offline payload audit

At 19:28:07 an independent decode of the final explorer matched all 3,063,118 compact outcomes against the raw baseline and event patches. Each of the 3,161 selectable riders has a valid rule and fork combination for all five choices (15,805 combinations). The three distinct worked links resolve to missed riders on the intended rule. This checks the underlying data and link targets. K9 separately exercised 100 browser interactions. Keep the distinction when reporting test coverage. The source is scripts/check_thickness_embedded.py. Numerical inputs and findings remain frozen.

## 19:34:23 UTC · G5 offline verification

Moved the report tree and its UI tests to a separate temporary folder without simulation code or original caches. The relocated K9 browser run passed. The first run used the default mode, which retains the old receipt. Reran with --receipt and confirmed that the new 19:34:23 UTC receipt matches the 19:13:36 UTC receipt in every field except its timestamp. Chrome wrote host display and GPU diagnostics on stderr, but the page error list was empty. The UI hash, five rules, keyboard controls, five direct links and both report section checks all passed. No further model or UI changes are planned before the final review.

## 19:37:40 UTC · manual cadence check

The final review has a separate 19:39:35 slot. At this manual ten-minute check the release staging inventory reported zero changed files among 217, and both frozen numerical and explorer hashes matched their recorded digests. Independently parsed the launch page and six HTML files. All local targets and same-page fragment IDs resolve, with no duplicate static IDs. The release checker also passed all 186 local study references at 19:37:51. Retain the frozen outputs and limit review changes to verified issues.

## 19:39:40 UTC · final review and extraction check

Launched fresh independent read-only Opus review before the deadline, including the six hourly concerns and the revised evidence. No Astra worker active. A fresh ZIP candidate with 217 payload files and one SHA-256 manifest was extracted to a temporary directory without access to project-relative paths. The one-command verification completed from that directory at 19:40:47. The rebuilt report tree compared byte for byte, including the preexisting queue sensitivity and the independent embedded outcome comparison. This checks the saved outputs. Rebuilding original simulations still needs the specified input caches.

## 19:41:21 UTC · release boundaries and coverage

Sixteen launch, report, companion, manifest and packaging files in staging match the workspace by SHA-256. All numerical output files remain covered by the G4 manifest. The simulation cache, raw trips, compiled libraries, local screenshots and temporary verification copies are not release payloads.

All nine ten-minute slots before closeout have timestamped checks, including the manual 19:37 slot. The 18:37:35 check started 41 seconds late at 18:38:16. The 19:07 review ran after the first hour. The separate final review began at 19:39. The original 100-minute deadline is 19:47:35 UTC. No numerical research began after G4.

Not done. We did not access March or April, reconstruct abandoned requests, identify actual fleet sizes, estimate commercial pricing or adoption, or run an arbitrary per-rider live simulation. The offline explorer uses stored rule changes at known fork times. Original input caches are needed for regeneration of the dispatch simulation. All study changes remain uncommitted as planned.

## 19:45:06 UTC · final independent review and G6 release candidate

Opus found no headline arithmetic error and requested a material H2 qualification. Independently divided daily low-group losses by waiting appearances in fragment-days-4000.csv. Day 43 contributed 23/699. The equal-date mean per 100 is 0.238804, or −0.038615 without February 13. Ten dates gained matches. Updated REPORT and PRIORITY to show this sensitivity and retain all 12 dates. H1 was positive on 11 dates per fleet. Clarified the one-car uncertainty, local freeze timestamp and unfinished work. Regenerated the reader and confirmed the new qualification in both sources and read.html. All 186 local reference checks passed. No change to frozen numerical outputs, rule decisions, simulator or explorer. No holdout access.

Release the corrected reader with reproducibility instructions, limitations and manifest. Final archive validation and close time will be recorded in the workspace after sealing to avoid changing the archive itself.

## 19:46:06 UTC · sealed archive reproduced

Release thickness-9cb754af4c69 passed ZIP integrity, all 217 payload hashes and 186 local references at 19:45:15 UTC, 15 seconds after the G6 target. ZIP SHA-256 is 3e8dbfe7d03bec9439471ca1bc558db902143e1006aeef8d69e27b75c8039f37. Extracted the sealed ZIP into a fresh temporary directory. Running bash scripts/thickness_verify.sh from that copy returned zero at 19:46:06 UTC and reproduced every report file byte for byte, including the corrected reader. Removed the disposable extraction and verification copy. Keep this release immutable. This final receipt is workspace-only.

## 19:47:44 UTC · 100-minute closeout

Rechecked the sealed ZIP digest against the release receipt and confirmed the extracted report verification passed. Research stopped at the numerical freeze. Keep the 12-date limits and the inconclusive placement result visible. No additional work launched. March and April remain untouched.
