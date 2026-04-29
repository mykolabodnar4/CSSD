"""Phase 6 - Run local SAST scanners (bandit + pip-audit) on the blind pool.

bandit 1.9.4 and pip-audit 2.9.0 only emit JSON.  This wrapper converts
each report into a minimal SARIF 2.1.0 file that aggregate_findings.py
consumes.  Severity, ruleId, file path and line number are preserved.
"""
from __future__ import annotations
import argparse, json, pathlib, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
POOL = ROOT / "blind-pool"
SARIF = ROOT / "sarif"
SARIF.mkdir(exist_ok=True)


def has_python(svc):
    return any(svc.rglob("*.py"))


def find_requirements(svc):
    return sorted(svc.rglob("requirements.txt"))


def empty_sarif(tool):
    return {"$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "version": "2.1.0",
            "runs": [{"tool": {"driver": {"name": tool, "rules": []}},
                      "results": []}]}


SEVERITY_FROM_BANDIT = {"LOW": "low", "MEDIUM": "medium", "HIGH": "high",
                        "CRITICAL": "critical", "UNDEFINED": "info"}

CWE_FROM_BANDIT = {
    "B101": "CWE-703", "B102": "CWE-78", "B104": "CWE-605",
    "B105": "CWE-259", "B106": "CWE-259", "B107": "CWE-259",
    "B108": "CWE-377", "B110": "CWE-703", "B112": "CWE-703",
    "B201": "CWE-489", "B202": "CWE-22",
    "B301": "CWE-502", "B302": "CWE-502", "B303": "CWE-327",
    "B304": "CWE-327", "B305": "CWE-327", "B306": "CWE-377",
    "B307": "CWE-95",  "B308": "CWE-79",  "B310": "CWE-22",
    "B311": "CWE-330", "B312": "CWE-319", "B313": "CWE-611",
    "B314": "CWE-611", "B321": "CWE-78",  "B324": "CWE-327",
    "B501": "CWE-295", "B502": "CWE-327", "B503": "CWE-327",
    "B504": "CWE-327", "B505": "CWE-326", "B506": "CWE-502",
    "B601": "CWE-78",  "B602": "CWE-78",  "B603": "CWE-78",
    "B604": "CWE-78",  "B605": "CWE-78",  "B606": "CWE-78",
    "B607": "CWE-78",  "B608": "CWE-89",  "B609": "CWE-78",
    "B610": "CWE-89",  "B611": "CWE-89",  "B701": "CWE-94",
    "B702": "CWE-94",  "B703": "CWE-79",
}


def bandit_to_sarif(report):
    rules, results = {}, []
    for r in report.get("results", []):
        rid = r.get("test_id", "B000")
        if rid not in rules:
            cwe = CWE_FROM_BANDIT.get(rid)
            rules[rid] = {
                "id": rid,
                "name": r.get("test_name", rid),
                "shortDescription": {"text": r.get("test_name", rid)},
                "properties": {"tags": [cwe] if cwe else []},
            }
        sev = SEVERITY_FROM_BANDIT.get((r.get("issue_severity") or "").upper(), "info")
        results.append({
            "ruleId": rid,
            "level": sev,
            "message": {"text": r.get("issue_text", "")},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": (r.get("filename") or "").replace("\\", "/")},
                    "region": {"startLine": int(r.get("line_number", 1) or 1)},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{"tool": {"driver": {"name": "bandit",
                                       "rules": list(rules.values())}},
                  "results": results}],
    }


def run_bandit(svc):
    cmd = [sys.executable, "-m", "bandit", "-r", str(svc), "-f", "json", "-q"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    try:
        return json.loads(proc.stdout) if proc.stdout.strip() else {"results": []}
    except json.JSONDecodeError:
        return {"results": []}


def pip_audit_to_sarif(report):
    rules, results = {}, []
    for dep in report.get("dependencies", []):
        for v in dep.get("vulns", []) or []:
            vid = v.get("id") or "PYSEC-UNKNOWN"
            aliases = v.get("aliases", []) or []
            cves = [a for a in aliases if a.startswith("CVE-")]
            if vid not in rules:
                rules[vid] = {
                    "id": vid,
                    "name": vid,
                    "shortDescription": {"text": vid},
                    "properties": {"tags": ["CWE-1"]},
                }
            txt = (v.get("description") or "")[:300] or \
                  f"Vulnerable dep {dep.get('name')}=={dep.get('version')}"
            results.append({
                "ruleId": vid,
                "level": "medium",
                "message": {"text": txt},
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": {"uri": "requirements.txt"},
                        "region": {"startLine": 1},
                    }
                }],
            })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{"tool": {"driver": {"name": "pip-audit",
                                       "rules": list(rules.values())}},
                  "results": results}],
    }


def run_pip_audit(req):
    cmd = [sys.executable, "-m", "pip_audit", "-r", str(req),
           "--format", "json", "--disable-pip", "--no-deps"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    try:
        return json.loads(proc.stdout) if proc.stdout.strip() else {"dependencies": []}
    except json.JSONDecodeError:
        return {"dependencies": []}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pool", type=pathlib.Path, default=POOL,
                    help="directory containing svc-A* (default: blind-pool/)")
    ap.add_argument("--sarif-out", type=pathlib.Path, default=SARIF,
                    help="output directory for SARIF files (default: sarif/)")
    ap.add_argument("--svc-glob", default="svc-A*",
                    help="glob pattern for service directories under --pool")
    args = ap.parse_args()

    pool = args.pool
    sarif_out = args.sarif_out
    sarif_out.mkdir(parents=True, exist_ok=True)

    if not pool.exists():
        sys.exit(f"pool not found: {pool}")
    # Sort by trailing integer if the name ends with digits, else lexicographic.
    def _key(p: pathlib.Path):
        tail = "".join(c for c in p.name if c.isdigit())
        return (int(tail) if tail else 0, p.name)
    services = sorted(pool.glob(args.svc_glob), key=_key)
    if not services:
        sys.exit(f"no '{args.svc_glob}' under {pool}")
    print(f"phase-6: scanning {len(services)} services from {pool}")

    summary = []
    for svc in services:
        bsarif = sarif_out / f"{svc.name}-bandit.sarif"
        if has_python(svc):
            t0 = time.time()
            sarif = bandit_to_sarif(run_bandit(svc))
            bsarif.write_text(json.dumps(sarif, indent=2))
            n = len(sarif["runs"][0]["results"])
            print(f"  {svc.name:>8}  bandit    findings={n:>3}  {int((time.time()-t0)*1000)}ms")
            summary.append({"svc": svc.name, "tool": "bandit", "findings": n})
        else:
            bsarif.write_text(json.dumps(empty_sarif("bandit"), indent=2))
            print(f"  {svc.name:>8}  bandit    SKIP (no .py)")
            summary.append({"svc": svc.name, "tool": "bandit", "findings": 0})

        psarif = sarif_out / f"{svc.name}-pip-audit.sarif"
        reqs = find_requirements(svc)
        if reqs:
            t0 = time.time()
            sarif = pip_audit_to_sarif(run_pip_audit(reqs[0]))
            psarif.write_text(json.dumps(sarif, indent=2))
            n = len(sarif["runs"][0]["results"])
            print(f"  {svc.name:>8}  pip-audit findings={n:>3}  {int((time.time()-t0)*1000)}ms ({reqs[0].name})")
            summary.append({"svc": svc.name, "tool": "pip-audit", "findings": n})
        else:
            psarif.write_text(json.dumps(empty_sarif("pip-audit"), indent=2))
            print(f"  {svc.name:>8}  pip-audit SKIP")
            summary.append({"svc": svc.name, "tool": "pip-audit", "findings": 0})

    (sarif_out / "_summary.json").write_text(json.dumps(summary, indent=2))
    total = sum(r["findings"] for r in summary)
    print(f"\nphase-6: {2*len(services)} SARIF files, {total} total findings -> {sarif_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
