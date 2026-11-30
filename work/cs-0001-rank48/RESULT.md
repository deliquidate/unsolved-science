# CS-0001.M2: exact rational 4x4 rank-48 verification

## Result

The published Dumas–Pernet–Sedoglavic 4x4 matrix-multiplication decomposition was parsed directly from the first-party FMM catalogue source and converted to the repository's `(U,V,W)` convention.

Local results:

- 48 triads parsed.
- All 4,096 tensor coordinates checked with `fractions.Fraction`: **0 mismatches**.
- 12 additional exact random integer matrix-product checks passed.
- Repository verifier: `exact_identity_verified: true`, `rank: 48`, `record_status: matches_best_known`, `mismatches: 0`.
- Downloaded and offline-source runs produce byte-identical payloads with SHA-256 `842dfcc0ec6d9a7371e432fcda97bc6d213eab2c150613ef091a9d80d32a62e9`.
- No conflicting open PR mentioning CS-0001 or rank 48 was found among the 15 open PRs fetched on 2026-11-29.

## Scope and honesty

This is an independent exact verification of **published prior work**, not a new algorithm or a solution of CS-0001. It matches the current best-known rank over Q; it does not beat it. The coefficients include negative powers of two, so this artifact makes no claim for characteristic 2 or rings where 2 is not invertible. The reported direct circuit operation counts are unoptimized tensor-circuit counts and are not claimed to be minimal.

CS-0001.M2 already has merged Winograd 2x2 and Laderman 3x3 claims. A submission should therefore use the repository's `supersedes`/human-review path rather than pretend the milestone is unclaimed. The 4x4 rank-48 artifact is a stronger exact verification in matrix size and matches the best-known rank for that shape, but maintainers decide whether it supersedes an earlier claim.

## Reproduce

From the repository root:

```bash
python work/cs-0001-rank48/build_and_verify.py
python tools/unsolved.py verify CS-0001 work/cs-0001-rank48/rank48.json
```

For an offline run with the pinned source file:

```bash
python work/cs-0001-rank48/build_and_verify.py --source /path/to/4x4x4_tensor.mpl.bz2
```

The script checks the compressed source SHA-256 before parsing:

`5e6c6488e9982961d8d476dcc09972ce7de7a74a1deb0c913fbd309679ba2c49`

## Files

- `build_and_verify.py`: standard-library-only downloader/parser and independent exact checker.
- `rank48.json`: repository verifier input, including provenance and computed direct-circuit counts.
- `verification_report.json`: independent check metrics and payload digest.

## Sources

- Dumas, Pernet and Sedoglavic, *A non-commutative algorithm for multiplying 4x4 matrices using 48 non-complex multiplications*: https://arxiv.org/abs/2506.13242
- First-party tensor artifact and algorithm description: https://fmm.univ-lille.fr/4x4x4.html
- Pinned tensor file: https://fmm.univ-lille.fr/4x4x4_tensor.mpl.bz2
