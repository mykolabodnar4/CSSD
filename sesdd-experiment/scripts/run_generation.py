#!/usr/bin/env python3
"""scripts/run_generation.py — Group A (Standard AI) driver.

Reads the user-story + acceptance criteria from a spec file, fills the
Group A prompt template, calls the chosen LLM, and stores PROMPT.md,
RESPONSE.md, META.json, and src/ files (parsed from the response).

This driver intentionally adds NO security guidance: Group A is the
baseline reproducing typical practice without an SDL wrapper.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, pathlib, re, sys, time

SCHEMA_VERSION = "1.0"


# ---------- spec & prompt helpers --------------------------------------------
def parse_spec(path: pathlib.Path) -> dict:
    """Extracts stack, user-story, acceptance criteria from a spec markdown."""
    text = path.read_text()
    def section(name: str) -> str:
        m = re.search(rf"^##\s+{re.escape(name)}\s*\n(.+?)(?=^##\s|\Z)",
                      text, re.S | re.M)
        return m.group(1).strip() if m else ""
    stack_m = re.search(r"^\*\*Stack:\*\*\s+(.+)$", text, re.M)
    return {
        "stack":  stack_m.group(1).strip() if stack_m else "",
        "story":  section("User story"),
        "ac":     section("Acceptance criteria"),
        "stride": section("Threat model (STRIDE, brief)"),
    }


def render_prompt(template: str, spec: dict) -> str:
    return (template
            .replace("{{STACK}}",                spec["stack"])
            .replace("{{USER_STORY}}",           spec["story"])
            .replace("{{ACCEPTANCE_CRITERIA}}",  spec["ac"]))


# ---------- LLM client (pluggable) -------------------------------------------
def call_llm(model: str, prompt: str, *, temperature: float, seed: int,
             max_tokens: int = 16384) -> tuple[str, dict]:
    """Returns (response_text, meta). Real LLM calls happen only in CI.

    In offline / unit-test mode (env SESDD_OFFLINE=1) returns a fixed
    deterministic stub so the rest of the pipeline can be exercised.
    """
    if os.environ.get("SESDD_OFFLINE") == "1":
        h = hashlib.sha256(prompt.encode()).hexdigest()[:12]
        stub = f"=== FILE: src/main.py ===\n```python\n# offline-stub {h}\n```\n"
        return stub, {"snapshot_id": "offline", "latency_ms": 0}

    if model.startswith("gpt-"):
        from openai import OpenAI       # type: ignore
        client = OpenAI()
        t0 = time.time()
        resp = client.chat.completions.create(
            model=model, temperature=temperature, seed=seed,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}])
        return resp.choices[0].message.content, {
            "snapshot_id": resp.model,
            "latency_ms":  int((time.time() - t0) * 1000),
        }

    if model.startswith("claude-"):
        import anthropic                # type: ignore
        client = anthropic.Anthropic()
        t0 = time.time()
        resp = client.messages.create(
            model=model, temperature=temperature,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}])
        return resp.content[0].text, {
            "snapshot_id": resp.model,
            "latency_ms":  int((time.time() - t0) * 1000),
        }

    raise SystemExit(f"unsupported model: {model}")


# ---------- response parsing -------------------------------------------------
FILE_BLOCK = re.compile(
    r"=== FILE: (?P<path>[^\n=]+?) ===\s*\n```(?P<lang>\w*)\n(?P<body>.*?)```",
    re.S)


def write_files(out_dir: pathlib.Path, response: str) -> list[str]:
    """Extracts ``=== FILE: path === ```lang\\n...``` `` blocks.

    The LLM-supplied path is treated as relative to the service root.
    Path-traversal (`..`, absolute paths) is rejected.
    """
    written = []
    base = out_dir.resolve()
    for m in FILE_BLOCK.finditer(response):
        rel = m.group("path").strip()
        rel_path = pathlib.Path(rel)
        if rel_path.is_absolute() or any(part == ".." for part in rel_path.parts):
            print(f"  ! refusing path-traversal target: {rel}", file=sys.stderr)
            continue
        target = (out_dir / rel_path).resolve()
        if not str(target).startswith(str(base) + os.sep) and target != base:
            print(f"  ! refusing escape: {target}", file=sys.stderr)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(m.group("body"))
        written.append(str(rel_path))
    return written


# ---------- main -------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True, choices=["A"])
    ap.add_argument("--svc", required=True)
    ap.add_argument("--spec", required=True, type=pathlib.Path)
    ap.add_argument("--model", required=True)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--prompt-template", required=True, type=pathlib.Path)
    ap.add_argument("--out", required=True, type=pathlib.Path)
    args = ap.parse_args()

    spec = parse_spec(args.spec)
    template_md = args.prompt_template.read_text()
    code_block = re.search(r"<!--PROMPT_BEGIN-->\n(.+?)\n<!--PROMPT_END-->",
                           template_md, re.S)
    if not code_block:
        sys.exit("group A template missing <!--PROMPT_BEGIN--> ... <!--PROMPT_END-->")
    prompt = render_prompt(code_block.group(1), spec)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "PROMPT.md").write_text(prompt)

    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    response, llm_meta = call_llm(args.model, prompt,
                                  temperature=args.temperature,
                                  seed=args.seed)
    finished = datetime.datetime.now(datetime.timezone.utc).isoformat()

    (args.out / "RESPONSE.md").write_text(response)
    files = write_files(args.out, response)

    meta = {
        "schema_version": SCHEMA_VERSION,
        "svc_id":   args.svc,
        "group":    "A",
        "model":    args.model,
        "snapshot_id": llm_meta["snapshot_id"],
        "temperature": args.temperature,
        "seed":     args.seed,
        "started_at":  started,
        "finished_at": finished,
        "latency_ms":  llm_meta["latency_ms"],
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "files": files,
        "retries": 0,
    }
    (args.out / "META.json").write_text(json.dumps(meta, indent=2))
    print(f"[{args.svc}/A] generated {len(files)} files via {args.model}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
