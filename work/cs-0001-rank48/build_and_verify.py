#!/usr/bin/env python3
"""Reproduce and independently check the published rational 4x4 rank-48 scheme.

This is an exact verification of prior work, not a new matrix-multiplication
algorithm. Source: Dumas, Pernet and Sedoglavic (2025), arXiv:2506.13242,
as distributed by the FMM catalogue. The scheme uses rational coefficients
with powers of two in their denominators, so no claim is made for rings in
which 2 is not invertible.

The Maple source computes
  C = sum_r tr(U_r^T A) tr(V_r^T B) W_r^T.
The Unsolved Science verifier instead expects W_r[e][f] to multiply C[e][f],
so this script transposes each source W matrix.

Usage:
  python build_and_verify.py
  python build_and_verify.py --source 4x4x4_tensor.mpl.bz2

Without --source, the first-party file is downloaded and checked against a
pinned SHA-256 digest. Only the Python standard library is used. The script
writes rank48.json (verifier input) and verification_report.json beside the
output payload, and exits nonzero on any mismatch.
"""

from __future__ import annotations

import argparse
import bz2
from fractions import Fraction
import hashlib
import json
import pathlib
import random
import re
import urllib.request

SOURCE_URL = "https://fmm.univ-lille.fr/4x4x4_tensor.mpl.bz2"
SOURCE_BZ2_SHA256 = "5e6c6488e9982961d8d476dcc09972ce7de7a74a1deb0c913fbd309679ba2c49"
TRIAD_RE = re.compile(
    r"Triad\(\[Matrix\(4, 4, (\[\[.*?\]\])\), "
    r"Matrix\(4, 4, (\[\[.*?\]\])\), "
    r"Matrix\(4, 4, (\[\[.*?\]\])\)\]\)",
    re.DOTALL,
)


def load_source(source: pathlib.Path | None) -> tuple[str, str]:
    if source is None:
        with urllib.request.urlopen(SOURCE_URL, timeout=30) as response:
            compressed = response.read()
    else:
        compressed = source.read_bytes()
    digest = hashlib.sha256(compressed).hexdigest()
    if digest != SOURCE_BZ2_SHA256:
        raise ValueError(f"source SHA-256 mismatch: got {digest}, expected {SOURCE_BZ2_SHA256}")
    return bz2.decompress(compressed).decode("utf-8"), digest


def parse_matrix(text: str) -> list[list[int | str]]:
    # Maple rationals such as 1/4 become JSON strings accepted by Fraction
    # and by the repository verifier. Integers remain integers.
    matrix = json.loads(re.sub(r"(-?\d+/\d+)", r'"\1"', text))
    if len(matrix) != 4 or any(len(row) != 4 for row in matrix):
        raise ValueError("source contains a non-4x4 matrix")
    return matrix


def parse_triads(source: str) -> tuple[list, list, list]:
    matches = TRIAD_RE.findall(source)
    if len(matches) != 48:
        raise ValueError(f"expected 48 triads, parsed {len(matches)}")
    U, V, W = [], [], []
    for u_text, v_text, w_text in matches:
        u, v, w = (parse_matrix(text) for text in (u_text, v_text, w_text))
        U.append(u)
        V.append(v)
        W.append([list(row) for row in zip(*w)])  # Maple W^T -> verifier W
    return U, V, W


def frac(value: int | str) -> Fraction:
    return Fraction(value)


def exact_tensor_check(U: list, V: list, W: list) -> int:
    """Check every one of the 4^6 tensor coordinates with exact rationals."""
    Uf = [[[frac(x) for x in row] for row in matrix] for matrix in U]
    Vf = [[[frac(x) for x in row] for row in matrix] for matrix in V]
    Wf = [[[frac(x) for x in row] for row in matrix] for matrix in W]
    equations = 0
    for a in range(4):
        for b in range(4):
            for c in range(4):
                for d in range(4):
                    for e in range(4):
                        for f in range(4):
                            actual = sum(
                                (Uf[r][a][b] * Vf[r][c][d] * Wf[r][e][f] for r in range(48)),
                                Fraction(0),
                            )
                            expected = Fraction(int(a == e and b == c and d == f))
                            if actual != expected:
                                raise AssertionError(
                                    f"tensor mismatch at {(a, b, c, d, e, f)}: "
                                    f"expected {expected}, got {actual}"
                                )
                            equations += 1
    return equations


def random_matrix_check(U: list, V: list, W: list, trials: int = 12) -> int:
    """Independent end-to-end sanity check on exact random integer matrices."""
    rng = random.Random(0x4A4)
    for _ in range(trials):
        A = [[rng.randint(-5, 5) for _ in range(4)] for _ in range(4)]
        B = [[rng.randint(-5, 5) for _ in range(4)] for _ in range(4)]
        expected = [
            [sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)]
            for i in range(4)
        ]
        actual = [[Fraction(0) for _ in range(4)] for _ in range(4)]
        for r in range(48):
            left = sum(
                frac(U[r][i][j]) * A[i][j] for i in range(4) for j in range(4)
            )
            right = sum(
                frac(V[r][i][j]) * B[i][j] for i in range(4) for j in range(4)
            )
            for i in range(4):
                for j in range(4):
                    actual[i][j] += left * right * frac(W[r][i][j])
        if actual != [[Fraction(x) for x in row] for row in expected]:
            raise AssertionError("random matrix-product sanity check failed")
    return trials


def direct_circuit_counts(U: list, V: list, W: list) -> dict[str, int]:
    """Counts for the unoptimized tensor circuit; no minimality claim."""
    u_terms = [sum(x != 0 for row in matrix for x in row) for matrix in U]
    v_terms = [sum(x != 0 for row in matrix for x in row) for matrix in V]
    output_terms = [
        sum(W[r][i][j] != 0 for r in range(48))
        for i in range(4)
        for j in range(4)
    ]
    additions_u = sum(max(0, count - 1) for count in u_terms)
    additions_v = sum(max(0, count - 1) for count in v_terms)
    additions_output = sum(max(0, count - 1) for count in output_terms)
    return {
        "bilinear_multiplications": 48,
        "additions_forming_U": additions_u,
        "additions_forming_V": additions_v,
        "additions_accumulating_output": additions_output,
        "additions_total_unoptimized": additions_u + additions_v + additions_output,
        "U_nonzero_entries": sum(u_terms),
        "V_nonzero_entries": sum(v_terms),
        "W_nonzero_entries": sum(output_terms),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=pathlib.Path, help="pinned local .mpl.bz2 source")
    parser.add_argument("--output", type=pathlib.Path, default=pathlib.Path(__file__).with_name("rank48.json"))
    args = parser.parse_args()

    source, source_digest = load_source(args.source)
    U, V, W = parse_triads(source)
    equations = exact_tensor_check(U, V, W)
    trials = random_matrix_check(U, V, W)
    counts = direct_circuit_counts(U, V, W)
    payload = {
        "name": "Dumas-Pernet-Sedoglavic rational 4x4 rank 48 (2025), exact FMM tensor conversion",
        "m": 4,
        "k": 4,
        "n": 4,
        "U": U,
        "V": V,
        "W": W,
        "provenance": {
            "source_url": SOURCE_URL,
            "source_bz2_sha256": source_digest,
            "conversion": "Parsed 48 Maple triads; transposed each W to match the verifier convention.",
            "novelty": "Independent exact verification of a published scheme; not a new rank record.",
            "coefficient_scope": "Rational coefficients; requires 2 to be invertible.",
        },
        "direct_unoptimized_circuit_counts": counts,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    payload_digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    report = {
        "problem_id": "CS-0001",
        "milestone_id": "CS-0001.M2",
        "source_url": SOURCE_URL,
        "source_bz2_sha256": source_digest,
        "triads_parsed": 48,
        "tensor_equations_checked_exactly": equations,
        "tensor_mismatches": 0,
        "random_integer_matrix_checks_passed": trials,
        "floating_point_used": False,
        "direct_unoptimized_circuit_counts": counts,
        "payload_sha256": payload_digest,
        "new_rank_record_claimed": False,
        "characteristic_2_claimed": False,
    }
    report_path = args.output.with_name("verification_report.json")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"Wrote {args.output}")
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()
