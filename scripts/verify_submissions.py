#!/usr/bin/env python3
"""Verify contributor submissions exactly like CI does.

Modes
  python scripts/verify_submissions.py                 every file under submissions/ (push / local)
  python scripts/verify_submissions.py --base origin/main
                                                       only files added or modified vs that ref (PRs)
  python scripts/verify_submissions.py path/a.json ... explicit files

For every submission file it checks: folder layout and file name, JSON schema
(schemas/submission.schema.json or schemas/graveyard-entry.schema.json), that the
problem_id (and milestone_id) exist, that referenced artifacts exist inside artifacts/,
and, when the problem has a machine verifier registered in tools/unsolved.py, it RUNS
that verifier on the contributor's own payload. "solution" claims must also reach
record_status == "new_record" when the verifier reports one.

In --base mode, verifier scripts are taken from the base ref, so a pull request cannot
weaken a verifier and pass with it in the same PR. PRs that touch verification
infrastructure are flagged for maintainer review.

Exit code 1 if any submission fails. Contributions that a machine cannot fully judge
(spec audits, reductions, dead ends, proofs, problems without verifiers) pass the
automatic checks but are listed as "needs human review".
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import claim_guard  # noqa: E402
import submission_lib as sl  # noqa: E402
from unsolved import VERIFIER_MAP  # noqa: E402

INFRA_PREFIXES = ("verifiers/", "tools/", "scripts/", "schemas/", ".github/")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def changed_files(base: str) -> list[str]:
    try:
        out = git("diff", "--name-only", "--diff-filter=AMR", f"{base}...HEAD")
    except subprocess.CalledProcessError:
        out = git("diff", "--name-only", "--diff-filter=AMR", base, "HEAD")
    return [line.strip() for line in out.splitlines() if line.strip()]


class BaseRefVerifiers:
    """Resolve verifier scripts from the base ref (fallback: working tree, flagged)."""

    def __init__(self, base: str | None):
        self.base = base
        self.tmp = tempfile.TemporaryDirectory() if base else None
        self.notes: list[str] = []

    def __call__(self, pid: str) -> pathlib.Path | None:
        script = VERIFIER_MAP.get(pid.upper())
        if not script or not script.exists():
            return None
        if not self.base:
            return script
        relpath = script.relative_to(ROOT).as_posix()
        try:
            content = subprocess.run(["git", "show", f"{self.base}:{relpath}"], cwd=ROOT,
                                     capture_output=True, check=True).stdout
        except subprocess.CalledProcessError:
            self.notes.append(f"{relpath} is new in this PR: ran the PR version, maintainer must review it")
            return script
        out = pathlib.Path(self.tmp.name) / relpath  # type: ignore[union-attr]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(content)
        return out


def find_duplicates(results: list[sl.Result], targets: set[str]) -> None:
    """Fail a targeted file whose payload duplicates an earlier (or untouched) submission."""
    every = {sl.rel(p): p for p in sl.all_submission_files()}
    seen: dict[str, str] = {}
    for path in sorted(every):
        if path in targets:
            continue
        try:
            data = json.loads(every[path].read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("payload") is not None:
                seen.setdefault(sl.sha256_hex(sl.canonical_json(data["payload"])), path)
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass
    for r in sorted(results, key=lambda x: x.path):
        if r.payload_sha256 and r.contribution_type in sl.MACHINE_CHECKED_TYPES:
            other = seen.get(r.payload_sha256)
            if other and other != r.path:
                r.fail(f"payload is identical to {other} (duplicate claim)")
            else:
                seen.setdefault(r.payload_sha256, r.path)


def apply_claim_guard(results: list[sl.Result]) -> None:
    """First-verified-wins guard (PR / explicit mode): compare each new file with the
    submissions already on main. Merged history is never re-judged."""
    targets = {r.path for r in results}
    existing = claim_guard.load_existing((sl.rel(p), p) for p in sl.all_submission_files() if sl.rel(p) not in targets)
    accepted: list[tuple[str, dict]] = []
    for r in sorted(results, key=lambda x: x.path):
        if not r.data or "/solutions/" not in f"/{r.path}":
            continue
        errors, review = claim_guard.check(r.path, r.data, existing + accepted)
        for e in errors:
            r.fail(e)
        r.human_review += review
        if not errors:
            accepted.append((r.path, r.data))


def write_summary(results: list[sl.Result], notes: list[str]) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    lines = ["## Submission verification", "", "| Result | File | Type | Verifier | Human review |", "|---|---|---|---|---|"]
    for r in results:
        rep = r.verifier_report or {}
        ver = rep.get("record_status") or ("pass" if r.verifier_report and r.ok else "n/a")
        lines.append(f"| {'PASS' if r.ok else 'FAIL'} | `{r.path}` | {r.contribution_type} | {ver} | {'; '.join(r.human_review) or '-'} |")
        for e in r.errors:
            lines.append(f"|  | ↳ {e} | | | |")
    if notes:
        lines += ["", "### Maintainer attention", *[f"- {n}" for n in notes]]
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--base", help="git ref to diff against (pull request mode)")
    ap.add_argument("--json", help="write a machine-readable report here")
    args = ap.parse_args()

    notes: list[str] = []
    if args.files:
        targets = [pathlib.Path(f).resolve() for f in args.files]
    elif args.base:
        changed = changed_files(args.base)
        infra = sorted(f for f in changed if f.startswith(INFRA_PREFIXES))
        if infra:
            notes.append("PR modifies verification infrastructure (maintainer must review): " + ", ".join(infra))
        targets = []
        for f in changed:
            p = (ROOT / f).resolve()
            if f.startswith("submissions/") and f.endswith(".json"):
                if sl.is_submission_file(p):
                    targets.append(p)
                elif "/artifacts/" not in f:
                    targets.append(p)  # misplaced JSON: reported as a layout error
    else:
        targets = sl.all_submission_files()

    resolver = BaseRefVerifiers(args.base if not args.files else None)
    results = [sl.check_submission(p, resolver) for p in targets]
    find_duplicates(results, {r.path for r in results})
    if args.base or args.files:
        apply_claim_guard(results)
    notes += resolver.notes

    mode = f"diff vs {args.base}" if args.base and not args.files else ("explicit files" if args.files else "all submissions")
    print(f"Submission verification ({mode}): {len(results)} file(s)")
    for r in results:
        print(f"[{'PASS' if r.ok else 'FAIL'}] {r.path} ({r.contribution_type})")
        for e in r.errors:
            print(f"   x {e}")
            if os.environ.get("GITHUB_ACTIONS"):
                print(f"::error file={r.path}::{e}")
        for h in r.human_review:
            print(f"   ~ needs human review: {h}")
        if r.verifier_report:
            rep = r.verifier_report
            keys = ("record_status", "rank", "best_known_rank_Q", "best_known_rank_Z", "coefficient_ring", "ring_record_status", "q_record_status", "code_parameters", "distance_status", "mean_wis", "benchmark_mode")
            print("   verifier: " + json.dumps({k: rep[k] for k in keys if k in rep}, ensure_ascii=False))
    for n in notes:
        print(f"! {n}")
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::warning::{n}")

    failed = [r for r in results if not r.ok]
    review = [r for r in results if r.ok and r.human_review]
    print(f"Summary: {len(results) - len(failed)} passed, {len(failed)} failed, {len(review)} need human review")
    write_summary(results, notes)
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps([{
            "path": r.path, "ok": r.ok, "type": r.contribution_type, "errors": r.errors,
            "human_review": r.human_review, "verifier_report": r.verifier_report,
        } for r in results], indent=2, ensure_ascii=False), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
