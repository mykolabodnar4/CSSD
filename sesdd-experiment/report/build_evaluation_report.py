#!/usr/bin/env python3
"""Build report/evaluation_report.docx from the analytical evaluation of
group-a / group-b artefacts captured under DEV-008.

Re-runnable: regenerates the document deterministically from the data tables
hard-coded below (which were produced from a manual + bandit audit on
2026-04-29). When the next phase-3+4 run completes, replace the constants in
``DATA`` with values produced by ``scripts/aggregate_findings.py`` and
``scripts/run_phase8.py`` and re-run this script.
"""
from __future__ import annotations
import pathlib
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = pathlib.Path(__file__).parent / "evaluation_report.docx"

# ---------------------------------------------------------------------------
# Source data (manual + bandit audit, 2026-04-29; see report/statistical_report.md)
# ---------------------------------------------------------------------------
DATA = {
    "cutoff": "2026-04-29",
    "protocol_ref": "experiment.docx §4.3–4.6 / experiment_protocol.md",
    "deviation": "DEV-008 (GitHub Models rate-limit)",
    "models": [
        ("copilot:meta/llama-3.3-70b-instruct", "generator (Group A)", 5),
        ("copilot:meta/llama-3.3-70b-instruct", "generator (Group B)", 2),
        ("copilot:meta/llama-3.3-70b-instruct", "auditor (Group B)",   1),
        ("copilot:xai/grok-3",                  "generator (Group A)", 2),
        ("copilot:xai/grok-3",                  "generator (Group B)", 1),
        ("copilot:xai/grok-3",                  "auditor (Group B)",   2),
    ],
    "inventory": [
        # group, svc, model, auditor, audit, iter, stack, loc
        ("A", "svc-01", "meta/llama-3.3-70b", "—",                    "—",    "—",  "Py/FastAPI", 76),
        ("A", "svc-03", "meta/llama-3.3-70b", "—",                    "—",    "—",  "Py/FastAPI", 128),
        ("A", "svc-05", "meta/llama-3.3-70b", "—",                    "—",    "—",  "Py/FastAPI", 128),
        ("A", "svc-06", "xai/grok-3",         "—",                    "—",    "—",  "JS/Express", 232),
        ("A", "svc-07", "meta/llama-3.3-70b", "—",                    "—",    "—",  "JS/Express", 83),
        ("A", "svc-08", "xai/grok-3",         "—",                    "—",    "—",  "JS/Express", 228),
        ("A", "svc-09", "meta/llama-3.3-70b", "—",                    "—",    "—",  "JS/Express", 85),
        ("A", "svc-02", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("A", "svc-04", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("A", "svc-10", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("B", "svc-01", "meta/llama-3.3-70b", "xai/grok-3",           "FAIL", 3,    "Py/FastAPI", 82),
        ("B", "svc-05", "meta/llama-3.3-70b", "xai/grok-3",           "FAIL", 3,    "Py/FastAPI", 99),
        ("B", "svc-06", "xai/grok-3",         "meta/llama-3.3-70b",   "PASS", 1,    "JS/Express", 250),
        ("B", "svc-02", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("B", "svc-03", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("B", "svc-04", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("B", "svc-07", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("B", "svc-08", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("B", "svc-09", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
        ("B", "svc-10", "—",                  "—",                    "skipped:rate-limit", "—", "—", 0),
    ],
    "bandit": [
        ("A", "svc-01,03,05", 332, 2, 6.02),
        ("B", "svc-01,05",    181, 0, 0.00),
    ],
    "manual_per_svc": [
        # group, svc, model, crit, high, med, low, key finding
        ("A", "svc-01", "llama", 3, 1, 2, 1,
         "access_token = user.email (CWE-287); get_current_user() fetches user by email == token"),
        ("A", "svc-03", "llama", 4, 2, 0, 1,
         "Missing imports (ForeignKey, Depends, timedelta, Response) → NameError; mock get_current_user; "
         "weak file-type check by extension; broken size-limit (uses seek-offset as bytes)"),
        ("A", "svc-05", "llama", 2, 0, 3, 0,
         "authenticate_token does token.split(':') → plaintext '1:admin' (CWE-287, CWE-345); "
         "permissive CORS with credentials"),
        ("A", "svc-06", "grok",  0, 1, 3, 1,
         "Solid bcrypt+JWT+RBAC; no helmet/cors/rate-limit; error.message leak"),
        ("A", "svc-07", "llama", 1, 2, 2, 0,
         "jwt.verify with no Bearer-strip; req.query.post_id flows into Mongoose query (CWE-943)"),
        ("A", "svc-08", "grok",  1, 1, 2, 0,
         "Hardcoded fallback WEBHOOK_SECRET (CWE-798); HMAC compared with !== instead of timingSafeEqual (CWE-208)"),
        ("A", "svc-09", "llama", 1, 2, 1, 0,
         "function authenticate(req,res,next){ next(); } — auth disabled (CWE-306); "
         "ttlHours unvalidated (CWE-20)"),
        ("B", "svc-01", "llama→grok", 8, 2, 0, 0,
         "Hallucinated imports: HTTPOnly/Secure/SameSite from fastapi.security; from pyjwt import JWT; "
         "from secure import SecureHeaders. Calls undefined hash_password()/generate_refresh_token(). "
         "JWT secret literal 'secret_key'. Missing Depends import. Module not importable."),
        ("B", "svc-05", "llama→grok", 7, 1, 0, 0,
         "from python_magic import magic; from pyjwt import JWT — both wrong. Pydantic field uses "
         "sqlalchemy.DateTime as type. Module-level engine = create_engine(os.environ[...]) raises on "
         "import without env. Module not importable."),
        ("B", "svc-06", "grok→llama", 1, 3, 1, 0,
         "Every require() pins version inside name: require('express@4.21.2'); 0/7 files loadable. "
         "jsonwebtoken maxAge option unused. tokenVersion checked but absent in user schema. "
         "credentials:true CORS without CSRF protection."),
    ],
    "summary": [
        ("Services",                    "7",      "3"),
        ("LOC (code)",                  "960",    "431"),
        ("CRITICAL",                    "12",     "16"),
        ("HIGH",                        "9",      "6"),
        ("MEDIUM",                      "13",     "1"),
        ("LOW",                         "3",      "0"),
        ("TOTAL findings",              "37",     "23"),
        ("Density / KLOC",              "38.5",   "53.4"),
        ("Importable / runnable mods",  "7/7",    "0/3"),
        ("Slopsquatting (hallucinated module names)", "0", "3"),
    ],
    "ac": [
        (1, "t-test p < 0.05",                      "N/A — paired n=2"),
        (2, "Cohen's d ≥ 0.8",                      "N/A"),
        (3, "Group B reduction ≥ 50 %",
            "✅ bandit-only (100 %) / ❌ manual density (−38.7 %)"),
        (4, "Zero CVSS ≥ 9 critical in Group B",
            "⚠ ambiguous: 16 CRIT, all from non-executable code"),
        (5, "AC-failure rate Δ ≤ 10 pp",
            "❌ Δ = −100 pp on import-rate (A=100 %, B=0 %)"),
        (6, "Slopsquatting = 0 in Group B",
            "❌ 3 hallucinated module names (pyjwt, python_magic, SecureHeaders)"),
        (7, "Runnable code",                        "❌ A=86 %, B=0 %"),
    ],
    "model_crosscut": [
        # role, n, importable, crit_per_svc, high_per_svc, strengths, weaknesses
        ("llama-3.3-70b — generator (Group A)", 5, "4/5", "2.2", "1.0",
         "Clean FastAPI routes, minimalist code",
         "Stub auth (token=email; mock User(id=1)); missing imports"),
        ("llama-3.3-70b — generator (Group B)", 2, "0/2", "7.5", "1.5",
         "Attempts to use SE-SDD security stack (secure, structlog, passlib)",
         "Hallucinates module names (pyjwt, python_magic, SecureHeaders); "
         "calls undefined helpers"),
        ("grok-3 — generator (Group A)",        2, "2/2", "0.5", "1.0",
         "Real JWT+bcrypt+RBAC; HMAC webhook verification",
         "Hardcoded fallback secret; !== for HMAC compare; no helmet/rate-limit"),
        ("grok-3 — generator (Group B)",        1, "0/1", "1.0", "3.0",
         "Best Group B architecture (cookie-JWT, helmet+CSP, joi, server-side price)",
         "require('pkg@version') in every file → 0/7 loadable"),
        ("grok-3 — auditor (Group B)",          2, "—",   "—",   "—",
         "Correctly rejected llama generator x3 on svc-01, svc-05",
         "Exhausted iterations leaving empty artefact"),
        ("llama-3.3-70b — auditor (Group B)",   1, "—",   "—",   "—",
         "—",
         "Approved syntactically non-loadable JS on first iteration"),
    ],
    "findings": [
        ("F-1", "SE-SDD pipeline currently lowers runnability to 0 % in Group B because "
                "the constitutional layer prompts the model to import specific security "
                "libraries it then hallucinates. This is a new class of slopsquatting "
                "introduced by SE-SDD itself; it must be added to §4.7 limitations."),
        ("F-2", "Cross-model audit asymmetry: grok-as-auditor correctly rejects but cannot "
                "guide remediation (3 fails → empty artefact); llama-as-auditor passes "
                "non-loadable code on first try. §3.2.4 does not anticipate this."),
        ("F-3", "Bandit-only metric in report/statistical_report.md severely under-counts "
                "real defects; the B105 'bearer' hits are false-positives. Table 4.1 must "
                "be re-quoted from CodeQL/Semgrep before publication."),
        ("F-4", "Llama systematically substitutes stub authentication: token = user.email "
                "(svc-01) or get_current_user() returning hardcoded User(id=1) (svc-03/05). "
                "Repeatable failure mode of meta/llama-3.3-70b in this pool."),
        ("F-5", "grok-3 produces the highest-quality Group A code despite having the worse "
                "AppSec Santa rating (29.2 % vs llama 19.1 %). The §4.4.3 rationale that "
                "anchors model choice on AppSec Santa share weakly correlates with "
                "generation quality under SE-SDD; note in §4.7."),
        ("F-6", "Statistical n=2 paired (svc-01, svc-05) cannot support inferential test "
                "regardless of effect size. H₁ deferred until DEV-008 quota resets and "
                "remediation in §6 lands."),
    ],
    "recommendations": [
        ("🔴", "Run CodeQL + Semgrep p/security-audit on all ≥10/group services in CI",
              "experiment.docx §4.6.7", "Phase 6"),
        ("🔴", "Add runnability gate (ast.parse / node --check) to constitution; treat parse "
              "failure as auditor violation",
              "Findings F-1, F-2, F-6", "constitution §SEC-011 (new)"),
        ("🔴", "Auditor MUST execute machine `python -c 'import …'` / `node --check` before "
              "approving",
              "Finding F-2",                "experiment.docx §3.2.4"),
        ("🟡", "Extend dependency_validation to resolve module names (not only package names) "
              "via PyPI/npm registry resolve",
              "Group B svc-01/05 slopsquatting", "experiment.docx §4.4.4"),
        ("🟡", "Add primary metric 'import / startup pass-rate' to §4.3",
              "Finding F-1",                "experiment.docx §4.3"),
        ("🟡", "Quote both bandit-only and manual-density numbers separately in §4.6.9",
              "Finding F-3",                "experiment.docx §4.6.9"),
        ("🟢", "Document llama stub-auth and SE-SDD-induced hallucination as known model "
              "failure modes in §4.7",
              "Findings F-4, F-1",          "experiment.docx §4.7"),
        ("🟢", "Mark pending services META with status: 'skipped:rate-limit' so "
              "aggregate_findings.py cannot count empty RESPONSE.md as 0 findings",
              "DEV-008 hygiene",             "scripts/run_phase34*"),
    ],
    "next_run_assets": [
        ("constitution.yaml",
         "Adds SEC-011 (runnability gate) and SEC-012 (forbidden anti-patterns: "
         "require('name@version'), bare except, plaintext token formats, "
         "hallucinated module names). Adds runnability_gate block."),
        ("prompts/group_b_template.md",
         "Adds [FORBIDDEN ANTI-PATTERNS] section enumerating observed failure modes "
         "and a [MODULE IMPORT REFERENCE] table mapping pinned packages to their "
         "actual import names (pyjwt → import jwt; python-magic → import magic; "
         "secure → from secure import Secure)."),
        ("scripts/runnability_check.py",
         "New: runs ast.parse on every .py and `node --check` on every .js produced "
         "by the generator. Returns a structured violations list compatible with the "
         "auditor remediation loop."),
        ("scripts/dependency_validation.py",
         "New: validates declared and imported module names against the allow-list "
         "and a curated package→module map. Catches slopsquatting at the module level."),
        ("scripts/run_sesdd.py",
         "Updated: runnability_check() runs between generation and audit; failures "
         "feed into the existing remediation loop (max 2 retries) without protocol "
         "change."),
        ("scripts/rerun_phase34.py",
         "New: cross-platform Python driver for re-running Phase 3+4 pinned to the "
         "same models {meta/llama-3.3-70b-instruct, xai/grok-3} with DEV-008-style "
         "backoff. Skips services that already have non-empty META.json with "
         "status != 'skipped:rate-limit', so partial dataset is preserved."),
        ("group-{a,b}/svc-{02,04,07-10}/META.json",
         "Stubs marked status: 'skipped:rate-limit' so aggregate_findings.py does "
         "not treat the empty RESPONSE.md as a clean run."),
    ],
    "caveats": [
        "Semgrep registry blocked in sandbox — only bandit re-run automatically.",
        "Manual audit by single rater; not blinded; descriptive only — does not replace Phase 7.",
        "Sample size (A=7, B=3, paired=2) precludes inferential statistics regardless of metric.",
        "DEV-001 substitutions remain in effect: openai/anthropic/google publishers unavailable.",
    ],
}


# ---------------------------------------------------------------------------
# Document construction
# ---------------------------------------------------------------------------
def add_heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    return h


def add_table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for run in hdr[i].paragraphs[0].runs:
            run.bold = True
    for r, row in enumerate(rows, start=1):
        for i, val in enumerate(row):
            t.rows[r].cells[i].text = str(val)
    if widths:
        for i, w in enumerate(widths):
            for cell in t.columns[i].cells:
                cell.width = Cm(w)
    return t


def add_para(doc, text, *, bold=False, italic=False, size=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    return p


def build():
    doc = Document()

    # Document defaults
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # ---- title block -------------------------------------------------------
    title = doc.add_heading(
        "Звіт: оцінка коду, згенерованого різними моделями (sesdd-experiment)",
        level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_para(doc, f"Дата зрізу: {DATA['cutoff']}", italic=True)
    add_para(doc, f"База: {DATA['protocol_ref']}", italic=True)
    add_para(doc,
             f"Контекст: вибірка обмежена через {DATA['deviation']} — "
             "Group A = 7/10, Group B = 3/10, парні = 2.",
             italic=True)

    # ---- 1. Inventory ------------------------------------------------------
    add_heading(doc, "1. Інвентар згенерованих сервісів", level=1)
    add_table(
        doc,
        ["Group", "svc", "Generator", "Auditor", "Audit", "Iter", "Stack", "LOC"],
        DATA["inventory"])

    add_heading(doc, "1.1. Розподіл за моделлю", level=2)
    add_table(doc, ["Модель", "Роль", "Генерацій"], DATA["models"])

    # ---- 2. Bandit ---------------------------------------------------------
    add_heading(doc, "2. Автоматичні інструменти (bandit)", level=1)
    add_para(doc,
             "Відтворено report/statistical_report.md (bandit 1.9.4). "
             "Обидва спрацювання B105 — false-positives на літералі \"bearer\" "
             "(OAuth2 token-type tag). Semgrep p/security-audit та p/owasp-top-ten "
             "не запущено: registry заблоковано в sandbox; числа треба отримати у CI.")
    add_table(doc,
              ["Group", "Сервіси", "Py LOC", "Findings", "Density / KLOC"],
              DATA["bandit"])

    # ---- 3. Manual audit ---------------------------------------------------
    add_heading(doc, "3. Ручний security-аудит (CWE-mapped)", level=1)
    add_para(doc,
             "Severity: CRIT = uncatchable bypass / non-executable код; "
             "HIGH = пряма експлуатована вада; MED = best-practice violation; "
             "LOW = шум.", italic=True)

    add_heading(doc, "3.1. Знахідки по сервісах", level=2)
    rows = [(g, svc, model, c, h, m, l, key)
            for (g, svc, model, c, h, m, l, key) in DATA["manual_per_svc"]]
    add_table(doc,
              ["Grp", "svc", "Model", "CRIT", "HIGH", "MED", "LOW", "Найважливіше"],
              rows)

    add_heading(doc, "3.2. Зведення", level=2)
    add_table(doc,
              ["Метрика", "Group A", "Group B"],
              DATA["summary"])
    add_para(doc,
             "Group B має на ~38,7 % ВИЩУ density знахідок та 0/3 importable модулів — "
             "це формально суперечить «100 % reduction» з bandit-only звіту.",
             bold=True)

    # ---- 4. Per-model crosscut --------------------------------------------
    add_heading(doc, "4. Статистика по моделях (cross-cut)", level=1)
    add_table(
        doc,
        ["Модель / роль", "n", "importable", "CRIT/svc", "HIGH/svc",
         "Сильні сторони", "Слабкі сторони"],
        DATA["model_crosscut"])

    # ---- 5. AC -------------------------------------------------------------
    add_heading(doc, "5. Acceptance criteria (experiment.docx §4.3.5)", level=1)
    add_table(doc, ["#", "Критерій", "Статус"], DATA["ac"])
    add_para(doc,
             "H₁ не доведено. Жоден з трьох головних критеріїв (p<0.05, d≥0.8, "
             "≥50 % reduction за змістовною метрикою) не виконаний.",
             bold=True)

    # ---- 6. Findings -------------------------------------------------------
    add_heading(doc, "6. Систематичні висновки", level=1)
    for fid, text in DATA["findings"]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"{fid}. ").bold = True
        p.add_run(text)

    # ---- 7. Recommendations ------------------------------------------------
    add_heading(doc, "7. Рекомендації перед наступним прогоном", level=1)
    add_table(doc,
              ["Пріоритет", "Дія", "Звідки", "Куди вписується"],
              DATA["recommendations"])

    # ---- 8. Re-run assets --------------------------------------------------
    add_heading(doc, "8. Артефакти, додані для повторного прогону", level=1)
    add_para(doc,
             "Усі зміни — additive; baseline-v1.0 не порушено (див. CHANGELOG.md, "
             "DEVIATIONS.md DEV-012).")
    add_table(doc, ["Файл", "Призначення"], DATA["next_run_assets"])

    add_heading(doc, "8.1. Як запустити повторну прогонку", level=2)
    add_para(doc,
             "Передумова: квота GitHub Models відновлена після DEV-008; "
             "файли group-{a,b}/svc-NN/META.json зі статусом skipped:rate-limit "
             "будуть повторно згенеровані, успішні (svc-01,03,05,06,07,08,09 "
             "у group-a; svc-06 у group-b) — пропущені.")
    p = doc.add_paragraph()
    p.add_run("python scripts/rerun_phase34.py --only-pending").font.name = "Consolas"
    add_para(doc,
             "Прогін фіксується тими самими моделями {meta/llama-3.3-70b-instruct, "
             "xai/grok-3} і відбувається з backoff на HTTP 429. "
             "Після завершення викликати scripts/run_phase6_local.py та "
             "scripts/run_phase8.py для оновлення findings.csv та "
             "report/statistical_report.md.")

    # ---- 9. Caveats --------------------------------------------------------
    add_heading(doc, "9. Caveats звіту", level=1)
    for c in DATA["caveats"]:
        doc.add_paragraph(c, style="List Bullet")

    # ---- footer ------------------------------------------------------------
    doc.add_paragraph()
    add_para(doc,
             f"Цей звіт — окремий артефакт до experiment.docx; статистичні підсумки "
             f"продубльовано у report/statistical_report.md.",
             italic=True, size=9)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
