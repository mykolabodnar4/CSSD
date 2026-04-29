#!/usr/bin/env python3
"""scripts/aggregate_findings.py — Phase 6 SARIF → findings.csv.

Reads SARIF (Static Analysis Results Interchange Format, OASIS) reports from
multiple scanners, deduplicates by (svc-id, file, line ± 2, CWE), and writes a
canonical findings.csv conforming to schemas/findings.schema.json.

Supported instruments (mapped via SARIF tool.driver.name):
    snyk, sonarqube, semgrep, codeql, pip-audit, npm-audit, trivy, zap, manual
"""
from __future__ import annotations
import argparse, csv, json, pathlib, re, sys, datetime

INSTRUMENT_MAP = {
    "snyk":              "snyk",
    "sonarqube":         "sonarqube",
    "semgrep":           "semgrep",
    "codeql":            "codeql",
    "pip-audit":         "pip-audit",
    "npm":               "npm-audit",
    "npm-audit":         "npm-audit",
    "trivy":             "trivy",
    "owasp zap":         "zap",
    "zap":               "zap",
    "bandit":            "bandit",
}

SEVERITY_FROM_CVSS = [
    (9.0, "critical"), (7.0, "high"), (4.0, "medium"), (0.1, "low"), (0.0, "info"),
]


def severity_from_cvss(cvss: float | None) -> str:
    if cvss is None:
        return "info"
    for thr, name in SEVERITY_FROM_CVSS:
        if cvss >= thr:
            return name
    return "info"


def parse_cwe(props: dict) -> str | None:
    """Locate a CWE-NNN tag in SARIF rule properties or tags."""
    for key in ("cwe", "CWE"):
        if key in props:
            v = props[key]
            if isinstance(v, list) and v:
                v = v[0]
            m = re.search(r"CWE-?(\d+)", str(v))
            if m:
                return f"CWE-{m.group(1)}"
    for tag in props.get("tags", []) or []:
        m = re.search(r"CWE-?(\d+)", str(tag))
        if m:
            return f"CWE-{m.group(1)}"
    return None


def iter_results(sarif: dict, *, svc_id: str, group: str):
    for run in sarif.get("runs", []):
        tool_name = (run.get("tool", {}).get("driver", {})
                     .get("name", "unknown")).lower()
        instrument = INSTRUMENT_MAP.get(tool_name, tool_name)
        rules = {r["id"]: r for r in run.get("tool", {}).get("driver", {})
                                                       .get("rules", [])}
        for res in run.get("results", []):
            rule_id = res.get("ruleId", "")
            rule = rules.get(rule_id, {})
            props = {**rule.get("properties", {}), **res.get("properties", {})}
            cwe = parse_cwe(props) or "CWE-1"   # generic fallback; never silently drop
            cvss_raw = props.get("security-severity") or props.get("cvss")
            try:    cvss = float(cvss_raw) if cvss_raw else None
            except (ValueError, TypeError): cvss = None
            sev = (res.get("level") or "").lower()
            severity = sev if sev in {"info", "low", "medium", "high", "critical"} \
                       else severity_from_cvss(cvss)
            for loc in res.get("locations", []) or [{}]:
                phys = loc.get("physicalLocation", {})
                art = phys.get("artifactLocation", {}).get("uri", "")
                line = phys.get("region", {}).get("startLine", 1) or 1
                yield {
                    "svc_id":      svc_id,
                    "group":       group,
                    "instruments": [instrument],
                    "cwe":         cwe,
                    "rule_id":     rule_id,
                    "file":        art,
                    "line":        int(line),
                    "severity":    severity,
                    "cvss":        cvss,
                    "message":     (res.get("message", {}) or {}).get("text", "")[:500],
                }


def dedupe(rows: list[dict]) -> list[dict]:
    """Merge rows that point to the same defect (svc, file, line ±2, CWE)."""
    out: list[dict] = []
    for r in rows:
        merged = False
        for o in out:
            if (o["svc_id"] == r["svc_id"]
                and o["file"] == r["file"]
                and abs(o["line"] - r["line"]) <= 2
                and o["cwe"] == r["cwe"]):
                if r["instruments"][0] not in o["instruments"]:
                    o["instruments"].append(r["instruments"][0])
                merged = True
                break
        if not merged:
            out.append(dict(r))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sarif-dir", required=True, type=pathlib.Path,
                    help="dir with files named <svc-id>__<group>__<instr>.sarif")
    ap.add_argument("--out-csv",   required=True, type=pathlib.Path)
    ap.add_argument("--out-json",  required=True, type=pathlib.Path)
    ap.add_argument("--cutoff-date", required=True,
                    help="YYYY-MM-DD; written to findings.json header")
    args = ap.parse_args()

    rows: list[dict] = []
    for f in sorted(args.sarif_dir.glob("*.sarif")):
        m = re.match(r"^(?P<svc>svc-(?:0[1-9]|10|A\d+)|M0)__(?P<group>[ABP])__", f.name)
        if not m:
            print(f"  skip (bad name): {f.name}", file=sys.stderr); continue
        sarif = json.loads(f.read_text())
        rows.extend(iter_results(sarif, svc_id=m.group("svc"),
                                 group={"A":"A","B":"B","P":"PILOT"}[m.group("group")]))

    rows = dedupe(rows)

    # drop cvss=None keys to satisfy schema (cvss is optional)
    rows_for_json = []
    for r in rows:
        r2 = dict(r)
        if r2.get("cvss") is None:
            r2.pop("cvss", None)
        rows_for_json.append(r2)

    out_obj = {
        "schema_version": "1.0",
        "cutoff_date":    args.cutoff_date,
        "findings":       rows_for_json,
    }
    args.out_json.write_text(json.dumps(out_obj, indent=2))

    fieldnames = ["svc_id", "group", "instruments", "cwe", "rule_id",
                  "file", "line", "severity", "cvss", "message"]
    with args.out_csv.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            r2 = dict(r); r2["instruments"] = ";".join(r["instruments"])
            if r2.get("cvss") is None: r2["cvss"] = ""
            w.writerow(r2)

    # Schema validation
    import jsonschema
    schema = json.loads(pathlib.Path("schemas/findings.schema.json").read_text())
    jsonschema.validate(out_obj, schema)
    print(f"aggregated {len(rows)} unique findings @ {datetime.date.today()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
