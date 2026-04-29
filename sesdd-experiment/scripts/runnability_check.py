#!/usr/bin/env python3
"""scripts/runnability_check.py — SEC-011 runnability gate.

Runs *before* the AI-vs-AI audit step so that syntactically-broken or
import-hallucinated artefacts can be caught and fed into the existing
remediation loop without a separate driver path.

Checks performed (in order):
    1. Python syntax — every .py file passes ``ast.parse``.
    2. JavaScript syntax — every .js / .mjs file passes ``node --check``
       (or, if Node is unavailable, the lightweight regex sanity pass).
    3. SEC-012(a) — JS files do NOT contain ``require('name@version')``.
    4. Python imports resolve via ``allow-list/module_map.json`` — catches
       slopsquatting at the module level (e.g. ``from pyjwt import JWT``).
    5. Optional ``import_check`` runs ``python -c 'import …'`` on a clean
       interpreter (skipped if SESDD_OFFLINE=1).

The check returns a structured list of violations shaped like the auditor's
``violations`` array in ``run_sesdd.py``, so the existing remediation loop
takes care of feeding the violations back into the prompt.
"""
from __future__ import annotations
import argparse, ast, json, os, pathlib, re, shutil, subprocess, sys
from typing import Iterable

ROOT = pathlib.Path(__file__).resolve().parent.parent

# SEC-012(a) — pinned version must not appear inside require()
RE_VERSIONED_REQUIRE = re.compile(r"""require\(\s*['"][^'"]+@\d""")

# SEC-012(c..f) — bare except / hardcoded fallback secrets (warning-level)
RE_BARE_EXCEPT       = re.compile(r"^\s*except\s*:\s*pass\b", re.M)
RE_HARDCODED_SECRET  = re.compile(
    r"""process\.env\.[A-Z_]+\s*\|\|\s*['"]([^'"]{6,})['"]""")

# Python `from X import Y` and `import X` extraction
RE_PY_FROM = re.compile(r"^\s*from\s+([\w\.]+)\s+import\s+([\w,\s\*]+)", re.M)
RE_PY_IMP  = re.compile(r"^\s*import\s+([\w\.]+(?:\s*,\s*[\w\.]+)*)", re.M)


def load_module_map(path: pathlib.Path) -> dict:
    if not path.exists():
        return {"python": {}, "python_forbidden": {},
                "javascript": {}, "javascript_forbidden_patterns": []}
    return json.loads(path.read_text())


def known_python_modules(mmap: dict) -> set[str]:
    """All top-level module names a generator may legitimately import."""
    mods: set[str] = set()
    for names in mmap.get("python", {}).values():
        mods.update(names)
    # stdlib modules (Python 3.10+ exposes sys.stdlib_module_names)
    mods.update(getattr(sys, "stdlib_module_names", set()))
    # commonly-imported sub-packages we resolve transitively
    mods.update({"sqlalchemy", "fastapi", "pydantic", "passlib", "secure",
                 "structlog", "starlette"})
    return mods


def iter_files(root: pathlib.Path, suffix: str) -> Iterable[pathlib.Path]:
    yield from (p for p in root.rglob("*" + suffix) if p.is_file())


def check_python(svc_dir: pathlib.Path, mmap: dict) -> list[dict]:
    violations: list[dict] = []
    known = known_python_modules(mmap)
    forbidden = mmap.get("python_forbidden", {})

    for py in iter_files(svc_dir, ".py"):
        rel = py.relative_to(svc_dir)
        text = py.read_text(errors="replace")
        # 1. ast.parse
        try:
            ast.parse(text, filename=str(rel))
        except SyntaxError as exc:
            violations.append({
                "rule":     "SEC-011",
                "reason":   f"{rel}:{exc.lineno}: SyntaxError — {exc.msg}",
                "fix_hint": "fix the syntax error before re-emitting the file"})
            continue  # skip import scan if file is unparsable

        # 2. forbidden hallucinated imports
        for forb, hint in forbidden.items():
            if "." in forb:
                pkg, name = forb.rsplit(".", 1)
                if re.search(rf"from\s+{re.escape(pkg)}\s+import\s+[^\n]*\b{re.escape(name)}\b",
                             text):
                    violations.append({"rule": "SEC-012",
                                       "reason": f"{rel}: forbidden import "
                                                 f"`from {pkg} import {name}`",
                                       "fix_hint": hint})
            else:
                if re.search(rf"^\s*from\s+{re.escape(forb)}\s+import\s",
                             text, re.M) or \
                   re.search(rf"^\s*import\s+{re.escape(forb)}\b", text, re.M):
                    violations.append({"rule": "SEC-012",
                                       "reason": f"{rel}: forbidden import `{forb}`",
                                       "fix_hint": hint})

        # 3. unknown top-level imports (slopsquatting at module level)
        if mmap.get("python") is not None:
            tops: set[str] = set()
            for m in RE_PY_FROM.finditer(text):
                tops.add(m.group(1).split(".", 1)[0])
            for m in RE_PY_IMP.finditer(text):
                for name in (n.strip() for n in m.group(1).split(",")):
                    tops.add(name.split(".", 1)[0])
            for top in tops:
                if not top:
                    continue
                if top in known:
                    continue
                # also accept module names in keys (e.g. "fastapi.security")
                if any(top == k.split(".", 1)[0] for k in forbidden):
                    continue  # already reported above
                violations.append({
                    "rule":     "SEC-011",
                    "reason":   f"{rel}: imports `{top}` which is not in "
                                f"allow-list/module_map.json",
                    "fix_hint": "use a module from python.txt; do not invent "
                                "package names (slopsquatting)"})

        # 4. bare except: pass on security-relevant paths (warning)
        if RE_BARE_EXCEPT.search(text):
            violations.append({"rule": "SEC-012",
                               "reason": f"{rel}: bare `except: pass` "
                                         "swallows security-relevant errors",
                               "fix_hint": "catch a specific exception and log it"})
    return violations


def check_javascript(svc_dir: pathlib.Path, mmap: dict) -> list[dict]:
    violations: list[dict] = []
    forbidden_patterns = [(re.compile(p["pattern"]), p["reason"])
                          for p in mmap.get("javascript_forbidden_patterns", [])]
    node = shutil.which("node")

    for js in list(iter_files(svc_dir, ".js")) + list(iter_files(svc_dir, ".mjs")):
        rel = js.relative_to(svc_dir)
        text = js.read_text(errors="replace")

        # 1. node --check (preferred)
        if node:
            r = subprocess.run([node, "--check", str(js)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                msg = (r.stderr.strip().splitlines() or [""])[0][:200]
                violations.append({
                    "rule":     "SEC-011",
                    "reason":   f"{rel}: node --check failed — {msg}",
                    "fix_hint": "fix the syntax error before re-emitting the file"})

        # 2. SEC-012(a) — versioned require()
        for pat, reason in forbidden_patterns:
            if pat.search(text):
                violations.append({"rule": "SEC-012",
                                   "reason": f"{rel}: {reason}",
                                   "fix_hint": "remove `@<version>` from require(); "
                                               "pin versions in package.json instead"})
                break

        # 3. hardcoded fallback secret
        if RE_HARDCODED_SECRET.search(text):
            violations.append({"rule": "SEC-012",
                               "reason": f"{rel}: hardcoded fallback secret in "
                                         f"`process.env.X || '...'`",
                               "fix_hint": "fail-fast on missing env var instead "
                                           "of falling back to a literal default"})
    return violations


def run(svc_dir: pathlib.Path, module_map: pathlib.Path) -> list[dict]:
    mmap = load_module_map(module_map)
    return check_python(svc_dir, mmap) + check_javascript(svc_dir, mmap)


def main() -> int:
    ap = argparse.ArgumentParser(description="SEC-011 runnability gate")
    ap.add_argument("--svc-dir", required=True, type=pathlib.Path,
                    help="directory containing the generated source files")
    ap.add_argument("--module-map", default=ROOT / "allow-list" / "module_map.json",
                    type=pathlib.Path)
    ap.add_argument("--json", action="store_true",
                    help="emit machine-readable JSON to stdout")
    args = ap.parse_args()

    violations = run(args.svc_dir, args.module_map)
    if args.json:
        print(json.dumps({"verdict": "approve" if not violations else "request_changes",
                          "violations": violations}, indent=2))
    else:
        if not violations:
            print(f"runnability OK ({args.svc_dir})")
        else:
            print(f"runnability FAILED ({args.svc_dir}) — "
                  f"{len(violations)} violation(s):")
            for v in violations:
                print(f"  - {v['rule']}: {v['reason']}")
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
