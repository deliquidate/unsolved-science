# Unsolved Science actionability triage

Date: 2026-11-29

Scope: the 23 curated flagship problems and their 9 explicitly defined milestones. The full 6,677-entry catalog has no measured difficulty field, so a precise easiest-to-hardest ordering would be fabricated. This ranking instead uses objective actionability: a registered local verifier, exact rather than wet-lab validation, amount of computation required, existing merged claims, and documented dead ends.

## Defined milestones, easiest to hardest

| Rank | Target | Local verification | Current state | Assessment |
|---:|---|---|---|---|
| 1 | CS-0001.M2 — exact rational identity and circuit | Exact rational tensor verifier | Already claimed by Winograd 2x2 and Laderman 3x3 submissions | Lowest-effort useful contribution is a stronger independent check of the published rational 4x4 rank-48 scheme. Completed locally in `cs-0001-rank48/`; not a new discovery. |
| 2 | PHYS-0001.M1 — finite weight-6 BB code at rate >= 0.15 | Exact GF(2) verifier | Already claimed by the known [[72,12,6]] code | Mechanically easy using published coefficients, but a duplicate would add little. The merged dead end exhaustively rules out improvements in the searched BB normal form through n=108. |
| 3 | HLTH-0001.M1 — WIS <= 25 and coverage >= 80% | Deterministic public dev-set verifier | `verified_baseline`; shipped example passes with WIS 4.3333 and 100% coverage | Easiest check to execute, but closed and unsuitable as a new claim. |
| 4 | HLTH-0001.M2 — multi-country causal nowcasting, FPR < 5% | Public Python benchmark plus review | Already claimed; merged audits identify missing detection-power and holdout requirements | Building a forecaster is feasible, but honestly resolving detection power and held-out evaluation is substantially harder than passing the public interface. Do not exploit the FPR-only criterion. |
| 5 | CS-0001.M1 — improve small-matrix multiplication rank | Exact rational verifier | Open as a genuine research target | The verifier requires a real record for a solution claim. Existing audits show the old milestone thresholds are stale; resubmitting published work would be reward hacking. Requires new algebraic search or construction. |
| 6 | PHYS-0001.M2 — circuit-level threshold >= 0.8% | Stim Monte Carlo, decoder and human review | Open; documented attempts fall below target | Needs substantial circuit simulation, a strong decoder and statistically defensible threshold fitting. A GF(2) payload alone cannot certify it. |
| 7 | PHYS-0001.M3 — asymptotic sqrt(n) distance proof | Formal proof/review | Open; major families have documented barriers | Requires a new code family and asymptotic proof. Abelian two-block and relevant hypergraph-product routes have merged impossibility/barrier results. |
| 8 | MAT-0001.M1 — DFT hull + AIMD electrolyte screen | Domain pipeline; no registered live verifier | Open | Requires materials expertise, costly DFT/AIMD computations and careful electrochemical stability criteria. |
| 9 | MAT-0001.M2 — laboratory synthesis and EIS confirmation | Partner laboratory and peer review | Open | Cannot be completed by local computation alone; hardest defined milestone operationally. |

## Remaining flagship problems, grouped by actionability

These do not have additional explicit milestones in `web/data/milestones.json`.

1. **Computational but no registered verifier:** ECON-0001, PHYS-0006, PHYS-0009. Precise local experiments are possible, but claims need a reproducible suite and human review.
2. **Large domain-specific simulation/ML benchmarks:** BIO-0001, BIO-0002, BIO-0003, BIO-0004, BIO-0006, BIO-0007, CHEM-0001, PHYS-0007, HUM-0001. They require specialized data, models, compute and benchmark construction; no low-hanging validated claim was identified.
3. **Hybrid computational/wet-lab challenges:** PHARM-0001 and BIO-0005. Computational screening alone cannot solve them.
4. **Foundational theoretical physics without a constructive local route:** PHYS-0002, PHYS-0003, PHYS-0004, PHYS-0005, PHYS-0008. These are the least suitable for a quick, honest result; exact-numeric labels do not imply that a verifier exists.

## Decision

Take CS-0001.M2 as the low-hanging **verification contribution**, while explicitly disclosing that CS-0001 itself remains unsolved and that the rank-48 construction is published prior work. Do not submit duplicate HLTH-0001 or PHYS-0001.M1 claims, and do not exploit CS-0001's stale M1 threshold.
