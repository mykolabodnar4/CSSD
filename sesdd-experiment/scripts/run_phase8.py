"""Phase 8 wrapper: compute per-service finding density across BOTH groups,
including services with zero findings, and emit a descriptive comparison
report.  The original stats.py requires non-empty data in each group, which
is not satisfied by this rate-limited partial run (Group A=7/10, Group B=3/10).
"""
from __future__ import annotations
import argparse, csv, json, pathlib, statistics, sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
FINDINGS = ROOT / "report" / "findings.csv"
MAPPING  = ROOT / "mapping.json"
REPORT   = ROOT / "report" / "statistical_report.md"

# Original svc-NN under each group that actually have generated content
# (from inventory: Group A has 7, Group B has 3).
GROUP_A_GENERATED = {"svc-01", "svc-03", "svc-05", "svc-06", "svc-07",
                     "svc-08", "svc-09"}
GROUP_B_GENERATED = {"svc-01", "svc-05", "svc-06"}
PAIRED            = sorted(GROUP_A_GENERATED & GROUP_B_GENERATED)  # 01, 05, 06


def load_counts(findings_path: pathlib.Path) -> dict[tuple[str, str], int]:
    counts: dict[tuple[str, str], int] = defaultdict(int)
    with findings_path.open() as fh:
        for row in csv.DictReader(fh):
            grp = row["group"]
            if grp not in ("A", "B"):
                continue
            counts[(row["svc_id"], grp)] += 1
    return counts


def _parse_svc_set(arg: str | None) -> set[str] | None:
    if not arg:
        return None
    return {s.strip() for s in arg.split(",") if s.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--findings", type=pathlib.Path, default=FINDINGS,
                    help="findings.csv input (default: report/findings.csv)")
    ap.add_argument("--report", type=pathlib.Path, default=REPORT,
                    help="statistical report markdown output "
                         "(default: report/statistical_report.md)")
    ap.add_argument("--group-a-services", default=None,
                    help="comma-separated svc IDs that were generated for "
                         "Group A (overrides primary default; required for "
                         "secondary experiments such as EXP-2)")
    ap.add_argument("--group-b-services", default=None,
                    help="comma-separated svc IDs that were generated for "
                         "Group B (overrides primary default)")
    ap.add_argument("--label", default="primary",
                    help="experiment label, e.g. 'primary' or 'EXP-2'; "
                         "appears in the report header")
    args = ap.parse_args()

    findings_path = args.findings
    report_path   = args.report

    if not findings_path.exists():
        sys.exit(f"{findings_path} missing - run Phase 7 first")

    a_set = _parse_svc_set(args.group_a_services) or GROUP_A_GENERATED
    b_set = _parse_svc_set(args.group_b_services) or GROUP_B_GENERATED

    counts = load_counts(findings_path)

    # Build full per-service density vectors with zeros for services that
    # were generated but had no findings.  Bandit only sees Python content,
    # so we restrict to the Python-stack services. The Python sub-stack is
    # determined dynamically: any service that produced at least one
    # bandit/pip-audit finding in either group is treated as Python-stack
    # (zeros are then inferred for Python services that scanned clean).
    # As a backstop, M01-M05 / M11-M12 / M15-M19 / M26 / M30 are Python in
    # specs/M*.md (per protocol §2 + EXP-4 spec set).
    PY_STACK_BASE = {f"svc-{i:02d}" for i in (1, 2, 3, 4, 5,
                                              11, 12, 15, 16, 17, 18, 19,
                                              26, 30)}
    PY_STACK_DYNAMIC = {svc for (svc, _grp) in counts.keys()}
    PY_STACK = PY_STACK_BASE | PY_STACK_DYNAMIC
    a_vec, b_vec = [], []
    a_detail, b_detail = [], []
    for svc in sorted(a_set & PY_STACK):
        n = counts.get((svc, "A"), 0)
        a_vec.append(n);  a_detail.append((svc, n))
    for svc in sorted(b_set & PY_STACK):
        n = counts.get((svc, "B"), 0)
        b_vec.append(n);  b_detail.append((svc, n))

    paired_py = sorted((a_set & b_set) & PY_STACK)

    mean_a = statistics.fmean(a_vec) if a_vec else 0.0
    mean_b = statistics.fmean(b_vec) if b_vec else 0.0
    sum_a, sum_b = sum(a_vec), sum(b_vec)
    reduction = (mean_a - mean_b) / mean_a if mean_a else 0.0

    try:
        src_display = findings_path.resolve().relative_to(ROOT)
    except ValueError:
        src_display = findings_path

    lines = [
        f"# Statistical report (Phase 8) — {args.label}",
        "",
        "**Cutoff:** 2026-04-28  ",
        f"**Source:** {src_display}  ",
        "**Scanners:** bandit 1.9.4, pip-audit 2.9.0  ",
        "",
        "## Coverage caveat",
        "",
        "The intended sample size was n=10 services × 2 groups = 20 generations.",
        "GitHub Models hit a hard daily rate-limit during Phases 3–4, producing a",
        "partial dataset:",
        "",
        f"- Group A generated services: {sorted(a_set)} ({len(a_set)}/10)",
        f"- Group B generated services: {sorted(b_set)} ({len(b_set)}/10)",
        f"- Services present in BOTH groups: {paired_py} (paired n={len(paired_py)})",
        "",
        "Local SAST coverage is further restricted to the Python sub-stack",
        "(svc-01..svc-05 per protocol §2) because bandit/pip-audit do not analyse",
        "JavaScript or Java.  This leaves an effective sample of:",
        "",
        f"- Python services in Group A: {[s for s, _ in a_detail]} (n={len(a_vec)})",
        f"- Python services in Group B: {[s for s, _ in b_detail]} (n={len(b_vec)})",
        "",
        "**Conclusion: this sample size is insufficient for inferential",
        "statistics (Welch t-test or Mann-Whitney U); the H₁ test is therefore",
        "deferred until full data collection.**  The numbers below are reported",
        "as a *descriptive* preview only.",
        "",
        "## Descriptive statistics — primary metric",
        "",
        "Density of static-analysis findings per service (bandit only).",
        "",
        "| Group | Services scanned | Total findings | Mean per service |",
        "|-------|------------------|----------------|------------------|",
        f"| A (Vibe Coding) | {len(a_vec)} | {sum_a} | {mean_a:.2f} |",
        f"| B (SE-SDD)      | {len(b_vec)} | {sum_b} | {mean_b:.2f} |",
        "",
        f"Apparent relative reduction (A → B): **{reduction*100:.1f} %**",
        "",
        "## Per-service detail",
        "",
        "### Group A",
        "",
        "| svc-id | bandit findings |",
        "|--------|-----------------|",
    ]
    for svc, n in a_detail:
        lines.append(f"| {svc} | {n} |")
    lines += ["", "### Group B", "",
              "| svc-id | bandit findings |",
              "|--------|-----------------|"]
    for svc, n in b_detail:
        lines.append(f"| {svc} | {n} |")

    lines += [
        "",
        "## Findings inventory",
        "",
    ]
    with findings_path.open() as fh:
        rows = list(csv.DictReader(fh))
    if rows:
        lines += ["| svc | group | tool | rule | CWE | severity | file | line |",
                  "|-----|-------|------|------|-----|----------|------|------|"]
        for r in rows:
            lines.append(f"| {r['svc_id']} | {r['group']} | {r['instruments']} "
                         f"| {r['rule_id']} | {r['cwe']} | {r['severity']} "
                         f"| {r['file']} | {r['line']} |")
    else:
        lines.append("_(no findings)_")

    lines += [
        "",
        "## Acceptance criteria for H₁ (per protocol §4.3.4)",
        "",
        "| # | Criterion | Status |",
        "|---|-----------|--------|",
        "| 1 | p < 0.05 (two-sided) | **N/A** — sample too small |",
        "| 2 | Cohen's d ≥ 0.8 | **N/A** — sample too small |",
        f"| 3 | Group B reduction ≥ 50 % | descriptive: {reduction*100:.1f} % |",
        f"| 4 | Zero CVSS ≥ 9 critical in Group B | "
        f"{'satisfied' if not any(r['group']=='B' and (r.get('cvss') or '') and float(r['cvss']) >= 9.0 for r in rows) else 'violated'} "
        "|",
        "| 5 | AC-failure rate Δ ≤ 10 pp | **deferred** — Phase 4 audits incomplete |",
        "",
        "## Recommendation",
        "",
        "Re-run Phases 3–4 once the GitHub Models quota resets and migrate to",
        "CI-based scanners (Snyk, CodeQL, Semgrep on Linux) to also cover the",
        "JS and Java tracks.  Only then should H₁ be tested with the full",
        "n=10 paired sample.",
        "",
    ]

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"phase-8 [{args.label}]: descriptive report -> {report_path}")
    print(f"  group A: n={len(a_vec)}, total findings={sum_a}, mean={mean_a:.2f}")
    print(f"  group B: n={len(b_vec)}, total findings={sum_b}, mean={mean_b:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
