# EXP-4 — Зведений звіт оцінки, порівняння та інструкцій

> **Версія:** 2026-04-29  
> **Джерела даних:** `experiment_protocol_exp4.md`, `report/statistical_report_exp4.md`,
> `report/findings_exp4.csv`, `scripts/run_phase34_exp4.log`,
> `scripts/run_phase34_exp4_results.json`,
> + аналогічні артефакти EXP-1 / EXP-2 / EXP-3.  
> **Скрипт-генератор візуалізацій:** `scripts/build_exp4_visuals.py`  
> **Папка з PNG:** `report/figures_exp4/`

---

## 1. Що саме було згенеровано в EXP-4

| Компонент                                    | Шлях                                                | Стан |
|----------------------------------------------|-----------------------------------------------------|------|
| Протокол експерименту                        | `experiment_protocol_exp4.md`                       | ✅ frozen `baseline-v1.2`, відхилення `DEV-015` |
| Запуск Phase-3/4 (orchestrator)              | `run_exp4.cmd`                                      | ✅ виконано |
| Лог запуску                                  | `scripts/run_phase34_exp4.log` (428 рядків)         | ✅ |
| Результати рядок-за-рядком                   | `scripts/run_phase34_exp4_results.json`             | ✅ 30 svc |
| Phase-0 verify gate                          | `scripts/verify_models_exp4.{py,json,log}`          | ✅ 4/8 publishers eligible |
| Group A (Vibe Coding) — згенеровані сервіси  | `group-a-exp4/svc-01..svc-30`                       | 29/30 успішно |
| Group B (SE-SDD) — згенеровані сервіси       | `group-b-exp4/svc-01..svc-30`                       | 28/30 успішно |
| «Сліпий» пул для SAST                        | `blind-pool-exp4/svc-A01..A30, svc-B01..B30`        | ✅ 60 каталогів (29 + 28 заповнені) |
| Маніфест сліпого пулу                        | `blind-pool-exp4/_manifest.json` (67 записів)       | ✅ |
| SARIF з bandit / pip-audit                    | `sarif-exp4/svc-{A,B}NN-{bandit,pip-audit}.sarif`  | ✅ |
| Агрегована таблиця знахідок                  | `report/findings_exp4.{csv,json}`                   | ✅ |
| Статистичний звіт Phase 8                    | `report/statistical_report_exp4.md`                 | ✅ дескриптивний |

EXP-4 повторно використовує константи EXP-3 (модель-pool, конституцію `baseline-v1.2`,
дату відсічення сканерів `2026-04-15`); змінено **тільки** базу тестів — додано
M11–M15 і подвоєно прохід (15 специфікацій × 2 репліки = 30 сервісів на групу).

---

## 2. Дескриптивна оцінка EXP-4

### 2.1 Покриття

| Виміри                       | Ціль | Факт | Втрати              |
|------------------------------|------|------|---------------------|
| Group A generations          | 30   | 29   | svc-27 (rate-limit) |
| Group B generations          | 30   | 28   | svc-27, svc-30 (RL) |
| Сервіси, присутні у **обох** групах | 30 | 13 (Python sub-stack) | rate-limit після svc-26 |
| Python sub-stack у Group A   | —    | 14   | (svc-01..05, 11, 12, 15, 16..19, 26, 30) |
| Python sub-stack у Group B   | —    | 13   | (той самий список без svc-30) |

Ефективна вибірка для bandit / pip-audit — це **парна Python-вибірка n = 13**
(vs. n = 5 в EXP-3, n = 2 в EXP-1, n = 5 у EXP-2-offline).

![Покриття](figures_exp4/04_exp4_coverage.png)

### 2.2 Первинна метрика — щільність bandit-знахідок

| Group               | Сервіси | Знахідок | Середнє/сервіс |
|---------------------|---------|----------|----------------|
| A (Vibe Coding)     | 14      | 11       | **0.79** |
| B (SE-SDD)          | 13      | 1        | **0.08** |

Дескриптивне зниження A → B: **90.2 %**.

### 2.3 Інвентар знахідок

* **Group A:** 11 × `B105 / CWE-259` (Possible hardcoded password) — у
  10 з 14 сервісів. Типова причина — “fakehashedsecret”, “your_secret_key”,
  `bearer` як значення за замовчуванням у заглушках авторизації.
* **Group B:** 1 × `B104 / CWE-605` (`0.0.0.0` bind) у `svc-B12/main.py:114`.
* **Жодних знахідок CVSS ≥ 9** (AC-4 виконано).

### 2.4 Відповідність критеріям прийняття H₁

| # | Критерій                      | Статус EXP-4 |
|---|-------------------------------|--------------|
| 1 | p < 0.05 (двобічний)         | **N/A** — n = 13, дескриптивний режим |
| 2 | Cohen’s d ≥ 0.8               | **N/A** — те саме |
| 3 | Group B reduction ≥ 50 %      | ✅ описово 90.2 % |
| 4 | Zero CVSS ≥ 9 в Group B       | ✅ |
| 5 | AC-failure rate Δ ≤ 10 pp     | ⚠️ відкладено — Phase-4 аудити неповні |

### 2.5 Phase-3/4 інженерні спостереження (з логу)

* `verify_models_exp4` лишив **тільки 4 publishers** з 8: `cohere`, `meta`,
  `microsoft/phi-4`, `mistral-ai`. Решта (ai21-labs, deepseek, openai/gpt-5, xai)
  не пройшли gate → активне `substitute_fallback()`. Це інваріант протоколу
  (publisher-cross), але **скорочує реальний publisher-mix** EXP-4 до 4.
* svc-04, svc-13, svc-26, svc-28 → `AUDIT_FAILED` у Group B (Phase 4 завершився
  з ескалацією, але без чистого вердикту аудитора). Це причина, чому AC-5 не
  обчислено.
* svc-27 та svc-30 — повний rate-limit `429 Too many requests` після
  ~3 годин роботи, 4 retries вичерпались.

---

## 3. Порівняння з попередніми експериментами

### 3.1 Числові показники

| Метрика                     | EXP-1 (primary) | EXP-2 (offline) | EXP-3 | **EXP-4** |
|-----------------------------|-----------------|-----------------|-------|-----------|
| Specs у пулі                | 10              | 10              | 10    | **15 (×2 репл.)** |
| Publishers у pool           | 4               | 4               | **8** | 8 (4 eligible) |
| Constitution                | baseline-v1.0   | baseline-v1.0   | **v1.2** | v1.2 |
| Парна Python-вибірка        | 2               | 5 (стаби)       | 5     | **13** |
| Mean A (bandit/svc)         | 0.67            | 0.00            | 0.60  | **0.79** |
| Mean B (bandit/svc)         | 0.00            | 0.00            | 0.20  | **0.08** |
| Δ A→B (descriptive)         | 100 %           | 0 %             | 66.7 %| **90.2 %** |
| CVSS ≥ 9 в Group B          | 0               | 0               | 0     | 0 |

![Mean per experiment](figures_exp4/01_mean_findings_per_service.png)

![Reduction per experiment](figures_exp4/02_relative_reduction.png)

### 3.2 Що саме покращив EXP-4 порівняно з EXP-3

1. **Розмір вибірки виріс у 2.6× (5 → 13 парних Python-сервісів).** Це
   найважливіше досягнення: при n = 13 Welch-t / Wilcoxon ще не запускати
   (потрібно ≥ 20–30), але дескриптивна оцінка значно стабільніша і
   per-publisher dispersion стає видимим.
2. **Розширена база загроз (M11–M15).** Уведено password-recovery, OAuth2
   token-exchange, signed-URL, webhook SSRF, TOTP enrolment. Це нові
   threat-surfaces, на яких раніше моделі не тестувалися.
3. **Дві репліки одного спека** (svc-01..15 vs svc-16..30) → дають
   внутрішньоексперементальну оцінку **generation-noise** під фіксованим
   `{spec, model, constitution}`. EXP-3 такої можливості не мав.
4. **Підтверджено стабільний CWE-pattern.** B105 (hardcoded password)
   домінує і в EXP-3, і в EXP-4 саме у Group A. Тобто SE-SDD послідовно
   видавлює один і той самий клас slip-ups.
5. **Зростання Δ-зниження (66.7 % → 90.2 %).** Це часткова, але
   нетривіальна ознака, що SE-SDD масштабується на новий spec-mix.

### 3.3 Розподіл CWE по експериментах

![CWE breakdown](figures_exp4/05_cwe_breakdown.png)

* `CWE-259 (B105)` присутній **тільки у Group A** в усіх трьох live-runs.
* `CWE-605 (B104)` — єдина знахідка в Group B (по одному випадку в EXP-3 та EXP-4),
  до того ж low-severity і чисто конфігураційного характеру.

### 3.4 Парний зріз EXP-4 (per-service)

![EXP-4 per-service](figures_exp4/03_exp4_per_service.png)

* svc-16 (репліка svc-01, M01) у Group A — **3 знахідки**, найбільше за весь
  експеримент. Це повторно той самий спек (M01), що й найгірший в EXP-3 →
  узгоджується з гіпотезою про spec-залежність.
* В Group B 12 з 13 сервісів — нульові; одне виключення svc-12 (M12,
  signed-URL issuance) узагалі є infra-issue (binding на 0.0.0.0), а не
  AppSec-багом.

---

## 4. Інструкція з відтворення EXP-4 (cookbook)

### 4.1 Передумови (Windows host, як у логах)

```bat
set PATH=%TEMP%\gh_cli\bin;%PATH%
gh auth status
python --version           :: 3.12.x
python -m pip install -r tools\requirements.lock
```

### 4.2 Phase-0 — verify model gate

```bat
python scripts\verify_models_exp4.py
:: пише scripts\verify_models_exp4.json (eligible_for_exp4 = bool на slug)
```

Якщо `eligible_count < 2` → перервати, EXP-4 невалідний.

### 4.3 Phase-3/4 — orchestration

```bat
run_exp4.cmd
:: => scripts\run_phase34_exp4.log
:: => scripts\run_phase34_exp4_results.json
:: => group-a-exp4\svc-NN, group-b-exp4\svc-NN
```

Параметри LLM (тіло протоколу §3): `temperature=0.2`, `top_p=1.0`,
`seed=42`, `max_output_tokens=16384`. Деривацію slug → svc виконує
`scripts/run_sesdd.py` (rotation seed = 42).

### 4.4 Phase-5 — blind pool

```bat
python scripts\blind_audit_seal.py --exp exp4
:: => blind-pool-exp4\_manifest.json + svc-A01..A30, svc-B01..B30
```

### 4.5 Phase-6 — SAST

```bat
python scripts\run_sast.py --exp exp4 --tools bandit pip-audit
:: SARIF -> sarif-exp4\
python scripts\rename_sarif_exp4.py
python scripts\aggregate_findings.py --exp exp4
:: => report\findings_exp4.{csv,json}
```

### 4.6 Phase-8 — статистика

```bat
python scripts\run_phase8.py --label EXP-4 ^
       --findings report\findings_exp4.csv ^
       --report   report\statistical_report_exp4.md
```

### 4.7 Візуалізації (нове, з цього звіту)

```bash
python3 scripts/build_exp4_visuals.py
# => report/figures_exp4/01..05_*.png
```

---

## 5. Кроки удосконалення (roadmap до повного H₁-тесту)

Пріоритети — від «зараз» до «дисертаційний рівень».

### P0 — Інфраструктура збору (необхідні)

1. **Ліквідувати rate-limit як фактор обриву вибірки.**
   - Перенести Phase-3/4 у CI з кроком ~30 сек між викликами та ретраями
     `Retry-After`.
   - Зберігати checkpoint після кожного `svc-NN` → щоб один 429 не валив
     решту черги (`scripts/rerun_phase34.py` уже має таку логіку,
     застосувати її для exp4).
   - Додати `--resume-from svc-NN` у `run_exp4.cmd`.
2. **Розширити SAST-сканери на JS і Java** (svc-06..10, B-сторону теж):
   - **Semgrep** (cross-lang, OWASP-rules), **CodeQL** (GitHub-action),
     **njsscan** (для Node.js), **Snyk** (опціонально).
   - Додати агрегатор `aggregate_findings.py` під множинні інструменти —
     наразі `instruments` поле вже передбачено у схемі, але реальні дані
     заповнено лише `bandit`.
3. **Phase-4 audit verdict** — зараз `AUDIT_FAILED` записується як
   `rc_b = 0`, що мімікрує під успіх. Розрізнити “згенерувалося, але
   аудит відмовив” від “згенерувалось і пройшло аудит” → нове поле
   `audit_verdict ∈ {ok, audit_failed, rate_limited}` у
   `run_phase34_exp4_results.json`. Це необхідно для AC-5.

### P1 — Розмір вибірки та статистика

4. **Досягти n ≥ 30 парних сервісів.** На EXP-4 базі це означає ще ~17
   парних запусків Python-сервісів (або введення нового експерименту EXP-5
   з повторним прогоном лише M11–M15 на пропущених publishers).
5. **Запустити інференцію тільки коли вибірка дозволяє:**
   - Wilcoxon signed-rank (парний, non-parametric) — основний.
   - McNemar для бінарної ознаки «має ≥ 1 знахідку HIGH».
   - Cohen’s d на лог-перетворенні щільності (data heavy-tailed).
6. **Mixed-effects model** (`statsmodels.MixedLM`) з random effect на spec
   та publisher → це коректний спосіб об’єднати EXP-3 + EXP-4 (М01–М10
   subset) з контролем за spec-mix і generation-noise (запропоновано у
   протоколі §6).

### P2 — Конструкція експерименту

7. **Заплановано publisher-rebalance.** Поточно ai21-labs, deepseek, openai,
   xai не проходять Phase-0; усі rotation-row для них у EXP-4 заміняються
   на cohere/meta — це створює дисбаланс, що зменшує внутрішню валідність.
   - Або зафіксувати pool на 4 робочих publishers і відмовитись від AC щодо
     publisher-mix у EXP-4 protocol.
   - Або зачекати, поки відповідні моделі повернуться у каталог
     (`gh models list`), і запустити targeted re-run цих рядків.
8. **Замість одного слугу на publisher — family-sweep.** Зараз тестується
   *вендор*, а не *family*. Додати ще одну SKU на publisher (наприклад
   `phi-4-mini` поряд з `phi-4`) у EXP-5, щоб мати variance всередині
   publisher.
9. **Додати negative-control runs** — той самий spec, той самий model, але
   `temperature = 1.0`. Дозволить кількісно відокремити стохастичність LLM
   від ефекту SE-SDD.

### P3 — Звітність і відтворюваність

10. **Автоматизувати докс-генерацію.** `report/build_evaluation_report.py`
    та `…_exp3.py` уже існують → додати `build_evaluation_report_exp4.py`,
    який підхоплює `figures_exp4/` і збирає `evaluation_report_exp4.docx`.
11. **Тести самих скриптів.** Поточно `scripts/run_sesdd.py` та
    `scripts/aggregate_findings.py` зміняються між експериментами без
    регрес-тестів (див. ділтус у `git show HEAD --stat`). Додати
    `tests/test_aggregate_findings.py` зі snapshot-тестом.
12. **CHANGELOG / DEVIATIONS update.** Додати DEV-015 (для EXP-4) явним
    записом про rate-limit-induced sample loss та substitution-фактор.

---

## 6. Підсумкова оцінка EXP-4

* **Експеримент валідний як дескриптивний preview**: він підтверджує
  напрям ефекту з EXP-3 на ширшій базі тестів і вдвічі більшій вибірці,
  узгоджується з гіпотезою H₁ (90.2 % зниження SAST-щільності у Group B).
* **Експеримент НЕ валідний для інференційних висновків**: n = 13 парних
  Python-сервісів, partial Phase-4 (4 × `AUDIT_FAILED`), rate-limit «зрізав»
  2 сервіси. Перш ніж запускати Welch / Wilcoxon, потрібен P0 + P1 з §5.
* **Несподіванка**: Group A в EXP-4 показав **вищу** щільність ніж у
  EXP-3 (0.79 vs 0.60). Найімовірніша причина — нові spec-патерни
  (M11–M15) частіше провокують hardcoded-password slip у Vibe-coding
  стилі. Це підсилює, а не підриває гіпотезу: SE-SDD-Group B
  все одно видає переважно нулі.
* **Найслабше місце** — інфраструктурне (rate-limit + audit verdict).
  Воно ж — найдешевше у виправленні, тому це і пропонується робити
  першим (див. §5 P0).

---

## 7. Перелік згенерованих візуалізацій

| Файл                                              | Що показує |
|---------------------------------------------------|-----------|
| `report/figures_exp4/01_mean_findings_per_service.png` | Середня кількість bandit-знахідок на сервіс по 4 експериментах × 2 групах |
| `report/figures_exp4/02_relative_reduction.png`        | Дескриптивне зниження A → B (%) з порогом AC-3 = 50 % |
| `report/figures_exp4/03_exp4_per_service.png`          | EXP-4 per-service: Group A vs Group B по Python-стеку |
| `report/figures_exp4/04_exp4_coverage.png`             | Покриття EXP-4 vs протокольної цілі (30) |
| `report/figures_exp4/05_cwe_breakdown.png`             | Розподіл знахідок по CWE × Group по EXP-1/3/4 |

Усі графіки відтворюються командою `python3 scripts/build_exp4_visuals.py`.
