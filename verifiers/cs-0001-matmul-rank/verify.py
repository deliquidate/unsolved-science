#!/usr/bin/env python3
"""
Tier 1 verifier (exact / symbolic) - CS-0001: fast small-matrix multiplication.

Checks, in EXACT rational arithmetic (fractions.Fraction, no floating point), that a
tensor decomposition (U, V, W) of rank R computes the product of an (M x K) matrix by a
(K x N) matrix:
    sum_r U[r][a][b] * V[r][c][d] * W[r][e][f] == [a == e] * [b == c] * [d == f]
Entries may be integers, decimals or rational strings such as "1/2".

It then classifies the coefficients by ring and compares R with the best rank
known for that ring:
    coefficient_ring  "Z" if every coefficient is an integer (valid over every
                      commutative ring), else "Q" with the denominators and the
                      primes that must be invertible reported
    ring_record_status  comparison against BEST_KNOWN_RANK_Z (integer-coefficient
                      records); "not_ring_valid" when the coefficients are not integers
    q_record_status     comparison against BEST_KNOWN_RANK_Q (rational records)
    record_status       the governing status: the ring comparison. A "solution"
                      claim must beat the best known INTEGER-coefficient rank, so a
                      Q-only scheme can never be a "new_record" here, even if it
                      beats the Q table (that is reported separately as
                      q_record_status, for milestone claims under the Q clause).
    new_record          R is strictly below the best known rank for the ring
    matches_best_known  R equals the best known rank for the ring
    baseline_valid      valid decomposition, but R is above the best known rank
    no_benchmark_on_file valid, but no best-known value is recorded for this shape
    not_ring_valid      the coefficients are not integers, so this is not a
                      ring record at all (identity may still be verified over Q)
Exit code 0 means the identity holds exactly; the record status is informational and
is enforced by scripts/verify_submissions.py for "solution" claims.

Usage:
  python verifiers/cs-0001-matmul-rank/verify.py verifiers/cs-0001-matmul-rank/example_strassen_2x2.json
"""
from __future__ import annotations

import fractions
import json
import pathlib
import sys
from typing import Any

# Best known upper bounds on the rank over Q (snapshot, Nov 2026; Sedoglavic FMM catalogue).
# (2,2,2)=7 is proven optimal; the others are upper bounds, not proven ranks.
# NOTE (spec fix 2026-11-30): the 6x6 = 153 scheme is Moosbauer-Poole's, not the
# catalogue's own (the catalogue aggregates it); the 4x4 = 48 rational form needs 1/2
# and AlphaEvolve found rank 48 first, over C (Novikov et al. 2025).
BEST_KNOWN_RANK_Q: dict[tuple[int, int, int], dict[str, Any]] = {
    (2, 2, 2): {"rank": 7, "source": "Strassen 1969 (optimal: Winograd 1971)"},
    (3, 3, 3): {"rank": 23, "source": "Laderman 1976"},
    (4, 4, 4): {"rank": 48, "source": "Dumas-Pernet-Sedoglavic 2025 (rational form of the AlphaEvolve scheme; AlphaEvolve found rank 48 first, over C, Novikov et al. 2025; rational form needs 1/2)"},
    (5, 5, 5): {"rank": 93, "source": "Moosbauer-Poole 2025, arXiv:2502.04514"},
    (6, 6, 6): {"rank": 153, "source": "Moosbauer-Poole 2025, arXiv:2502.04514"},
}

# Best known upper bounds on the rank over Z, i.e. with INTEGER coefficients
# (valid over every commutative ring). The 4x4 = 49 entry is two Strassen recursions;
# the 5x5 = 93 and 6x6 = 153 schemes were lifted to integer coefficients by
# Moosbauer-Poole (arXiv:2502.04514). The 3x3 = 23 Laderman scheme has coefficients
# in {-1, 0, 1}. Characteristic 2 is NOT a separate entry here on purpose: 4x4
# rank 47 is already known in characteristic 2 (Fawzi et al. 2022), so a "rings
# where 2 is not invertible" table would be wrong as stated; the ring table is the
# integer-coefficient table.
BEST_KNOWN_RANK_Z: dict[tuple[int, int, int], dict[str, Any]] = {
    (2, 2, 2): {"rank": 7, "source": "Strassen 1969 (optimal: Winograd 1971)"},
    (3, 3, 3): {"rank": 23, "source": "Laderman 1976 (integer coefficients)"},
    (4, 4, 4): {"rank": 49, "source": "Two Strassen recursions (integer coefficients)"},
    (5, 5, 5): {"rank": 93, "source": "Moosbauer-Poole 2025, arXiv:2502.04514 (integer-liftable)"},
    (6, 6, 6): {"rank": 153, "source": "Moosbauer-Poole 2025, arXiv:2502.04514 (integer-liftable)"},
}
MAX_DIM = 8
MAX_RANK = 600


def to_frac(val: Any) -> fractions.Fraction:
    if isinstance(val, bool):
        raise ValueError("booleans are not valid coefficients")
    return fractions.Fraction(str(val))


def _matrix(mat: Any, rows: int, cols: int, label: str) -> list[list[fractions.Fraction]]:
    if not isinstance(mat, list) or len(mat) != rows or any(not isinstance(r, list) or len(r) != cols for r in mat):
        raise ValueError(f"{label} must be a {rows}x{cols} matrix")
    return [[to_frac(v) for v in r] for r in mat]


def verify_tensor_decomposition(payload: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    try:
        M, K, N = int(payload["m"]), int(payload["k"]), int(payload["n"])
        U, V, W = payload["U"], payload["V"], payload["W"]
        if not (1 <= M <= MAX_DIM and 1 <= K <= MAX_DIM and 1 <= N <= MAX_DIM):
            raise ValueError(f"dimensions must be between 1 and {MAX_DIM}")
        if not (isinstance(U, list) and isinstance(V, list) and isinstance(W, list)):
            raise ValueError("U, V and W must be lists")
        if not (len(U) == len(V) == len(W)) or len(U) == 0:
            raise ValueError("U, V and W must have the same rank R > 0")
        R = len(U)
        if R > MAX_RANK:
            raise ValueError(f"rank above {MAX_RANK} is not accepted")
        Uf = [_matrix(U[r], M, K, f"U[{r}]") for r in range(R)]
        Vf = [_matrix(V[r], K, N, f"V[{r}]") for r in range(R)]
        Wf = [_matrix(W[r], M, N, f"W[{r}]") for r in range(R)]
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        return False, {"problem_id": "CS-0001", "error": f"malformed payload: {exc}", "exact_identity_verified": False}

    # Accumulate the tensor sum_r U_r (x) V_r (x) W_r over non-zero entries only (exact).
    acc: dict[tuple[int, ...], fractions.Fraction] = {}
    for r in range(R):
        u_nz = [(a, b, x) for a in range(M) for b in range(K) if (x := Uf[r][a][b])]
        v_nz = [(c, d, y) for c in range(K) for d in range(N) if (y := Vf[r][c][d])]
        w_nz = [(e, f, z) for e in range(M) for f in range(N) if (z := Wf[r][e][f])]
        for a, b, x in u_nz:
            for c, d, y in v_nz:
                xy = x * y
                for e, f, z in w_nz:
                    key = (a, b, c, d, e, f)
                    acc[key] = acc.get(key, fractions.Fraction(0)) + xy * z

    target = {(a, b, b, d, a, d) for a in range(M) for b in range(K) for d in range(N)}
    mismatches = 0
    first_mismatch = None
    for key in sorted(set(acc) | target):
        expected = fractions.Fraction(1 if key in target else 0)
        actual = acc.get(key, fractions.Fraction(0))
        if actual != expected:
            mismatches += 1
            if first_mismatch is None:
                first_mismatch = {"indices": list(key), "expected": str(expected), "actual": str(actual)}

    ok = mismatches == 0
    naive_rank = M * K * N
    best_q = BEST_KNOWN_RANK_Q.get((M, K, N))
    best_z = BEST_KNOWN_RANK_Z.get((M, K, N))

    # Coefficient-ring classification: integer coefficients iff every denominator is 1.
    # (The identity itself is still checked exactly over Q: with integer coefficients
    # that is equivalent to checking it over Z, since the target tensor has integer
    # entries. No separate Z identity check is needed.)
    denominators = sorted({f.denominator for mats in (Uf, Vf, Wf) for mat in mats for row in mat for f in row if f.denominator != 1})
    coefficient_ring = "Z" if not denominators else "Q"
    primes_requiring_inversion = sorted({p for d in denominators for p in _prime_factors(d)})

    def _status(rank: int, best: dict[str, Any] | None) -> str:
        if not ok:
            return "invalid"
        if best is None:
            return "no_benchmark_on_file"
        if rank < best["rank"]:
            return "new_record"
        if rank == best["rank"]:
            return "matches_best_known"
        return "baseline_valid"

    q_status = _status(R, best_q)
    ring_status = _status(R, best_z) if coefficient_ring == "Z" else "not_ring_valid"
    # Governing status: the ring comparison. A Q-only scheme is never a "new_record"
    # here, so a "solution" claim (full bounty) cannot be a resubmitted rational
    # scheme; Q records are reported separately as q_record_status for milestone
    # claims under the Q clause, which a maintainer confirms by hand.
    status = ring_status

    report = {
        "problem_id": "CS-0001",
        "adapter": "exact_numeric_verifier",
        "coefficient_field": "Z (exact integers; valid over every commutative ring)" if coefficient_ring == "Z" else "Q (exact rationals)",
        "coefficient_ring": coefficient_ring,
        "denominators": denominators,
        "primes_requiring_inversion": primes_requiring_inversion,
        "dimensions": f"({M}x{K}) * ({K}x{N})",
        "rank": R,
        "naive_rank": naive_rank,
        "beats_naive": R < naive_rank,
        "best_known_rank_Q": best_q["rank"] if best_q else None,
        "best_known_source": best_q["source"] if best_q else None,
        "best_known_rank_Z": best_z["rank"] if best_z else None,
        "best_known_source_Z": best_z["source"] if best_z else None,
        "q_record_status": q_status,
        "ring_record_status": ring_status,
        "record_status": status,
        "exact_identity_verified": ok,
        "mismatches": mismatches,
        "first_mismatch": first_mismatch,
    }
    return ok, report


def _prime_factors(n: int) -> list[int]:
    """Distinct prime factors of n > 1, by trial division (denominators are small)."""
    factors: list[int] = []
    d = 2
    while d * d <= n:
        if n % d == 0:
            factors.append(d)
            while n % d == 0:
                n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        factors.append(n)
    return factors


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python verify.py <submission.json>")
        return 2
    try:
        payload = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"problem_id": "CS-0001", "error": f"cannot read submission: {exc}"}))
        return 1
    if not isinstance(payload, dict):
        print(json.dumps({"problem_id": "CS-0001", "error": "payload must be a JSON object"}))
        return 1
    ok, report = verify_tensor_decomposition(payload)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
