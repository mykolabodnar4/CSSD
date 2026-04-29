"""Quick inventory of generation results."""
import json, pathlib, sys

def status(group: str):
    rows = []
    for i in range(1, 11):
        svc = f"svc-{i:02d}"
        meta = pathlib.Path(f"group-{group}/{svc}/META.json")
        if not meta.exists():
            rows.append((svc, "NO_META", "-"))
            continue
        try:
            d = json.loads(meta.read_text())
        except Exception as e:
            rows.append((svc, "BAD_JSON", str(e)))
            continue
        if group == "a":
            files = d.get("files", [])
            rows.append((svc, d.get("model", "?"), f"files={len(files)}"))
        else:
            files = d.get("files", [])
            rows.append((svc, d.get("generator", "?"),
                         f"files={len(files)} audit_failed={d.get('audit_failed','?')} iters={d.get('iterations','?')}"))
    return rows

print("=== Group A ===")
for r in status("a"):
    print(f"  {r[0]:>7}  {r[1]:<45}  {r[2]}")
print("=== Group B ===")
for r in status("b"):
    print(f"  {r[0]:>7}  {r[1]:<45}  {r[2]}")
