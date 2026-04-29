"""Phase 7 helper: rename blind-pool SARIF outputs to the aggregator's
expected ``svc-NN__G__instrument.sarif`` pattern using mapping.json,
then invoke aggregate_findings.py.
"""
from __future__ import annotations
import json, pathlib, re, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SARIF_IN  = ROOT / "sarif"
SARIF_OUT = ROOT / "sarif-all"
MAPPING   = ROOT / "mapping.json"

def main():
    if not MAPPING.exists():
        sys.exit("mapping.json missing - run blind_audit_seal.py --decrypt first")
    mapping = json.loads(MAPPING.read_text())

    SARIF_OUT.mkdir(exist_ok=True)
    # remove any stale renamed files
    for f in SARIF_OUT.glob("*.sarif"):
        f.unlink()

    pattern = re.compile(r"^(svc-A\d+)-(?P<tool>.+)\.sarif$")
    renamed = 0
    for sarif in SARIF_IN.glob("svc-A*-*.sarif"):
        m = pattern.match(sarif.name)
        if not m:
            continue
        anon = m.group(1)
        tool = m.group("tool")
        info = mapping.get(anon)
        if not info:
            print(f"  no mapping for {anon}, skipping")
            continue
        new_name = f"{info['orig_svc']}__{info['group']}__{tool}.sarif"
        shutil.copy(sarif, SARIF_OUT / new_name)
        renamed += 1
    print(f"renamed {renamed} SARIF files into {SARIF_OUT}")

    # invoke aggregator
    out_csv = ROOT / "report" / "findings.csv"
    out_json = ROOT / "report" / "findings.json"
    (ROOT / "report").mkdir(exist_ok=True)
    cmd = [sys.executable, str(ROOT / "scripts" / "aggregate_findings.py"),
           "--sarif-dir", str(SARIF_OUT),
           "--out-csv", str(out_csv),
           "--out-json", str(out_json),
           "--cutoff-date", "2026-04-28"]
    proc = subprocess.run(cmd, cwd=str(ROOT))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
