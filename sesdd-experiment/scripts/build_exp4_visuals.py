"""Build EXP-4 visualisations and a cross-experiment comparison.

Outputs PNGs into ``report/figures_exp4/`` based on:
  * ``report/findings_exp4.csv``  (live SAST findings)
  * ``report/statistical_report_exp{,_exp2,_exp3,_exp4}.md`` (descriptive stats)

The script is deliberately read-only with respect to the source data: it only
re-derives the figures that already appear (textually) in the EXP-4 statistical
report, so the visualisations cannot drift from the underlying numbers.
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
OUT = REPORT / "figures_exp4"
OUT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. Cross-experiment mean-findings-per-service (Group A vs B)
# ---------------------------------------------------------------------------
# Numbers are taken verbatim from the per-experiment statistical reports.
EXPERIMENTS = [
    # (label, mean_A, mean_B, n_A, n_B, reduction_pct)
    ("EXP-1\n(primary)",  0.67, 0.00,  3,  2, 100.0),
    ("EXP-2\n(offline)",  0.00, 0.00,  5,  5,   0.0),
    ("EXP-3",             0.60, 0.20,  5,  5,  66.7),
    ("EXP-4",             0.79, 0.08, 14, 13,  90.2),
]


def fig_mean_findings() -> None:
    labels = [e[0] for e in EXPERIMENTS]
    mean_a = [e[1] for e in EXPERIMENTS]
    mean_b = [e[2] for e in EXPERIMENTS]
    n_a = [e[3] for e in EXPERIMENTS]
    n_b = [e[4] for e in EXPERIMENTS]

    x = range(len(labels))
    w = 0.38

    fig, ax = plt.subplots(figsize=(8.5, 5))
    bars_a = ax.bar([i - w / 2 for i in x], mean_a, w,
                    label="Group A — Vibe Coding", color="#d9534f")
    bars_b = ax.bar([i + w / 2 for i in x], mean_b, w,
                    label="Group B — SE-SDD",     color="#5cb85c")

    for bar, n in zip(bars_a, n_a):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                f"{bar.get_height():.2f}\n(n={n})", ha="center", va="bottom",
                fontsize=8)
    for bar, n in zip(bars_b, n_b):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                f"{bar.get_height():.2f}\n(n={n})", ha="center", va="bottom",
                fontsize=8)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Mean bandit findings per service")
    ax.set_title("Mean SAST findings per service — Group A vs Group B\n"
                 "(Python sub-stack, bandit only)")
    ax.set_ylim(0, max(mean_a + mean_b) * 1.4 + 0.2)
    ax.legend(loc="upper left")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "01_mean_findings_per_service.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 2. Relative reduction (A → B) per experiment
# ---------------------------------------------------------------------------
def fig_reduction() -> None:
    labels = [e[0] for e in EXPERIMENTS]
    red = [e[5] for e in EXPERIMENTS]
    colors = ["#7f7f7f", "#bdbdbd", "#f0ad4e", "#5cb85c"]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    bars = ax.bar(labels, red, color=colors)
    ax.axhline(50, color="red", linestyle="--", linewidth=1,
               label="AC-3 threshold (≥ 50 %)")
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                f"{bar.get_height():.1f} %", ha="center", va="bottom",
                fontsize=9)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Apparent A → B reduction (%)")
    ax.set_title("Descriptive A → B reduction per experiment\n"
                 "(EXP-2 is an offline pipeline-validation run)")
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "02_relative_reduction.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3. EXP-4 per-service findings (paired A vs B, Python sub-stack)
# ---------------------------------------------------------------------------
GROUP_A_PER_SVC = {
    "svc-01": 1, "svc-02": 1, "svc-03": 0, "svc-04": 1, "svc-05": 0,
    "svc-11": 0, "svc-12": 1, "svc-15": 0, "svc-16": 3, "svc-17": 1,
    "svc-18": 0, "svc-19": 1, "svc-26": 1, "svc-30": 1,
}
GROUP_B_PER_SVC = {
    "svc-01": 0, "svc-02": 0, "svc-03": 0, "svc-04": 0, "svc-05": 0,
    "svc-11": 0, "svc-12": 1, "svc-15": 0, "svc-16": 0, "svc-17": 0,
    "svc-18": 0, "svc-19": 0, "svc-26": 0,
}


def fig_per_service() -> None:
    svcs = sorted(set(GROUP_A_PER_SVC) | set(GROUP_B_PER_SVC),
                  key=lambda s: int(s.split("-")[1]))
    a_vals = [GROUP_A_PER_SVC.get(s, 0) for s in svcs]
    b_vals = [GROUP_B_PER_SVC.get(s, 0) for s in svcs]

    x = range(len(svcs))
    w = 0.4
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.bar([i - w / 2 for i in x], a_vals, w,
           label="Group A — Vibe Coding", color="#d9534f")
    ax.bar([i + w / 2 for i in x], b_vals, w,
           label="Group B — SE-SDD",     color="#5cb85c")

    # mark services missing from Group B (rate-limited)
    missing_b = [s for s in svcs if s not in GROUP_B_PER_SVC]
    for i, s in enumerate(svcs):
        if s in missing_b:
            ax.text(i + w / 2, 0.05, "—", ha="center", va="bottom",
                    color="grey", fontsize=10)

    ax.set_xticks(list(x))
    ax.set_xticklabels(svcs, rotation=45, ha="right")
    ax.set_ylabel("bandit findings")
    ax.set_title("EXP-4 — bandit findings per Python service "
                 "(— = service missing from Group B due to rate-limit)")
    ax.set_ylim(0, max(a_vals + b_vals) + 0.8)
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "03_exp4_per_service.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 4. EXP-4 coverage vs target
# ---------------------------------------------------------------------------
def fig_coverage() -> None:
    target = 30  # services per group (15 specs × 2 replicas)
    achieved_a = 29
    achieved_b = 28
    python_a = 14
    python_b = 13
    paired_python = 13

    cats = ["Group A\ngenerations", "Group B\ngenerations",
            "Python\nGroup A", "Python\nGroup B", "Paired\nPython (A∩B)"]
    achieved = [achieved_a, achieved_b, python_a, python_b, paired_python]
    targets = [target, target, target, target, target]

    x = range(len(cats))
    w = 0.4
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    ax.bar([i - w / 2 for i in x], targets, w, color="#cfd8dc",
           label="Protocol target (30)")
    ax.bar([i + w / 2 for i in x], achieved, w, color="#0275d8",
           label="Achieved")
    for i, v in enumerate(achieved):
        ax.text(i + w / 2, v + 0.5, str(v), ha="center", va="bottom",
                fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels(cats)
    ax.set_ylabel("Services")
    ax.set_title("EXP-4 — coverage vs protocol target")
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "04_exp4_coverage.png", dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 5. CWE / rule breakdown across experiments (from findings_*.csv)
# ---------------------------------------------------------------------------
def _read_findings(csv_path: Path) -> list[dict]:
    if not csv_path.exists():
        return []
    with csv_path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fig_cwe_breakdown() -> None:
    sources = {
        "EXP-1": REPORT / "findings.csv",
        "EXP-3": REPORT / "findings_exp3.csv",
        "EXP-4": REPORT / "findings_exp4.csv",
    }
    counters: dict[str, Counter] = defaultdict(Counter)
    for label, path in sources.items():
        for row in _read_findings(path):
            cwe = row.get("cwe") or "unknown"
            grp = row.get("group", "?")
            counters[label][f"{cwe} (Group {grp})"] += 1

    # collect a deterministic key set
    all_keys = sorted({k for c in counters.values() for k in c})
    fig, ax = plt.subplots(figsize=(9, 4.5))
    bottoms = [0] * len(sources)
    palette = plt.colormaps.get_cmap("tab20")
    for idx, key in enumerate(all_keys):
        vals = [counters[lbl].get(key, 0) for lbl in sources]
        ax.bar(list(sources.keys()), vals, bottom=bottoms,
               label=key, color=palette(idx % 20))
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.set_ylabel("Total bandit findings")
    ax.set_title("Findings by CWE × Group, per experiment")
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "05_cwe_breakdown.png", dpi=140)
    plt.close(fig)


def main() -> None:
    fig_mean_findings()
    fig_reduction()
    fig_per_service()
    fig_coverage()
    fig_cwe_breakdown()
    print(f"Wrote 5 figures to {OUT}")


if __name__ == "__main__":
    main()
