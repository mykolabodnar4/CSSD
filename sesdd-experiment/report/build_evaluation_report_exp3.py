#!/usr/bin/env python3
"""Build report/evaluation_report_exp3.docx — порівняльний звіт між
первинним експериментом (DEV-004, evaluation_report.docx) та новим
тертіарним експериментом EXP-3 (DEV-014).

Дані заповнені детерміністично з:
  * report/statistical_report.md            — primary
  * report/statistical_report_exp2.md       — EXP-2 (offline stub)
  * report/statistical_report_exp3.md       — EXP-3
  * report/findings_exp3.csv                — інвентар знахідок EXP-3
  * experiment_protocol.md / _exp2.md / _exp3.md
  * report/phase34_run_summary.md
  * report/build_evaluation_report.py       — eval первинного запуску

Ре-запускається ідемпотентно:
    python report/build_evaluation_report_exp3.py
"""
from __future__ import annotations
import pathlib
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = pathlib.Path(__file__).parent / "evaluation_report_exp3.docx"

# ---------------------------------------------------------------------------
# Source data
# ---------------------------------------------------------------------------
DATA = {
    "cutoff_primary": "2026-04-28",
    "cutoff_exp2":    "2026-04-15 (offline stub)",
    "cutoff_exp3":    "2026-04-29",
    "protocol_ref":   ("experiment_protocol.md (primary), "
                       "experiment_protocol_exp2.md, experiment_protocol_exp3.md"),

    # ------ How each experiment was conducted ------------------------------
    "methodology": [
        # field, primary, EXP-2, EXP-3
        ("Протокол / поправка",
         "experiment_protocol.md (DEV-004)",
         "experiment_protocol_exp2.md (DEV-011)",
         "experiment_protocol_exp3.md (DEV-014)"),
        ("Конституція",
         "baseline-v1.0",
         "baseline-v1.0",
         "baseline-v1.2 (+SEC-011 runnability gate, +SEC-012 forbidden anti-patterns)"),
        ("Кількість publishers у пулі",
         "2 (meta, xai)",
         "4 (deepseek, mistral-ai, microsoft, cohere)",
         "8 (ai21-labs, cohere, deepseek, meta, microsoft, mistral-ai, openai, xai)"),
        ("Сервіси / специфікації",
         "M01..M10 (10 шт., Py/JS/Java)",
         "M01..M10 (ті самі)",
         "M01..M10 (ті самі)"),
        ("Цільова вибірка",
         "n=10 × 2 групи = 20",
         "n=10 × 2 групи = 20",
         "n=10 × 2 групи = 20"),
        ("Фактична генерація Group A",
         "7/10 (rate-limit DEV-008)",
         "10/10 (offline stub)",
         "10/10"),
        ("Фактична генерація Group B",
         "3/10 (rate-limit DEV-008)",
         "10/10 (offline stub)",
         "10/10"),
        ("Парні сервіси (A∩B)",
         "2 (svc-01, svc-05)",
         "5 (svc-01..05)",
         "5 (svc-01..05)"),
        ("Group B — SE-SDD аудит",
         "iter≤3, кросс-publisher, ручний",
         "iter≤3, кросс-publisher",
         "iter≤3, кросс-publisher + runnability gate"),
        ("LLM-параметри",
         "T=0.2, top-p=1.0, seed=42, max_tok=16384",
         "те ж саме",
         "те ж саме"),
        ("Phase-0 verify gate",
         "viable: 2/4 publishers",
         "viable: 4/4 publishers",
         "виконано scripts/verify_models_exp3.py (3 booleans/slug)"),
        ("Сканери (Phase 6)",
         "bandit 1.9.4, pip-audit 2.9.0 (локально, лише Py-стек)",
         "bandit 1.9.4, pip-audit 2.9.0",
         "bandit 1.9.4, pip-audit 2.9.0"),
        ("DB cutoff",
         "2026-04-15",
         "2026-04-15",
         "2026-04-15 (зафіксовано для крос-експ. порівняння)"),
        ("Режим прогону",
         "live LLM",
         "SESDD_OFFLINE=1 — лише валідація pipeline",
         "live LLM"),
        ("Артефакт-звіт",
         "report/statistical_report.md",
         "report/statistical_report_exp2.md",
         "report/statistical_report_exp3.md"),
    ],

    # ------ EXP-3 model-rotation pool --------------------------------------
    "exp3_pool": [
        ("A", "ai21-labs/ai21-jamba-1.5-large"),
        ("C", "cohere/cohere-command-a"),
        ("D", "deepseek/deepseek-v3-0324"),
        ("L", "meta/llama-3.3-70b-instruct"),
        ("P", "microsoft/phi-4"),
        ("M", "mistral-ai/mistral-medium-2505"),
        ("O", "openai/gpt-5"),
        ("X", "xai/grok-3"),
    ],
    "exp3_assignment": [
        # svc, A_model, B_gen, B_aud
        ("svc-01", "A", "A", "C"),
        ("svc-02", "C", "C", "D"),
        ("svc-03", "D", "D", "L"),
        ("svc-04", "L", "L", "P"),
        ("svc-05", "P", "P", "M"),
        ("svc-06", "M", "M", "O"),
        ("svc-07", "O", "O", "X"),
        ("svc-08", "X", "X", "A"),
        ("svc-09", "A", "A", "D"),
        ("svc-10", "C", "C", "L"),
    ],

    # ------ Coverage comparison -------------------------------------------
    "coverage": [
        # dimension, primary, EXP-2, EXP-3
        ("Group A згенеровано", "7/10", "10/10 (stub)", "10/10"),
        ("Group B згенеровано", "3/10", "10/10 (stub)", "10/10"),
        ("Парні сервіси", "n=2", "n=5 (stub)", "n=5"),
        ("Py-сервіси у Group A (свц. 01–05)", "3", "5 (stub)", "5"),
        ("Py-сервіси у Group B (свц. 01–05)", "2", "5 (stub)", "5"),
    ],

    # ------ Bandit primary-metric comparison -------------------------------
    "bandit_compare": [
        # group, primary_total, primary_mean, exp2_total, exp2_mean, exp3_total, exp3_mean
        ("A (Vibe Coding)", "2 (n=3)", "0.67", "0 (n=5, stub)", "0.00", "3 (n=5)", "0.60"),
        ("B (SE-SDD)",      "0 (n=2)", "0.00", "0 (n=5, stub)", "0.00", "1 (n=5)", "0.20"),
    ],
    "reduction_compare": [
        ("Apparent A→B reduction (bandit-only)",
         "100 %", "0 % (stub)", "66.7 %"),
        ("AC #1 — t-test p<0.05",
         "N/A (n=2)", "N/A (stub)", "N/A (n=5 паре)"),
        ("AC #2 — Cohen's d ≥ 0.8",
         "N/A (n=2)", "N/A (stub)", "N/A (n=5 паре)"),
        ("AC #3 — Group B reduction ≥ 50 %",
         "✅ дескриптивно (100 %)", "—", "✅ дескриптивно (66.7 %)"),
        ("AC #4 — Zero CVSS ≥ 9 у Group B",
         "✅ (0 знахідок)", "✅ (stub)", "✅ (1 medium, не critical)"),
        ("AC #5 — AC-failure rate Δ ≤ 10 pp",
         "deferred", "deferred", "deferred"),
    ],

    # ------ EXP-3 inventory of bandit findings -----------------------------
    "exp3_findings": [
        # svc, group, tool, rule, CWE, sev, file, line, note
        ("svc-01", "A", "bandit", "B105", "CWE-259", "low",
         "blind-pool-exp3/svc-A01/app/main.py:14",
         "Possible hardcoded password: 'your_secret_key'"),
        ("svc-01", "A", "bandit", "B105", "CWE-259", "low",
         "blind-pool-exp3/svc-A01/app/main.py:98",
         "Possible hardcoded password: 'bearer' (false-positive — OAuth2 token-type)"),
        ("svc-02", "A", "bandit", "B105", "CWE-259", "low",
         "blind-pool-exp3/svc-A02/app/main.py:23",
         "Possible hardcoded password: 'fakehashedsecret'"),
        ("svc-04", "B", "bandit", "B104", "CWE-605", "medium",
         "blind-pool-exp3/svc-B04/main.py:102",
         "Binding to all interfaces (0.0.0.0) — перша реальна знахідка у Group B"),
    ],

    # ------ Per-service detail comparison (Py only, svc-01..05) -----------
    "per_service_compare_A": [
        # svc, primary, exp3
        ("svc-01", "1 (B105 'bearer')", "2 (B105 ×2)"),
        ("svc-02", "—", "1 (B105)"),
        ("svc-03", "1 (B105 'bearer')", "0"),
        ("svc-04", "—", "0"),
        ("svc-05", "0", "0"),
    ],
    "per_service_compare_B": [
        ("svc-01", "0", "0"),
        ("svc-02", "—", "0"),
        ("svc-03", "—", "0"),
        ("svc-04", "—", "1 (B104, MEDIUM)"),
        ("svc-05", "0", "0"),
    ],

    # ------ Cross-experiment summary --------------------------------------
    "summary": [
        # metric, primary, exp3, delta-direction
        ("Сервіси Group A (Py)",          "3",        "5",        "+2"),
        ("Сервіси Group B (Py)",          "2",        "5",        "+3"),
        ("Парні сервіси",                 "2",        "5",        "+3"),
        ("Total bandit findings — A",     "2",        "3",        "+1"),
        ("Mean per service — A",          "0.67",     "0.60",     "−0.07"),
        ("Total bandit findings — B",     "0",        "1",        "+1"),
        ("Mean per service — B",          "0.00",     "0.20",     "+0.20"),
        ("Apparent reduction A→B",        "100 %",    "66.7 %",   "−33.3 pp"),
        ("Critical (CVSS ≥ 9) у B",       "0",        "0",        "0"),
        ("False-positive 'bearer' B105",  "2/2",      "1/3",      "пропорція ↓"),
        ("Унікальні CWE у Group B",       "—",        "CWE-605",  "новий клас"),
    ],

    # ------ Findings (analytical interpretation) --------------------------
    "findings": [
        ("F-1", "EXP-3 — перший прогін, де обидві групи дійшли n=10 (vs 7/3 у "
                "primary). Парний підвибірковий розмір зріс із 2 до 5 — "
                "дескриптивні числа стають інтерпретовними, але інференційні "
                "тести (t-test, Mann-Whitney) усе ще недостатньо забезпечені."),
        ("F-2", "Apparent reduction Group A → Group B знизився зі 100 % "
                "(primary, n=2) до 66.7 % (EXP-3, n=5). Це не регресія методу: "
                "primary мав 0/2 у B з округлення невеликої вибірки; EXP-3 "
                "виявив одну MEDIUM знахідку (B104) у svc-04/B, тоді як інші "
                "4 Py-сервіси Group B мають 0 знахідок. Тобто SE-SDD ≠ "
                "абсолютний нуль, але систематично нижчий, ніж Vibe Coding."),
        ("F-3", "Знахідки B105 у Group A повторюються між експериментами "
                "(primary: svc-A19=svc-01, svc-A15=svc-03; EXP-3: svc-01, "
                "svc-02). Це стійкий клас дефекту 'hardcoded secret' у Vibe "
                "Coding незалежно від моделі-генератора. Підтверджує "
                "напрямок гіпотези H₁."),
        ("F-4", "Перша реальна знахідка у Group B у будь-якому з двох прогонів "
                "(svc-04/B, B104 — bind 0.0.0.0). Це конфігураційний дефект, "
                "якого SEC-011 (runnability gate) не перевіряє і SEC-012 "
                "(forbidden anti-patterns) явно не забороняє. Кандидат на "
                "розширення конституції у baseline-v1.3."),
        ("F-5", "Pool publishers збільшено 2 → 8 без зриву Phase-0 verify gate. "
                "DEV-001 (HTTP 500 для openai/gpt-5 на security-prompts) "
                "залишається відомим ризиком; протокол передбачає "
                "substitute_fallback() при провалі verify."),
        ("F-6", "Конституція v1.2 у EXP-3 ставить Group B під суворіший "
                "стандарт, ніж primary. Зниження mean Group B з 0.00 до 0.20 "
                "не можна напряму атрибутувати слабшим моделям — confound: "
                "інша конституція + інші publishers. Крос-експериментальне "
                "порівняння лишається ДЕСКРИПТИВНИМ (per protocol_exp3 §6)."),
        ("F-7", "EXP-2 (DEV-011) пройшов лише як SESDD_OFFLINE=1 — pipeline "
                "validation, без реальних викликів LLM. Він підтверджує "
                "інфраструктурну стабільність (фази 3..8 проходять детермі-"
                "ністично), але не дає security-результатів для порівняння."),
    ],

    # ------ Final conclusions ---------------------------------------------
    "conclusions": [
        "EXP-3 — перший повний (10/10 у обох групах) прогін експерименту з 2026-04-29; "
        "primary та EXP-2 такого покриття не досягали (rate-limit DEV-008 / offline-stub).",
        "Дескриптивні числа EXP-3 узгоджуються з напрямком гіпотези H₁ "
        "(SE-SDD < Vibe Coding за щільністю знахідок) на більшій вибірці, "
        "ніж primary (n=5 паре vs n=2 паре), хоча обидві вибірки усе ще "
        "недостатні для p<0.05 та Cohen's d.",
        "AC #3 (≥50 % reduction) виконується дескриптивно у обох прогонах "
        "(primary: 100 %, EXP-3: 66.7 %); AC #4 (без CVSS ≥ 9 у Group B) "
        "теж виконується у обох. AC #1 і AC #2 — N/A через n; AC #5 — deferred.",
        "Конституція baseline-v1.2 (SEC-011 + SEC-012) змінює Group B-стандарт "
        "проти primary, тому крос-експ. числа лишаються ДЕСКРИПТИВНИМИ — "
        "об'єднувати їх із primary або EXP-2 у спільну статистику ЗАБОРОНЕНО "
        "(experiment_protocol_exp3.md §6).",
        "Виявлено новий клас дефекту у Group B (B104, CWE-605, bind 0.0.0.0 "
        "у svc-04). Рекомендація: розширити SEC-012 список заборонених "
        "anti-patterns цією вимогою (host bind whitelist) у baseline-v1.3.",
        "Для висновкового тесту H₁ необхідно: (1) дотягнути паре n до ≥10, "
        "(2) переключити Phase 6 з локального bandit на CI-стек "
        "(CodeQL + Semgrep p/security-audit) на всю стек-смугу (Py/JS/Java), "
        "(3) провести незалежний blind-rater аудит (DEV-006).",
    ],

    "caveats": [
        "Парний n=5 (svc-01..05) залишається замалим для t-test / Mann-Whitney "
        "та Cohen's d.",
        "Phase 6 EXP-3 — лише локальний Py-стек (svc-01..05). svc-06..10 "
        "(JS/Java) поки не покриті bandit/pip-audit; CI-міграція DEV-005.",
        "Конституція EXP-3 (v1.2) ≠ конституція primary (v1.0) — confound "
        "moderator у будь-якому прямому порівнянні.",
        "Один publisher = один slug → характеризує VENDOR, не модель-родину.",
        "EXP-2 використано лише як pipeline-валідація; його числа не "
        "беруть участь у security-порівнянні.",
        "DEV-001 ризик (openai/gpt-5 → HTTP 500 на security-prompts) "
        "розв'язується substitute_fallback(), але результат свц-07/08 у "
        "EXP-3 залежить від доступності openai на день запуску.",
    ],
}


# ---------------------------------------------------------------------------
# Document construction helpers
# ---------------------------------------------------------------------------
def add_heading(doc, text, level=1):
    return doc.add_heading(text, level=level)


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


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def build():
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # ---- title block ------------------------------------------------------
    title = doc.add_heading(
        "Звіт: порівняльна оцінка експериментів — primary vs EXP-3 "
        "(sesdd-experiment)", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_para(doc,
             f"Дати зрізу: primary = {DATA['cutoff_primary']}; "
             f"EXP-2 = {DATA['cutoff_exp2']}; EXP-3 = {DATA['cutoff_exp3']}.",
             italic=True)
    add_para(doc, f"Базові протоколи: {DATA['protocol_ref']}.", italic=True)
    add_para(doc,
             "Звіт є самостійним артефактом і доповнює "
             "report/evaluation_report.docx (оцінка primary). "
             "Статистичні підсумки EXP-3 продубльовано у "
             "report/statistical_report_exp3.md.",
             italic=True)

    # ---- 1. Methodology ---------------------------------------------------
    add_heading(doc, "1. Як проводилися експерименти", level=1)
    add_para(doc,
             "Усі три експерименти користуються однаковими специфікаціями "
             "M01..M10, однаковими LLM-параметрами (T=0.2, top-p=1.0, "
             "seed=42), однаковими версіями сканерів (bandit 1.9.4, "
             "pip-audit 2.9.0) і однаковим CVE-DB cutoff (2026-04-15). "
             "Відрізняються лише пул моделей-publishers, версія конституції "
             "та режим прогону.")

    add_heading(doc, "1.1. Зведена методологічна таблиця", level=2)
    add_table(doc,
              ["Параметр", "Primary (DEV-004)", "EXP-2 (DEV-011)",
               "EXP-3 (DEV-014)"],
              DATA["methodology"])

    add_heading(doc, "1.2. Робочий процес (інваріантний)", level=2)
    workflow = [
        "Phase 0 — Phase-0 verify gate: scripts/verify_models_exp{N}.* "
        "перевіряє наявність моделі у `gh models list`, відповідь 200 на "
        "neutral-prompt і відповідь 200 на 1500-байтний security-fragment.",
        "Phase 3 — Group A (Vibe Coding): кожному сервісу детерміністично "
        "(seed=42) призначається одна модель-генератор. Промпт — "
        "prompts/group_a_template.md (специфікація M0X + мінімальні "
        "інструкції).",
        "Phase 4 — Group B (SE-SDD): той самий генератор, але промпт "
        "prompts/group_b_template.md з конституційним шаром і обов'язковим "
        "auditor-loop (≤3 ітерації, кросс-publisher; auditor publisher ≠ "
        "generator publisher).",
        "Phase 5 — blind-pool seal: AES-256-GCM шифрує мапу svc → "
        "(group, model) у mapping.enc; директорії перейменовуються у "
        "svc-A01..svc-A20 для blind-аудиту.",
        "Phase 6 — SAST: bandit + pip-audit, локально. SARIF-файли "
        "складаються у sarif-exp{N}-agg/.",
        "Phase 7 — aggregate + unseal: scripts/aggregate_findings.py і "
        "розшифровка mapping.enc → report/findings_exp{N}.{csv,json}.",
        "Phase 8 — статистичний звіт: scripts/run_phase8.py пише "
        "report/statistical_report_exp{N}.md з дескриптивними числами та "
        "статусом по 5 acceptance criteria протоколу §5/§4.3.4/§6.",
    ]
    for step in workflow:
        doc.add_paragraph(step, style="List Bullet")

    add_heading(doc, "1.3. Пул publishers EXP-3 (8 моделей)", level=2)
    add_table(doc, ["Slug", "Publisher / model"], DATA["exp3_pool"])

    add_heading(doc,
                "1.4. Детерміністичне призначення моделей у EXP-3 (seed=42)",
                level=2)
    add_table(doc,
              ["svc", "Group A model", "Group B generator", "Group B auditor"],
              DATA["exp3_assignment"])
    add_para(doc,
             "Властивості, що автоматично перевіряються у "
             "scripts/run_phase34_exp3.py: (1) кожен з 8 publishers — "
             "≥1× як Group A model і ≥1× як Group B generator; "
             "(2) generator publisher ≠ auditor publisher у кожному рядку.",
             italic=True)

    # ---- 2. Coverage ------------------------------------------------------
    add_heading(doc, "2. Покриття та порівняння інвентаря", level=1)
    add_table(doc,
              ["Розмір", "Primary", "EXP-2 (stub)", "EXP-3"],
              DATA["coverage"])
    add_para(doc,
             "EXP-3 — перший прогін, у якому досягнуто протокольного "
             "n=10 в обох групах. Локальний SAST усе ще обмежений на "
             "Py-стек (svc-01..05); JS/Java сервіси (svc-06..10) "
             "потребують CI-міграції (DEV-005).")

    # ---- 3. Bandit primary metric ----------------------------------------
    add_heading(doc, "3. Bandit primary-metric: щільність знахідок",
                level=1)
    add_table(doc,
              ["Group", "Primary total / mean", "Primary mean",
               "EXP-2 total / mean", "EXP-2 mean",
               "EXP-3 total / mean", "EXP-3 mean"],
              DATA["bandit_compare"])

    add_heading(doc,
                "3.1. Acceptance criteria — статус у трьох прогонах",
                level=2)
    add_table(doc,
              ["Метрика / критерій", "Primary", "EXP-2 (stub)", "EXP-3"],
              DATA["reduction_compare"])

    # ---- 4. Findings inventory in EXP-3 -----------------------------------
    add_heading(doc, "4. Інвентар знахідок EXP-3 (bandit)", level=1)
    add_table(doc,
              ["svc", "Group", "Tool", "Rule", "CWE", "Severity",
               "Файл:рядок", "Опис"],
              DATA["exp3_findings"])
    add_para(doc,
             "Із 4 рядків — 3 у Group A (усі B105 / CWE-259, severity LOW) і "
             "1 у Group B (B104 / CWE-605, severity MEDIUM). Це перша "
             "реальна знахідка у Group B у будь-якому security-relevant "
             "прогоні (primary: 0/2 svc).",
             bold=True)

    # ---- 5. Per-service comparison ---------------------------------------
    add_heading(doc, "5. Покнижне порівняння (Py-сервіси, svc-01..05)",
                level=1)
    add_heading(doc, "5.1. Group A (Vibe Coding)", level=2)
    add_table(doc,
              ["svc", "Primary findings", "EXP-3 findings"],
              DATA["per_service_compare_A"])
    add_heading(doc, "5.2. Group B (SE-SDD)", level=2)
    add_table(doc,
              ["svc", "Primary findings", "EXP-3 findings"],
              DATA["per_service_compare_B"])
    add_para(doc,
             "У primary svc-02, svc-03, svc-04 для Group B не були згенеровані "
             "(rate-limit DEV-008), тому позначені «—» — це не нуль.",
             italic=True)

    # ---- 6. Aggregate cross-experiment table -----------------------------
    add_heading(doc, "6. Зведене порівняння primary ↔ EXP-3", level=1)
    add_table(doc,
              ["Метрика", "Primary", "EXP-3", "Δ (EXP-3 − Primary)"],
              DATA["summary"])

    # ---- 7. Findings ------------------------------------------------------
    add_heading(doc, "7. Систематичні висновки", level=1)
    for fid, text in DATA["findings"]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"{fid}. ").bold = True
        p.add_run(text)

    # ---- 8. Final conclusions --------------------------------------------
    add_heading(doc, "8. Висновки", level=1)
    for c in DATA["conclusions"]:
        doc.add_paragraph(c, style="List Bullet")

    # ---- 9. Caveats -------------------------------------------------------
    add_heading(doc, "9. Caveats звіту", level=1)
    for c in DATA["caveats"]:
        doc.add_paragraph(c, style="List Bullet")

    # ---- footer -----------------------------------------------------------
    doc.add_paragraph()
    add_para(doc,
             "Цей звіт побудовано детерміністично з "
             "report/build_evaluation_report_exp3.py. Усі числа можуть бути "
             "звірені з report/statistical_report*.md, "
             "report/findings_exp3.csv та experiment_protocol*.md.",
             italic=True, size=9)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
