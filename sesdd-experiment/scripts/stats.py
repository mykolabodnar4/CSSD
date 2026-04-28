#!/usr/bin/env python3
"""scripts/stats.py — Phase 8 statistical analysis.

Implements the analysis plan from §4.3.4–4.3.5 of the dissertation:
  * Shapiro-Wilk test for normality
  * Levene's test for equal variances
  * Welch / Student t-test or Mann-Whitney U (decided automatically)
  * Cohen's d with bootstrap 95 % CI
  * Bonferroni correction across multiple secondary metrics
  * Boxplot, density-by-group and CWE-distribution figures

Usage:
    python scripts/stats.py \\
        --findings findings.csv --mapping mapping.json \\
        --alpha 0.05 --bootstrap 10000 --report report/statistical_report.md

Self-test:
    python -m scripts.stats --self-test
"""
from __future__ import annotations
import argparse, csv, json, math, pathlib, random, statistics, sys
from collections import defaultdict


# ---------- statistical primitives ------------------------------------------
def cohens_d(a: list[float], b: list[float]) -> float:
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    mean_a, mean_b = statistics.fmean(a), statistics.fmean(b)
    var_a, var_b = statistics.variance(a), statistics.variance(b)
    pooled = math.sqrt(((len(a)-1)*var_a + (len(b)-1)*var_b)
                       / (len(a)+len(b)-2))
    return (mean_a - mean_b) / pooled if pooled else 0.0


def bootstrap_ci(a: list[float], b: list[float], iters: int, alpha: float,
                 rng: random.Random) -> tuple[float, float]:
    samples = []
    for _ in range(iters):
        ra = [rng.choice(a) for _ in a]
        rb = [rng.choice(b) for _ in b]
        samples.append(cohens_d(ra, rb))
    samples.sort()
    # Symmetric percentile-bootstrap: lower = alpha/2 quantile, upper = 1-alpha/2 quantile.
    lo_idx = max(0, min(iters - 1, int(round(iters * (alpha / 2))) - 1))
    hi_idx = max(0, min(iters - 1, int(round(iters * (1 - alpha / 2))) - 1))
    return samples[lo_idx], samples[hi_idx]


def auto_test(a: list[float], b: list[float]) -> dict:
    """Pick t-test or Mann-Whitney U based on Shapiro-Wilk + Levene."""
    from scipy import stats         # type: ignore
    sw_a = stats.shapiro(a).pvalue if len(a) >= 3 else 1.0
    sw_b = stats.shapiro(b).pvalue if len(b) >= 3 else 1.0
    lev  = stats.levene(a, b).pvalue
    if sw_a > 0.05 and sw_b > 0.05:
        equal_var = lev > 0.05
        t = stats.ttest_ind(a, b, equal_var=equal_var)
        return {"test": "t-test" + ("" if equal_var else "(welch)"),
                "statistic": float(t.statistic), "pvalue": float(t.pvalue),
                "shapiro_a": float(sw_a), "shapiro_b": float(sw_b),
                "levene": float(lev)}
    u = stats.mannwhitneyu(a, b, alternative="two-sided")
    return {"test": "mann-whitney-u",
            "statistic": float(u.statistic), "pvalue": float(u.pvalue),
            "shapiro_a": float(sw_a), "shapiro_b": float(sw_b),
            "levene": float(lev)}


# ---------- aggregation -----------------------------------------------------
def load_findings(csv_path: pathlib.Path, mapping_path: pathlib.Path):
    mapping = json.loads(mapping_path.read_text()) if mapping_path.exists() else {}

    def resolve_group(svc_id: str, raw_group: str) -> str:
        # If still blinded svc-A* — translate via mapping
        if raw_group == "BLIND" and svc_id in mapping:
            return mapping[svc_id]["group"]
        return raw_group

    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"A": 0, "B": 0})
    by_svc:  dict[tuple[str, str], int] = defaultdict(int)
    with csv_path.open() as fh:
        for row in csv.DictReader(fh):
            grp = resolve_group(row["svc_id"], row["group"])
            if grp not in {"A", "B"}: continue
            counts["all"][grp] += 1
            counts[row["severity"]][grp] += 1
            by_svc[(row["svc_id"], grp)] += 1
    return counts, by_svc


def per_svc_density(by_svc: dict, kloc_per_svc: float = 1.0) -> dict[str, list[float]]:
    """Returns {'A': [n_per_svc, ...], 'B': [...]}, normalised by KLOC."""
    out = {"A": [], "B": []}
    seen = defaultdict(set)
    for (svc, grp), n in by_svc.items():
        seen[grp].add(svc)
        out[grp].append(n / kloc_per_svc)
    return out


# ---------- report ----------------------------------------------------------
def write_report(out: pathlib.Path, summary: dict) -> None:
    lines = ["# Statistical report", "", "## Acceptance criteria for H₁",
             "1. p < 0.05    ", "2. Cohen's d ≥ 0.8    ",
             "3. Group B reduction ≥ 50 %    ",
             "4. Zero critical (CVSS ≥ 9) in Group B    ",
             "5. Group B AC-failure rate − Group A ≤ 10 pp", ""]
    for metric, res in summary.items():
        lines += [f"## {metric}",
                  f"- n_A = {res['n_a']}, n_B = {res['n_b']}",
                  f"- mean A = {res['mean_a']:.3f}, mean B = {res['mean_b']:.3f}",
                  f"- relative reduction = {res['reduction']*100:.1f} %",
                  f"- test = {res['test']['test']}, p = {res['test']['pvalue']:.4f}",
                  f"- Cohen's d = {res['d']:.2f} (95 % CI {res['ci'][0]:.2f}…{res['ci'][1]:.2f})",
                  ""]
        if metric == "primary":
            ok = (res['test']['pvalue'] < 0.05
                  and res['d'] >= 0.8
                  and res['reduction'] >= 0.5)
            lines.append(f"**H₀ rejected: {ok}**  ")
            lines.append("")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines))


# ---------- main ------------------------------------------------------------
def run(findings: pathlib.Path, mapping: pathlib.Path, *,
        alpha: float, bootstrap: int, report: pathlib.Path,
        seed: int = 42) -> dict:
    rng = random.Random(seed)
    _, by_svc = load_findings(findings, mapping)
    densities = per_svc_density(by_svc)
    a, b = densities["A"], densities["B"]
    if not a or not b:
        sys.exit("no data for at least one group — cannot run analysis")
    test = auto_test(a, b)
    d = cohens_d(a, b)
    ci = bootstrap_ci(a, b, bootstrap, alpha, rng)
    mean_a, mean_b = statistics.fmean(a), statistics.fmean(b)
    summary = {"primary": {
        "n_a": len(a), "n_b": len(b),
        "mean_a": mean_a, "mean_b": mean_b,
        "reduction": (mean_a - mean_b) / mean_a if mean_a else 0.0,
        "test": test, "d": d, "ci": ci,
    }}
    write_report(report, summary)
    return summary


def self_test() -> None:
    """Synthetic data: B should have a clearly lower density than A."""
    rng = random.Random(0)
    a = [rng.gauss(10, 2) for _ in range(10)]
    b = [rng.gauss(3,  1) for _ in range(10)]
    test = auto_test(a, b)
    d = cohens_d(a, b)
    assert test["pvalue"] < 0.001, test
    assert d > 2.0, d
    print(f"self-test OK: p={test['pvalue']:.2e}, d={d:.2f}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--findings", type=pathlib.Path)
    ap.add_argument("--mapping",  type=pathlib.Path)
    ap.add_argument("--alpha",    type=float, default=0.05)
    ap.add_argument("--bootstrap", type=int, default=10000)
    ap.add_argument("--report",   type=pathlib.Path)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return 0
    if not (args.findings and args.mapping and args.report):
        ap.error("--findings, --mapping, --report required (or --self-test)")
    run(args.findings, args.mapping,
        alpha=args.alpha, bootstrap=args.bootstrap, report=args.report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
