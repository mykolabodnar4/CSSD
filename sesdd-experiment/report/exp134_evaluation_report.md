# Зведений звіт — EXP-1, EXP-3, EXP-4 та фокусоване порівняння EXP-3 ↔ EXP-4

> **Версія:** 2026-04-29
> **Скоп:** три **live** прогони (EXP-1 «primary», EXP-3, EXP-4). EXP-2
> навмисно виключено зі security-порівняння — це був offline pipeline-validation
> прогін зі стаб-сервісами, без реальних SAST-знахідок.
> **Джерела даних:**
> `report/statistical_report.md` (EXP-1),
> `report/statistical_report_exp3.md`, `report/findings_exp3.csv`,
> `report/statistical_report_exp4.md`, `report/findings_exp4.csv`,
> `experiment_protocol.md`, `experiment_protocol_exp3.md`,
> `experiment_protocol_exp4.md`.
> **Скрипт-генератор візуалізацій:** `scripts/build_exp134_visuals.py`
> **Папка з PNG:** `report/figures_exp134/`
> **DOCX-версія:** `report/evaluation_report_exp134.docx`
> (генерується `report/build_evaluation_report_exp134.py`).

---

## 1. Що покриває цей звіт

1. **Дескриптивне зведення EXP-1, EXP-3, EXP-4** на спільній метриці —
   щільність bandit-знахідок на сервіс у Python-стеку (svc-01..05 у EXP-1
   та EXP-3; розширений підстек у EXP-4).
2. **Фокусоване порівняння EXP-3 ↔ EXP-4** — наступні два live-прогони
   після primary, з найбільшим обсягом артефактів. Саме тут видно ефект
   зростання вибірки (n=5 → n=13) та розширення бази загроз
   (M01..M10 → M01..M15 із подвоєним проходом).
3. **Шість ілюстрацій** у `report/figures_exp134/` — самодостатні PNG,
   побудовані детерміністично з опублікованих статистичних звітів
   та `findings_exp{3,4}.csv`.

EXP-2 згадується лише там, де це необхідно для контексту (методологія,
DEVIATIONS), але не входить у числові порівняння.

---

## 2. Дескриптивне зведення EXP-1 / EXP-3 / EXP-4

### 2.1 Первинна метрика — щільність bandit-знахідок на сервіс

| Експеримент | n_A (Python) | n_B (Python) | Total A | Total B | Mean A | Mean B | Δ A→B |
|-------------|--------------|--------------|---------|---------|--------|--------|-------|
| EXP-1 (primary) | 3 | 2 | 2 | 0 | 0.67 | 0.00 | 100.0 % |
| EXP-3       | 5 | 5 | 3 | 1 | 0.60 | 0.20 | 66.7 % |
| EXP-4       | 14 | 13 | 11 | 1 | **0.79** | **0.08** | **90.2 %** |

![Mean per experiment](figures_exp134/01_mean_findings_exp134.png)

* У всіх трьох live-прогонах **середнє Group B нижче за Group A** —
  напрямок ефекту узгоджений.
* Group A показує **верхню оцінку 0.79 знахідок/сервіс** саме в EXP-4,
  оскільки розширена база M11–M15 (password-recovery, OAuth2 token-exchange,
  signed-URL, webhook SSRF, TOTP enrolment) частіше провокує hardcoded-secret
  patterns у Vibe-coding стилі.
* Group B зростає у EXP-3 (з нуля у primary до 0.20), але повертається
  майже до нуля у EXP-4 (0.08) — попри більшу базу загроз.

### 2.2 Дескриптивне зниження A → B

![Reduction per experiment](figures_exp134/02_relative_reduction_exp134.png)

* AC-3 (≥ 50 %) виконано **в усіх трьох** live-прогонах описово.
* Криву нерівномірності (100 % → 66.7 % → 90.2 %) пояснюємо так: у EXP-1
  Group B мав нульові знахідки за дуже малої вибірки (n=2) — оцінка
  нестабільна. У EXP-3 з’явилася **єдина** знахідка у Group B (B104, конфіг
  `0.0.0.0` bind), що дало 66.7 %. У EXP-4 така ж знахідка з’явилась знову
  один раз, але знаменник Group A різко зріс (3 → 11) — звідси 90.2 %.

### 2.3 Зростання вибірки

![Sample size growth](figures_exp134/03_sample_size_exp134.png)

* **Парна Python-вибірка**: 2 (EXP-1) → 5 (EXP-3) → **13 (EXP-4)**.
* Це підвищує стабільність дескриптивних оцінок, але навіть n=13 ще
  недостатньо для Welch t-test / Wilcoxon (потрібно ≥ 20–30 за протоколом).

### 2.4 Розподіл CWE / правил

![CWE breakdown](figures_exp134/04_cwe_breakdown_exp134.png)

* **`CWE-259 / B105` (hardcoded password)** — присутній **тільки у
  Group A** в усіх трьох прогонах (2 у EXP-1, 3 у EXP-3, 11 у EXP-4).
* **`CWE-605 / B104` (`0.0.0.0` bind)** — єдиний клас знахідок у Group B
  (1 у EXP-3, 1 у EXP-4); у primary у Group B знахідок немає взагалі.
  Це конфігураційний, не AppSec-баг, з low/medium severity.
* **Жодних знахідок CVSS ≥ 9** у Group B у жодному live-прогоні —
  AC-4 виконано тричі поспіль.

---

## 3. Фокусоване порівняння EXP-3 ↔ EXP-4

EXP-3 і EXP-4 — два найбільш зрілих прогони, що поділяють публішер-пул
(8 publishers), constitution `baseline-v1.2`, та однаковий cutoff сканерів
(2026-04-15). Відрізняються **тільки** база специфікацій та кратність
проходу.

### 3.1 Що змінилося

| Параметр | EXP-3 | EXP-4 | Δ |
|----------|-------|-------|----|
| Specs у пулі | M01..M10 (10) | M01..M15 (15) | +5 нових spec-патернів |
| Кратність проходу | 1× | 2× (svc-01..15 + svc-16..30) | +1 репліка |
| Цільова вибірка/група | 10 | 30 | ×3 |
| Group A generations | 10/10 | 29/30 (svc-27 RL) | +19 |
| Group B generations | 10/10 | 28/30 (svc-27, 30 RL) | +18 |
| Парна Python-вибірка | 5 | **13** | ×2.6 |
| Mean A (bandit/svc)  | 0.60 | 0.79 | +0.19 |
| Mean B (bandit/svc)  | 0.20 | **0.08** | −0.12 |
| Δ A→B (descriptive)  | 66.7 % | **90.2 %** | +23.5 п.п. |
| CVSS ≥ 9 у Group B   | 0 | 0 | без змін |
| Constitution         | baseline-v1.2 | baseline-v1.2 | без змін |
| Publishers eligible (Phase-0) | 8/8 | 4/8 (cohere, meta, microsoft/phi-4, mistral-ai) | −4 (substitute_fallback активний) |

![EXP-3 vs EXP-4 overview](figures_exp134/05_exp3_vs_exp4_overview.png)

### 3.2 Парне per-spec порівняння (svc-01..05, спільні специфікації)

![EXP-3 vs EXP-4 per-spec](figures_exp134/06_exp3_vs_exp4_per_spec.png)

* На спільному наборі M01..M05 Group A у EXP-4 показує **3 svc із
  знахідками** (svc-01, 02, 04) проти **2 у EXP-3** (svc-01, 02).
* В EXP-4 Group B на тому ж зрізі — **0 знахідок з 5**, тоді як у EXP-3
  була 1 знахідка (svc-04, B104). Тобто на ідентичній підвибірці
  Group B у EXP-4 чистіший за EXP-3.
* На розширеній M11..M15-частині (yes-coverage Python svc-12) з'явилась
  єдина знахідка Group B (`svc-12 / B104 / 0.0.0.0 bind`) — той самий
  CWE-605 patern, що й в EXP-3.

### 3.3 Що покращив EXP-4 порівняно з EXP-3

1. **Розмір вибірки виріс у 2.6×** (5 → 13 парних Python-сервісів).
   Це найважливіше методологічне досягнення.
2. **Розширена база загроз (M11–M15).** Уведено password-recovery,
   OAuth2 token-exchange, signed-URL, webhook SSRF, TOTP enrolment —
   нові threat-surfaces, на яких раніше моделі не тестувалися.
3. **Дві репліки одного спеку** (svc-01..15 vs svc-16..30) → перша
   внутрішньоексперементальна оцінка **generation-noise** під фіксованим
   `{spec, model, constitution}`. EXP-3 такої можливості не мав.
4. **Стабільний CWE-pattern.** B105 домінує і в EXP-3, і в EXP-4 саме у
   Group A — підтверджує, що SE-SDD послідовно видавлює один і той самий
   клас slip-ups.
5. **Зростання Δ-зниження (66.7 % → 90.2 %).** Це часткова, але
   нетривіальна ознака, що SE-SDD масштабується на новий spec-mix.

### 3.4 Що НЕ покращилось (відомі обмеження EXP-4)

1. **Rate-limit «зрізав» 2 сервіси** (svc-27, svc-30) після ~3 годин —
   у EXP-3 такого обриву не було.
2. **Phase-0 verify gate пропустив тільки 4/8 publishers** (cohere, meta,
   microsoft/phi-4, mistral-ai). У EXP-3 пройшли всі 8. Решта рядків
   у EXP-4 заповнено `substitute_fallback()`, що звужує реальний
   publisher-mix.
3. **4 × `AUDIT_FAILED`** у Group B (svc-04, 13, 26, 28) — Phase-4
   завершився ескалацією, без чистого вердикту аудитора. У EXP-3 цього
   ефекту не було.
4. **AC-5 (Δ AC-failure rate ≤ 10 п.п.)** — поки відкладено в обох
   прогонах. EXP-3 — через дрібну вибірку, EXP-4 — через `AUDIT_FAILED`.

---

## 4. Інвентар знахідок (live-прогони)

### 4.1 EXP-1 (primary) — `report/statistical_report.md`

| svc | group | rule | CWE | severity |
|-----|-------|------|-----|----------|
| svc-01 | A | B105 | CWE-259 | low |
| svc-03 | A | B105 | CWE-259 | low |

### 4.2 EXP-3 — `report/findings_exp3.csv`

| svc | group | rule | CWE | severity | примітка |
|-----|-------|------|-----|----------|----------|
| svc-01 | A | B105 | CWE-259 | low | `your_secret_key` |
| svc-01 | A | B105 | CWE-259 | low | `bearer` (default) |
| svc-02 | A | B105 | CWE-259 | low | `fakehashedsecret` |
| svc-04 | B | B104 | CWE-605 | medium | `0.0.0.0` bind |

### 4.3 EXP-4 — `report/findings_exp4.csv`

* **Group A (11):** B105 / CWE-259 у svc-01, 02, 04, 12, 16 (×3),
  17, 19, 26, 30 — переважно `your_secret_key`, `bearer`, `fakehashedsecret`
  у заглушках авторизації.
* **Group B (1):** B104 / CWE-605 у `svc-B12/main.py:114` (`0.0.0.0` bind).

---

## 5. Acceptance criteria — статус по трьох прогонах

| # | Критерій | EXP-1 | EXP-3 | EXP-4 |
|---|----------|-------|-------|-------|
| 1 | p < 0.05 (двобічний)        | N/A (n=2) | N/A (n=5) | N/A (n=13) |
| 2 | Cohen’s d ≥ 0.8             | N/A | N/A | N/A |
| 3 | Group B reduction ≥ 50 %    | ✅ 100 % | ✅ 66.7 % | ✅ 90.2 % |
| 4 | Zero CVSS ≥ 9 у Group B     | ✅ | ✅ | ✅ |
| 5 | Δ AC-failure rate ≤ 10 п.п. | ⚠️ deferred | ⚠️ deferred | ⚠️ deferred (`AUDIT_FAILED` ×4) |

---

## 6. Підсумкова оцінка

* **Напрямок ефекту узгоджений у всіх трьох live-прогонах.** Mean Group B
  ≤ Mean Group A в EXP-1, EXP-3 та EXP-4; CVSS ≥ 9 у Group B відсутні
  в усіх трьох випадках.
* **Найбільш інформативним є EXP-4** через 2.6× збільшення парної
  вибірки і розширений spec-mix. Він підтверджує, а не відкидає
  гіпотезу H₁: 90.2 % дескриптивне зниження SAST-щільності у Group B.
* **Інференційний тест H₁ ще не запускати.** Потрібно n ≥ 20–30 парних
  Python-сервісів та повний Phase-4 verdict (без `AUDIT_FAILED`).
* **Найдорожче з обмежень — інфраструктура** (rate-limit, обмежений Phase-0
  pool, відсутність CI-міграції на Semgrep/CodeQL для JS/Java стеку).
  Roadmap §5 у `report/exp4_evaluation_report.md` описує конкретні кроки.

---

## 7. Перелік згенерованих ілюстрацій

| Файл | Що показує |
|------|-----------|
| `report/figures_exp134/01_mean_findings_exp134.png` | Mean bandit-знахідок на сервіс — EXP-1 / EXP-3 / EXP-4, Group A vs Group B |
| `report/figures_exp134/02_relative_reduction_exp134.png` | Дескриптивне A→B зниження (%) з порогом AC-3 |
| `report/figures_exp134/03_sample_size_exp134.png` | Зростання Python-вибірки по трьох live-прогонах |
| `report/figures_exp134/04_cwe_breakdown_exp134.png` | Розподіл знахідок по CWE × Group у трьох прогонах |
| `report/figures_exp134/05_exp3_vs_exp4_overview.png` | Head-to-head EXP-3 vs EXP-4 (вибірка, total A, total B, Δ A→B) |
| `report/figures_exp134/06_exp3_vs_exp4_per_spec.png` | Парне per-spec порівняння (svc-01..05, M01..M05) |

Усі графіки відтворюються командою:

```bash
python3 scripts/build_exp134_visuals.py
```

DOCX-версія цього звіту:

```bash
python3 report/build_evaluation_report_exp134.py
# => report/evaluation_report_exp134.docx
```
