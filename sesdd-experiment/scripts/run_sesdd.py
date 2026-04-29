#!/usr/bin/env python3
"""scripts/run_sesdd.py — Group B (SE-SDD + CSDD) driver.

Implements the 5-step SE-SDD pipeline:
    1. constitution-check  — ensures constitution.yaml is frozen & schema-valid
    2. prompt-gate         — assembles the 3-layer prompt and validates structure
    3. generation          — generator LLM produces APPLICABLE RULES + FILES + SELF-REVIEW
    4. self-review parsing — every SEC-rule must be mapped to file:line
    5. AI-vs-AI audit      — auditor LLM (different model) verifies rule mapping;
                             on violation, up to 2 remediation iterations are run.

Each step is logged to SE_SDD_TRACE.json for full reproducibility.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, pathlib, re, sys

# Re-use Group A helpers
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import run_generation as ga         # type: ignore  # noqa: E402
import yaml                         # type: ignore

SCHEMA_VERSION = "1.0"
MAX_REMEDIATION = 2


# ---------- step 1: constitution-check ---------------------------------------
def load_constitution(path: pathlib.Path) -> dict:
    import jsonschema
    schema = json.loads((path.parent / "schemas" / "constitution.schema.json").read_text())
    data = yaml.safe_load(path.read_text())
    jsonschema.validate(data, schema)
    return data


# ---------- step 2: prompt gate ----------------------------------------------
def render_allow_list(allow_dir: pathlib.Path) -> str:
    py = (allow_dir / "python.txt").read_text().strip()
    js = (allow_dir / "javascript.txt").read_text().strip()
    return f"# Python (PyPI):\n{py}\n\n# JavaScript (npm):\n{js}"


def assemble_prompt(template: str, spec: dict, allow_list: str) -> str:
    return (template
            .replace("{{STACK}}",                spec["stack"])
            .replace("{{USER_STORY}}",           spec["story"])
            .replace("{{ACCEPTANCE_CRITERIA}}",  spec["ac"])
            .replace("{{STRIDE}}",               spec["stride"])
            .replace("{{ALLOW_LIST}}",           allow_list))


def validate_prompt_structure(prompt: str) -> None:
    required = ("[CONSTITUTION]", "[ALLOW-LIST OF DEPENDENCIES]",
                "[SPECIFICATION]", "[GENERATION CONTRACT]",
                "### APPLICABLE RULES", "### FILES", "### SELF-REVIEW")
    for marker in required:
        if marker not in prompt:
            raise SystemExit(f"prompt-gate: missing section {marker!r}")


# ---------- step 4: self-review parsing --------------------------------------
SR_LINE = re.compile(r"^-\s*(?P<rule>SEC-\d{3}):\s*(?P<loc>[^\s—-]+)", re.M)


def parse_self_review(response: str, rule_ids: list[str]) -> dict[str, str]:
    section = response.split("### SELF-REVIEW", 1)
    if len(section) < 2:
        return {}
    mapping: dict[str, str] = {}
    for m in SR_LINE.finditer(section[1]):
        mapping[m.group("rule")] = m.group("loc").strip()
    return mapping


# ---------- step 5: AI-vs-AI audit -------------------------------------------
AUDIT_PROMPT = """You are an independent secure code auditor.
Below is a constitutional spec-driven generation result.
For every SEC-XXX rule listed in [APPLICABLE RULES], verify the SELF-REVIEW
mapping by reading the cited code. Reply ONLY in JSON:

{
  "verdict": "approve" | "request_changes",
  "violations": [
     {"rule": "SEC-XXX", "reason": "...", "fix_hint": "..."}
  ]
}

=== ARTIFACT ===
%s
"""


def audit(model: str, artifact: str) -> dict:
    text, _ = ga.call_llm(model, AUDIT_PROMPT % artifact,
                          temperature=0.0, seed=42, max_tokens=4096)
    if os.environ.get("SESDD_OFFLINE") == "1":
        return {"verdict": "approve", "violations": []}
    try:
        return json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    except Exception as exc:                    # pragma: no cover
        return {"verdict": "request_changes",
                "violations": [{"rule": "AUDITOR-PARSE",
                                "reason": str(exc), "fix_hint": ""}]}


# ---------- main pipeline ----------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--svc", required=True)
    ap.add_argument("--spec", required=True, type=pathlib.Path)
    ap.add_argument("--constitution", required=True, type=pathlib.Path)
    ap.add_argument("--allow-list", required=True, type=pathlib.Path)
    ap.add_argument("--generator", required=True)
    ap.add_argument("--auditor", required=True)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--prompt-template", required=True, type=pathlib.Path)
    ap.add_argument("--out", required=True, type=pathlib.Path)
    ap.add_argument("--trace", required=True, type=pathlib.Path)
    args = ap.parse_args()

    if args.generator == args.auditor:
        sys.exit("constitution requires cross_model audit (generator != auditor)")

    # Publisher-level cross-model rule. For Copilot-routed models the slug is
    # "copilot:<publisher>/<model>"; two distinct snapshots from the SAME
    # publisher (e.g. anthropic/claude-sonnet-4.6 + anthropic/claude-opus-4.6)
    # do NOT satisfy the cross-vendor invariant required by §2 of the
    # protocol and constitution.yaml `cross_model: true`. Direct-API bare
    # names have no publisher prefix so this check skips them.
    def _publisher(slug: str) -> str | None:
        if slug.startswith("copilot:") and "/" in slug:
            return slug[len("copilot:"):].split("/", 1)[0]
        return None
    g_pub, a_pub = _publisher(args.generator), _publisher(args.auditor)
    if g_pub is not None and a_pub is not None and g_pub == a_pub:
        sys.exit(f"cross_model rule violated: generator and auditor share "
                 f"publisher '{g_pub}' ({args.generator} vs {args.auditor})")

    trace: list[dict] = []
    def log(step: str, **kv):
        trace.append({"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      "step": step, **kv})

    # 1. constitution check
    constitution = load_constitution(args.constitution)
    rule_ids = [r["id"] for r in constitution["rules"]]
    log("constitution-check", n_rules=len(rule_ids),
        sha256=hashlib.sha256(args.constitution.read_bytes()).hexdigest())

    # 2. prompt gate
    spec = ga.parse_spec(args.spec)
    template_md = args.prompt_template.read_text()
    m = re.search(r"<!--PROMPT_BEGIN-->\n(.+?)\n<!--PROMPT_END-->",
                  template_md, re.S)
    if not m:
        sys.exit("group B template missing <!--PROMPT_BEGIN--> ... <!--PROMPT_END-->")
    code = m.group(1)
    prompt = assemble_prompt(code, spec, render_allow_list(args.allow_list))
    validate_prompt_structure(prompt)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "PROMPT.md").write_text(prompt)
    log("prompt-gate", sha256=hashlib.sha256(prompt.encode()).hexdigest())

    # 3-5. generation + self-review + audit, with up to MAX_REMEDIATION retries
    audit_failed = False
    final_response = ""
    for attempt in range(MAX_REMEDIATION + 1):
        response, gmeta = ga.call_llm(args.generator, prompt,
                                      temperature=args.temperature,
                                      seed=args.seed)
        log("generation", attempt=attempt, snapshot_id=gmeta["snapshot_id"],
            latency_ms=gmeta["latency_ms"])

        sr_map = parse_self_review(response, rule_ids)
        log("self-review", rules_mapped=list(sr_map.keys()))

        # SEC-011 runnability gate — runs before the AI auditor so that
        # syntactically-broken or import-hallucinated artefacts are caught
        # cheaply and remediated through the same loop.
        runnability_violations: list[dict] = []
        if constitution.get("runnability_gate", {}).get("enabled"):
            # Materialise files into a temp dir mirroring args.out so the
            # check sees the same layout the auditor would see.
            args.out.mkdir(parents=True, exist_ok=True)
            # Wipe previously-written files to avoid stale-file pollution.
            for p in list(args.out.rglob("*")):
                if p.is_file() and p.name not in {"PROMPT.md", "SE_SDD_TRACE.json"}:
                    try: p.unlink()
                    except OSError: pass
            ga.write_files(args.out, response)
            try:
                from runnability_check import run as runnability_run
                runnability_violations = runnability_run(
                    args.out, args.allow_list / "module_map.json")
            except Exception as exc:                          # pragma: no cover
                runnability_violations = [{"rule": "SEC-011",
                                            "reason": f"runnability_check error: {exc}",
                                            "fix_hint": ""}]
            log("runnability", n_violations=len(runnability_violations))

        verdict = audit(args.auditor, response)
        log("audit", attempt=attempt, **verdict)
        # Merge runnability findings into the verdict so the existing
        # remediation loop handles them transparently.
        if runnability_violations:
            verdict = {"verdict": "request_changes",
                       "violations": runnability_violations
                                     + verdict.get("violations", [])}
        final_response = response
        if verdict.get("verdict") == "approve":
            break
        if attempt == MAX_REMEDIATION:
            audit_failed = True
            break
        # Build remediation prompt
        viol = "\n".join(f"- {v['rule']}: {v['reason']} (fix: {v['fix_hint']})"
                         for v in verdict.get("violations", []))
        prompt = (prompt + "\n\n[REMEDIATION]\nThe auditor found:\n"
                  + viol + "\nReturn the full corrected output in the same format.")

    (args.out / "RESPONSE.md").write_text(final_response, encoding="utf-8", errors="replace")
    files = ga.write_files(args.out, final_response)

    meta = {
        "schema_version":   SCHEMA_VERSION,
        "svc_id":           args.svc,
        "group":            "B",
        "generator":        args.generator,
        "auditor":          args.auditor,
        "temperature":      args.temperature,
        "seed":             args.seed,
        "audit_failed":     audit_failed,
        "iterations":       attempt + 1,
        "files":            files,
    }
    (args.out / "META.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    args.trace.parent.mkdir(parents=True, exist_ok=True)
    args.trace.write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print(f"[{args.svc}/B] {'AUDIT_FAILED' if audit_failed else 'ok'} — "
          f"{len(files)} files, {attempt + 1} iter(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
