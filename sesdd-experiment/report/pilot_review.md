# Звіт за результатами виконання кроків README (Phase 0–2, пілот M0)

**Дата огляду:** 2026-04-28  
**Гілка:** `copilot/review-results-and-improve-readme`  
**Останній коміт:** `484760f` (`local`)  
**Обсяг огляду:** Phase 0 (Pre-flight) + Phase 2 (Pilot run M0). Phases 3–9 ще не запускались.

---

## 1. Що фактично було зроблено

Користувач виконав кроки з розділу `Quick start` README і отримав такі артефакти:

| Phase | Артефакт                                | Статус | Примітка |
|------:|-----------------------------------------|--------|----------|
| 0     | `scripts/preflight.sh`                  | не зафіксовано в репо | вивід відсутній; cкрипт існує |
| 1     | Init                                    | OK     | структура каталогів і Frozen-файли на місці |
| 2     | `pilot/M0/group-a/`                     | **OK** | згенеровано реальний код (FastAPI + slowapi) |
| 2     | `pilot/M0/group-b/`                     | **частково** | див. §2.2 — `RESPONSE.md` містить offline-stub, а `src/` заповнено руками |
| 3–4   | `group-a/svc-01..10`, `group-b/svc-01..10` | не запущено | усі каталоги містять лише `.gitkeep`, `META.json` зі `status: pending`, плейсхолдер `PROMPT.md` |
| 5     | Blind seal (`blind-pool/`, `mapping.enc`) | не запущено | |
| 6     | CI scan (`.github/workflows/scan.yml`)  | не запущено | потребує `blind-pool/` (Phase 5) |
| 7–8   | `audit/`, `report/findings.csv`, статистика | не запущено | каталог `audit/` навіть не створено |
| 9     | `git tag results-v1.0`                  | не запущено | |

### 1.1. Group A пілот — деталі

- `pilot/M0/group-a/RESPONSE.md` — повноцінний код (`src/main.py`, `src/__init__.py`, `src/requirements.txt`, `src/Dockerfile`).
- `META.json`: `model = gpt-5.2`, `snapshot_id = "gpt-5.2"`, **`latency_ms: null`**, **`started_at == finished_at`**.
- Код коректно реалізує acceptance criteria (`/healthz` → 200, `Cache-Control: no-store`, rate-limit 60 req/min через `slowapi`).
- Жодних явних security-проблем для цього мінімального сервісу немає (slowapi key_func не довіряє `X-Forwarded-For` без явного opt-in, що правильно).

### 1.2. Group B пілот — деталі

- `pilot/M0/group-b/RESPONSE.md` містить лише:
  ```
  === FILE: src/main.py ===
  ```python
  # offline-stub 5822aafa208e
  ```
  ```
  Це детермінований **offline-stub** з `run_generation.call_llm()`, що повертається, коли встановлено `SESDD_OFFLINE=1`.
- `SE_SDD_TRACE.json` показує, що пайплайн пройшов до кінця (`verdict: approve`), бо в офлайн-режимі функція `audit()` теж повертає `approve` без виклику моделі-аудитора.
- Водночас у `pilot/M0/group-b/src/` лежить **інший**, реальний код (`main.py`, `middleware/rate_limit.py`, `requirements.txt`, `Dockerfile`), який було додано **поза пайплайном** (його немає в `RESPONSE.md`, він не зафіксований у `META.json.files`, у `META.json` записано `"src\\main.py"` із Windows-роздільником).
- Це порушує **правило №1 з `DEVIATIONS.md`**: «Manual edits to generated code after generation phase are forbidden; ... disqualified from primary analysis». Сервіс M0 — пілот, тому не входить у первинний аналіз, але прецедент важливий.

### 1.3. «Засмічення» репозиторію

Окрім запланованих артефактів у дереві з’явилось:
- `sesdd-experiment/src/` (root-level) — копія `pilot/M0/group-a/src/`. Виглядає як наслідок помилкового виклику `run_generation.py --out sesdd-experiment` без правильного шляху.
- `~$periment.docx`, `~$ssertation.docx` у корені репо — lock-файли MS Word (162 байти кожен), випадково закомічені.

---

## 2. Виявлені проблеми

### 2.1. Критичні (блокують відтворюваність первинного запуску)

| # | Проблема | Де | Наслідок |
|---|----------|----|----------|
| C1 | `RESPONSE.md` Group B містить offline-stub, але `src/` заповнено руками без перегенерації | `pilot/M0/group-b/` | сервіс має бути позначений `disqualified: true` за `DEVIATIONS.md`, або весь Phase 2 — переграно |
| C2 | Phase 3–4 (основний запуск) не виконано — усі 10 svc-каталогів обох груп порожні | `group-a/svc-*`, `group-b/svc-*` | без них немає сенсу запускати Phase 5+; H₀/H₁ не перевірити |
| C3 | Phase 0 preflight потребує `OPENAI_API_KEY` і `ANTHROPIC_API_KEY`, але README про це ніде не згадує | `scripts/preflight.sh` рядки 32–33 | новий користувач отримує `preflight FAILED` без зрозумілої причини |
| C4 | У quick-start неправильна навігація: `git clone ... && cd sesdd-experiment` після clone опиняється в `Cybersecurity/`, а не в підкаталозі | `README.md` рядок 15 | команди далі ламаються |
| C5 | `git checkout baseline-v1.0` — теґ baseline-v1.0 у репозиторії відсутній (за git ls-remote --tags) | `README.md` рядок 16 | krok падає |

### 2.2. Високий пріоритет

| # | Проблема | Деталі |
|---|----------|--------|
| H1 | `META.json` Group A пілоту містить `latency_ms: null` і `started_at == finished_at` | свідчить, що або файл редаговано вручну, або реальної вимірюваної генерації не було. У будь-якому разі — невідтворювано. |
| H2 | `snapshot_id` Group A збережено як `gpt-5.2` (alias), а не як точний снепшот моделі (наприклад `gpt-5.2-2026-04-15`) | контрадикція з protocol §3 («snapshot-IDs: pinned in `tools/versions.lock`») |
| H3 | `META.json` Group B зберігає шляхи з Windows-роздільником `\\` | у `findings.csv` дедуплікація по `(svc, file)` дасть розбіжності між Windows- та Linux-запусками |
| H4 | `pilot/M0/group-b/src/Dockerfile` має `COPY requirements.txt .`, тоді як файл живе в `src/requirements.txt` | у Group A використано `COPY src/requirements.txt /app/requirements.txt` (правильно). Збірка Group B Docker у такому вигляді впаде. |
| H5 | Group B пілот код використовує `datetime.utcnow()` (deprecated у Python 3.12, видалено в 3.13) і in-memory `defaultdict` для rate-limit (не працює з ≥ 2 воркерами) | прийнятно для пілоту, але буде тригером SAST у Phase 6 і викривить порівняння |
| H6 | Lock-файли Word (`~$*.docx`) і лишній каталог `sesdd-experiment/src/` закомічено | забруднює дерево і потенційно потрапляє в SAST-скан |

### 2.3. Середній / низький пріоритет

| # | Проблема | Деталі |
|---|----------|--------|
| M1 | README не документує `SESDD_OFFLINE=1` | він є першокласним режимом у `run_generation.py` і `run_sesdd.py`, але ніде не згаданий — користувачі мусять читати код |
| M2 | Quick-start посилається на `pilot/M0/SPEC.md`, але інструкція не каже, що `pilot/M0/group-a/` і `pilot/M0/group-b/` мають бути попередньо створені (для Group B існує, для Group A — ні без шляху, який треба створити) | `mkdir -p` усе одно вирішує, але крок не очевидний |
| M3 | `audit/` і `report/` каталоги, на які посилається §Repository layout README, не існують у репо | мала справа, але збиває з пантелику |
| M4 | `run_generation.py.write_files` приймає мову блоку як `\w*`, але деякі моделі повертають `dockerfile`, `Dockerfile`, або просто без мови — функція толерує це, проте `re.S` означає, що файли з трьома backticks усередині зруйнують парсер | потенційний edge-case |
| M5 | `parse_self_review` регекс `[^\s—-]+` для location сегменту вимагає, щоб модель розділяла локацію та обґрунтування саме `—` (em-dash) або `-` (hyphen). За форматом промпту так і є, але GPT часто емітує `–` (en-dash) — буде матч, але «локація» захопить ще й половину тексту | |
| M6 | `temperature = 0.2` для Group A — у нових OpenAI моделей (`gpt-5.x`) Chat Completions API ігнорує/відмовляє нестандартну температуру; це потрібно перевіряти через snapshot | |
| M7 | CI workflow `scan.yml` запускається лише при `workflow_dispatch` або `push tag scan-*`. Локального еквіваленту (`docker run` зі сканерами) немає для розробника без CI-доступу | |
| M8 | `preflight.sh [4/5]` валідує лише формат пінів через regex; **не звіряє**, чи всі залежності з `RESPONSE.md` Group B входять в `allow-list/` | SEC-008 теоретично перевіряється аудитором-LLM, але без офлайн-перевірки залежності можуть просочитися |
| M9 | Немає кроку очищення/`scripts/clean.sh` між запусками, тому повторний запуск пілоту не скидає `RESPONSE.md`, `META.json` | |

---

## 3. Рекомендовані покращення (за пріоритетом)

### 3.1. Негайно (до запуску Phase 3)

1. **Очистити пілот Group B або переграти його чесно**: видалити ручний код у `pilot/M0/group-b/src/` або позначити в `DEVIATIONS.md` рядок із відповідним обґрунтуванням і `disqualified: true` в `META.json`.
2. **Видалити «сміттєві» файли**: `sesdd-experiment/src/` (помилкова копія Group A), `~$periment.docx`, `~$ssertation.docx`.
3. **Виправити quick-start у README**: правильний `cd Cybersecurity/sesdd-experiment`, додати пункт про API-ключі та `SESDD_OFFLINE=1` для локального dry-run.
4. **Створити теґ `baseline-v1.0`** (або прибрати посилання на нього з README до моменту створення).
5. **Додати `~$*.docx` у `.gitignore`** на рівні репо, щоб майбутні lock-файли не комітились.

### 3.2. До завершення Phase 4

6. **Зафіксувати реальні `snapshot_id`** з відповідей API в `META.json` і `tools/versions.lock` (а не alias `gpt-5.2`). Це вимога protocol §3.
7. **Нормалізувати шляхи у META.json**: завжди `posix`-стиль (`pathlib.PurePosixPath`), щоб дедуплікація на Phase 7–8 не страждала від ОС.
8. **Виправити `Group B Dockerfile`** на ту саму схему, що і Group A (`COPY src/requirements.txt`), або зафіксувати інший build-context.
9. **Додати в `preflight.sh` крок [6/N]**: dry-run `run_generation.py` і `run_sesdd.py` зі `SESDD_OFFLINE=1` на пілоті — перевіряє, що шаблони містять маркери `<!--PROMPT_BEGIN-->`, що `parse_spec` успішно дає не порожні поля.
10. **Додати `scripts/validate_allow_list.py`**, що по `RESPONSE.md` Group B статично перевіряє: усі імпорти / `requirements.txt` / `package.json` входять в `allow-list/`. Це резервна перевірка SEC-008, незалежна від LLM-аудитора.

### 3.3. До Phase 6

11. Локальний еквівалент `scan.yml` (наприклад `scripts/scan_local.sh`), що крутить semgrep + pip-audit + trivy на одному сервісі — для швидкого циклу налагодження.
12. У `aggregate_findings.py` (не переглянуто детально) — переконатися, що дедуплікація стійка до різних `ruleId` форматів між sonarqube/semgrep/codeql; додати тест на регрес.
13. `versions.lock` має містити SHA-digest образу `aquasecurity/trivy-action@0.28.0`, щоб ребейс мажорних версій тегів не зруйнував scan reproducibility.

### 3.4. Якість дослідження

14. Підрахунок KLOC для знаменника метрики «vulnerability density per KLOC» зараз ніде не визначено. Додати `scripts/count_kloc.py` із чітким правилом (наприклад `cloc --json src/`), щоб обидві групи рахувались однаково.
15. Продумати **попередньо зареєстрований** (preregistered) аналіз у `experiment_protocol.md`: статистичну поправку (Bonferroni → Holm чи BH-FDR — обґрунтувати), мінімальний розмір ефекту (n=10 у кожній групі — потужність низька; це обов’язково обговорити).
16. Засліплення: документувати, **хто** проводить ручний blind-audit (єдиний дослідник? пара-кодер з розв’язанням розбіжностей?). Зараз протокол про це мовчить.
17. Збереження сирих SARIF — щонайменше 5 років, з DOI на Zenodo. Внести в protocol §10.

---

## 4. Що змінено в цьому PR

- Створено цей звіт `report/pilot_review.md`.
- Оновлено `README.md`:
  - виправлено `cd` у Quick start,
  - додано вимоги до оточення (Python ≥ 3.11, Node ≥ 20, API-ключі),
  - документовано офлайн-режим (`SESDD_OFFLINE=1`),
  - додано «Current status» зі станом фаз,
  - додано «Troubleshooting» з найчастішими помилками,
  - уточнено `git checkout baseline-v1.0` як опціональний крок (поки тег не створено).
- Розширено `.gitignore`: ігнор Word lock-файлів (`~$*`).

Зміни в коді (скриптах, шаблонах, протоколі) **навмисно не вносились** у цьому PR — їх перелічено в §3 як рекомендації до окремих, протокольно зафіксованих ревізій (правило №3 з `DEVIATIONS.md` вимагає нового revision-теґа для змін, що впливають на запуск).
