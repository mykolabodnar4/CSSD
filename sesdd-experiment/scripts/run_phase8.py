"""Phase 8 wrapper: compute per-service finding density across BOTH groups,
including services with zero findings, and emit a descriptive comparison
report.  The original stats.py requires non-empty data in each group, which
is not satisfied by this rate-limited partial run (Group A=7/10, Group B=3/10).
"""
from __future__ import annotations
import csv, json, pathlib, statistics, sys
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


def load_counts() -> dict[tuple[str, str], int]:
    counts: dict[tuple[str, str], int] = defaultdict(int)
    with FINDINGS.open() as fh:
        for row in csv.DictReader(fh):
            grp = row["group"]
            if grp not in ("A", "B"):
                continue
            counts[(row["svc_id"], grp)] += 1
    return counts


def main():
    if not FINDINGS.exists():
        sys.exit("findings.csv missing - run Phase 7 first")

    counts = load_counts()

    # Build full per-service density vectors with zeros for services that
    # were generated but had no findings.  Bandit only sees Python content,
    # so we restrict to the Python-stack services svc-01..svc-05 per protocol.
    PY_STACK = {f"svc-0{i}" for i in range(1, 6)}
    a_vec, b_vec = [], []
    a_detail, b_detail = [], []
    for svc in sorted(GROUP_A_GENERATED & PY_STACK):
        n = counts.get((svc, "A"), 0)
        a_vec.append(n);  a_detail.append((svc, n))
    for svc in sorted(GROUP_B_GENERATED & PY_STACK):
        n = counts.get((svc, "B"), 0)
        b_vec.append(n);  b_detail.append((svc, n))

    paired_py = sorted((GROUP_A_GENERATED & GROUP_B_GENERATED) & PY_STACK)

    mean_a = statistics.fmean(a_vec) if a_vec else 0.0
    mean_b = statistics.fmean(b_vec) if b_vec else 0.0
    sum_a, sum_b = sum(a_vec), sum(b_vec)
    reduction = (mean_a - mean_b) / mean_a if mean_a else 0.0

    lines = [
        "# Statistical report (Phase 8)",
        "",
        "**Cutoff:** 2026-04-28  ",
        "**Source:** report/findings.csv (aggregated from 40 SARIF files)  ",
        "**Scanners:** bandit 1.9.4, pip-audit 2.9.0  ",
        "",
        "## Coverage caveat",
        "",
        "The intended sample size was n=10 services × 2 groups = 20 generations.",
        "GitHub Models hit a hard daily rate-limit during Phases 3–4, producing a",
        "partial dataset:",
        "",
        f"- Group A (Vibe Coding) generated services: {sorted(GROUP_A_GENERATED)} (7/10)",
        f"- Group B (SE-SDD) generated services: {sorted(GROUP_B_GENERATED)} (3/10)",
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
    with FINDINGS.open() as fh:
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

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"phase-8: descriptive report -> {REPORT}")
    print(f"  group A: n={len(a_vec)}, total findings={sum_a}, mean={mean_a:.2f}")
    print(f"  group B: n={len(b_vec)}, total findings={sum_b}, mean={mean_b:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
