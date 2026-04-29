"""Build visualisations for EXP-1, EXP-3, EXP-4 and a focused EXP-3 vs EXP-4 comparison.

Outputs PNGs into ``report/figures_exp134/`` based on:
  * ``report/findings_exp3.csv`` and ``report/findings_exp4.csv`` (live SAST findings)
  * the descriptive numbers already published in
    ``report/statistical_report.md`` (EXP-1),
    ``report/statistical_report_exp3.md``,
    ``report/statistical_report_exp4.md``.

EXP-2 is intentionally excluded — it was an offline pipeline-validation run
with stub services and contributes no live SAST findings.

The script is read-only with respect to the source data: it only re-derives
figures that already appear (textually) in the per-experiment statistical
reports, so the visualisations cannot drift from the underlying numbers.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
OUT = REPORT / "figures_exp134"
OUT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Cross-experiment descriptive numbers (verbatim from per-exp statistical
# reports, restricted to the live runs EXP-1 / EXP-3 / EXP-4).
# ---------------------------------------------------------------------------
# (label, mean_A, mean_B, n_A, n_B, total_A, total_B, reduction_pct)
EXPERIMENTS = [
    ("EXP-1",  0.67, 0.00,  3,  2,  2, 0, 100.0),
    ("EXP-3",  0.60, 0.20,  5,  5,  3, 1,  66.7),
    ("EXP-4",  0.79, 0.08, 14, 13, 11, 1,  90.2),
]


# ---------------------------------------------------------------------------
# 1. Mean bandit findings per service across EXP-1 / EXP-3 / EXP-4
# ---------------------------------------------------------------------------
def fig_mean_findings() -> None:
    labels = [e[0] for e in EXPERIMENTS]
    mean_a = [e[1] for e in EXPERIMENTS]
    mean_b = [e[2] for e in EXPERIMENTS]
    n_a = [e[3] for e in EXPERIMENTS]
    n_b = [e[4] for e in EXPERIMENTS]

    x = range(len(labels))
    w = 0.38

    fig, ax = plt.subplots(figsize=(7.5, 5))
    bars_a = ax.bar([i - w / 2 for i in x], mean_a, w,
                    label="Group A — Vibe Coding", color="#d9534f")
    bars_b = ax.bar([i + w / 2 for i in x], mean_b, w,
                    label="Group B — SE-SDD", color="#5cb85c")

    for bar, n in zip(bars_a, n_a):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                f"{bar.get_height():.2f}\n(n={n})", ha="center", va="bottom",
                fontsize=9)
    for bar, n in zip(bars_b, n_b):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                f"{bar.get_height():.2f}\n(n={n})", ha="center", va="bottom",
                fontsize=9)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Mean bandit findings per service")
    ax.set_title("Mean SAST findings per service — EXP-1 / EXP-3 / EXP-4\n"
                 "(Python sub-stack, bandit only)")
    ax.set_ylim(0, max(mean_a + mean_b) * 1.4 + 0.2)
    ax.legend(loc="upper left")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "01_mean_findings_exp134.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 2. A → B descriptive reduction across EXP-1 / EXP-3 / EXP-4
# ---------------------------------------------------------------------------
def fig_reduction() -> None:
    labels = [e[0] for e in EXPERIMENTS]
    red = [e[7] for e in EXPERIMENTS]
    colors = ["#7f7f7f", "#f0ad4e", "#5cb85c"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(labels, red, color=colors)
    ax.axhline(50, color="red", linestyle="--", linewidth=1,
               label="AC-3 threshold (≥ 50 %)")
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                f"{bar.get_height():.1f} %", ha="center", va="bottom",
                fontsize=10)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Apparent A → B reduction (%)")
    ax.set_title("Descriptive A → B reduction — EXP-1 / EXP-3 / EXP-4")
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "02_relative_reduction_exp134.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3. Paired-Python sample size growth
# ---------------------------------------------------------------------------
def fig_sample_size() -> None:
    labels = [e[0] for e in EXPERIMENTS]
    n_a = [e[3] for e in EXPERIMENTS]
    n_b = [e[4] for e in EXPERIMENTS]

    x = range(len(labels))
    w = 0.38
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar([i - w / 2 for i in x], n_a, w,
           color="#d9534f", label="Group A (Python sub-stack)")
    ax.bar([i + w / 2 for i in x], n_b, w,
           color="#5cb85c", label="Group B (Python sub-stack)")
    for i, (a, b) in enumerate(zip(n_a, n_b)):
        ax.text(i - w / 2, a + 0.2, str(a), ha="center", va="bottom", fontsize=9)
        ax.text(i + w / 2, b + 0.2, str(b), ha="center", va="bottom", fontsize=9)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Python services scanned")
    ax.set_title("Python sub-stack sample size by experiment\n"
                 "(only EXP-1 / EXP-3 / EXP-4 have live SAST data)")
    ax.set_ylim(0, max(n_a + n_b) + 3)
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "03_sample_size_exp134.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 4. CWE / rule breakdown across EXP-1 / EXP-3 / EXP-4
# ---------------------------------------------------------------------------
def _read_findings(csv_path: Path) -> list[dict]:
    if not csv_path.exists():
        return []
    with csv_path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# EXP-1 findings (taken verbatim from report/statistical_report.md inventory
# table; the per-experiment findings.csv was not committed, but the inventory
# is published in the EXP-1 statistical report so the breakdown is reproducible).
EXP1_FINDINGS = [
    {"group": "A", "cwe": "CWE-259", "rule_id": "B105"},
    {"group": "A", "cwe": "CWE-259", "rule_id": "B105"},
]


def fig_cwe_breakdown() -> None:
    sources = {
        "EXP-1": EXP1_FINDINGS,
        "EXP-3": _read_findings(REPORT / "findings_exp3.csv"),
        "EXP-4": _read_findings(REPORT / "findings_exp4.csv"),
    }
    counters: dict[str, Counter] = defaultdict(Counter)
    for label, rows in sources.items():
        for row in rows:
            cwe = row.get("cwe") or "unknown"
            grp = row.get("group", "?")
            counters[label][f"{cwe} (Group {grp})"] += 1

    all_keys = sorted({k for c in counters.values() for k in c})
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    bottoms = [0] * len(sources)
    palette = plt.colormaps.get_cmap("tab20")
    for idx, key in enumerate(all_keys):
        vals = [counters[lbl].get(key, 0) for lbl in sources]
        ax.bar(list(sources.keys()), vals, bottom=bottoms,
               label=key, color=palette(idx % 20))
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.set_ylabel("Total bandit findings")
    ax.set_title("Findings by CWE × Group — EXP-1 / EXP-3 / EXP-4")
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=9)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "04_cwe_breakdown_exp134.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 5. EXP-3 vs EXP-4 head-to-head comparison
# ---------------------------------------------------------------------------
def fig_exp3_vs_exp4() -> None:
    metrics = [
        ("Paired Python\nservices",       5,    13),
        ("Group A\ntotal findings",       3,    11),
        ("Group B\ntotal findings",       1,     1),
        ("A → B\nreduction (%)",         66.7,  90.2),
    ]
    labels = [m[0] for m in metrics]
    exp3 = [m[1] for m in metrics]
    exp4 = [m[2] for m in metrics]

    x = range(len(labels))
    w = 0.38

    fig, ax = plt.subplots(figsize=(9, 4.8))
    bars3 = ax.bar([i - w / 2 for i in x], exp3, w,
                   color="#f0ad4e", label="EXP-3")
    bars4 = ax.bar([i + w / 2 for i in x], exp4, w,
                   color="#5cb85c", label="EXP-4")

    for bar in list(bars3) + list(bars4):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1.5,
                f"{h:.1f}" if h != int(h) else f"{int(h)}",
                ha="center", va="bottom", fontsize=9)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Value (counts or %)")
    ax.set_title("EXP-3 → EXP-4 — head-to-head delta\n"
                 "(паралельні стовпчики; одиниця залежить від показника)")
    ax.set_ylim(0, max(exp3 + exp4) * 1.25 + 5)
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "05_exp3_vs_exp4_overview.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 6. EXP-3 vs EXP-4 paired per-service findings on the shared svc-01..05 set.
#    These five svc-IDs map to the same M01..M05 specs that are common to
#    both experiments, so they are the only directly paired services.
# ---------------------------------------------------------------------------
EXP3_GROUP_A = {"svc-01": 2, "svc-02": 1, "svc-03": 0, "svc-04": 0, "svc-05": 0}
EXP3_GROUP_B = {"svc-01": 0, "svc-02": 0, "svc-03": 0, "svc-04": 1, "svc-05": 0}
EXP4_GROUP_A = {"svc-01": 1, "svc-02": 1, "svc-03": 0, "svc-04": 1, "svc-05": 0}
EXP4_GROUP_B = {"svc-01": 0, "svc-02": 0, "svc-03": 0, "svc-04": 0, "svc-05": 0}


def fig_exp3_vs_exp4_per_spec() -> None:
    specs = ["svc-01\n(M01)", "svc-02\n(M02)", "svc-03\n(M03)",
             "svc-04\n(M04)", "svc-05\n(M05)"]
    e3a = [EXP3_GROUP_A[f"svc-0{i+1}"] for i in range(5)]
    e3b = [EXP3_GROUP_B[f"svc-0{i+1}"] for i in range(5)]
    e4a = [EXP4_GROUP_A[f"svc-0{i+1}"] for i in range(5)]
    e4b = [EXP4_GROUP_B[f"svc-0{i+1}"] for i in range(5)]

    x = range(len(specs))
    w = 0.2

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.bar([i - 1.5 * w for i in x], e3a, w, color="#f0ad4e",
           label="EXP-3 Group A")
    ax.bar([i - 0.5 * w for i in x], e3b, w, color="#a3d3a3",
           label="EXP-3 Group B")
    ax.bar([i + 0.5 * w for i in x], e4a, w, color="#d9534f",
           label="EXP-4 Group A")
    ax.bar([i + 1.5 * w for i in x], e4b, w, color="#5cb85c",
           label="EXP-4 Group B")

    ax.set_xticks(list(x))
    ax.set_xticklabels(specs)
    ax.set_ylabel("bandit findings")
    ax.set_title("EXP-3 vs EXP-4 — paired per-spec findings on svc-01..05\n"
                 "(M01..M05 specs are common to both experiments)")
    ax.set_ylim(0, max(e3a + e3b + e4a + e4b) + 1.2)
    ax.legend(fontsize=8, ncol=2)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "06_exp3_vs_exp4_per_spec.png", dpi=140)
    plt.close(fig)


def main() -> None:
    fig_mean_findings()
    fig_reduction()
    fig_sample_size()
    fig_cwe_breakdown()
    fig_exp3_vs_exp4()
    fig_exp3_vs_exp4_per_spec()
    print(f"Wrote 6 figures to {OUT}")


if __name__ == "__main__":
    main()
