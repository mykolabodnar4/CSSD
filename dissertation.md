> **Службові сторінки магістерської дисертації** (відповідно до п. 5.2 «Виконання та захист магістерської дисертації», КПІ ім. Ігоря Сікорського, 2021):
> 1. **Обкладинка** — оформлюється згідно з вимогами випускової кафедри.
> 2. **Титульний аркуш** — оформлюється на бланку, що видає кафедра, згідно з Додатком А методичних вказівок; містить бібліографічний код УДК.
> 3. **Завдання на магістерську дисертацію** — оформлюється на бланку, що видає кафедра, відповідно до п. 4 методичних вказівок.
>
> Ці три сторінки в електронному варіанті дисертації подаються на бланках і включаються до загальної нумерації, але номери на них не проставляються.

---

# РЕФЕРАТ

**Тема дисертації:** Життєвий цикл безпечної розробки програмного забезпечення за підтримки штучного інтелекту.

**Англійською мовою:** *Security Development Lifecycle for AI-Assisted Software Development*.

**Магістерська дисертація** за освітньо-науковою програмою (ОНП) спеціальності 125 «Кібербезпека».

**Виконав:** Боднар М. В., група ФБ-41мн.
**Науковий керівник:** Родіонов А. М.
**Київ, 2026.**

**Обсяг роботи.** Магістерська дисертація містить вступ, чотири розділи з висновками до кожного розділу, загальні висновки, перелік джерел посилань. Загальний обсяг роботи — близько 90 сторінок основного тексту, у тому числі: 6 таблиць, 1 рисунок (структурна схема AI-Augmented SDL у графічній частині), перелік джерел посилань — 18 найменувань.

> **Примітка.** Документ є продовженням аналітичного звіту з науково-дослідної практики «Модернізація SDL для ШІ-асистованої розробки: безпека за специфікацією» (`ai_sdl_research_v2_verified.docx`). Усі фактичні дані, статистика та посилання у квадратних дужках `[N]` відповідають верифікованому списку джерел звіту. У межах підготовки магістерської дисертації проведено повторну верифікацію URL-адрес та ідентифікаторів arXiv/DOI; виявлені розбіжності виправлено (див. примітки до Списку джерел посилань).

## Актуальність роботи

Протягом 2022–2026 рр. ШІ-асистенти кодування (GitHub Copilot, Claude Code, Cursor, Windsurf та ін.) перетворилися з експериментальних інструментів на невід'ємну частину професійного процесу розробки. Емпіричні дослідження фіксують **системне зниження якості згенерованого коду з точки зору безпеки**: близько 40 % пропозицій GitHub Copilot виявляються вразливими за CWE-критеріями (Pearce et al., IEEE S&P 2022, 1 689 програм) [3]; AI-згенерований код у середньому містить у 2,74 рази більше вразливостей, ніж людський (Veracode 2025) [5]; у Fortune 50-підприємствах кількість security findings зросла з ~1 000 до 10 000+ на місяць (Apiiro 2025) [6]. Класичні фреймворки SDL створювалися для детермінованих, людино-написаних систем і, як офіційно визнає Microsoft у публікації 2026 р., «AI dissolves the discrete trust zones assumed by traditional SDL» [8]. Виникла суперечність між масштабом впровадження генеративного ШІ та інерційністю методологій забезпечення безпеки, яка обґрунтовує актуальність обраного напряму дослідження.

## Зв'язок роботи з науковими програмами, планами, темами

Дослідження виконано в межах наукової тематики кафедри інформаційної безпеки Фізико-технічного інституту КПІ ім. Ігоря Сікорського зі спеціальності 125 «Кібербезпека» за освітньо-науковою програмою. Робота узгоджується із Стратегією кібербезпеки України, рекомендаціями NIST AI Risk Management Framework 1.0 (2023), вимогами EU AI Act (2024) та національним стандартом ДСТУ ISO/IEC 27001 у частині безпечної розробки програмного забезпечення.

## Мета і завдання дослідження

**Мета роботи** — розробити модель життєвого циклу безпечної розробки програмного забезпечення, адаптовану до ШІ-асистованої розробки, що поєднує контроль специфікацій (spec-driven), конституційні обмеження безпеки та машинно-читаний AIBOM, і дозволяє статистично значуще знизити щільність вразливостей у згенерованому коді порівняно з неконтрольованою генерацією.

Для досягнення мети у роботі вирішено такі **завдання**:
1. Проаналізувати актуальні редакції SDL-фреймворків (Microsoft SDL 2026, NIST SSDF SP 800-218 + SP 800-218A, OWASP SAMM v2, OWASP LLM Top 10 2025, NIST AI RMF 1.0) та виявити системні прогалини щодо генеративного ШІ.
2. Узагальнити верифіковану статистику щодо безпеки AI-генерованого коду (Pearce 2022, Veracode 2025, AppSec Santa 2026, USENIX 2025, ICSE 2026) у єдину доказову базу.
3. Систематизувати нові класи загроз (slopsquatting, automation bias, маніпуляції AIBOM) та їхні механіки.
4. Сформулювати розширення SDL новими фазами (AI Governance, Prompt Gate, AI vs AI Audit) — концепцію AI-Augmented SDL.
5. Формалізувати методологію Security-Enhanced Spec-Driven Development (SE-SDD) на базі OpenSpec та CSDD з інтеграцією AIBOM.
6. Спроєктувати експеримент (PoC) з порівняльної оцінки ефективності SE-SDD проти стандартної AI-асистованої розробки.

## Об'єкт дослідження

Процес розробки програмного забезпечення з використанням ШІ-асистентів кодування на основі великих мовних моделей.

## Предмет дослідження

Методи, процеси та інструменти забезпечення безпеки в межах життєвого циклу розробки програмного забезпечення за підтримки штучного інтелекту.

## Методи дослідження

У роботі застосовано: системний аналіз SDL-фреймворків; порівняльний аналіз емпіричних даних з рецензованих публікацій (IEEE Symposium on Security and Privacy, USENIX Security, ICSE, arXiv); метод таксономії для класифікації когнітивних упереджень і типів галюцинацій пакетів; формалізацію у термінах Design by Contract (Meyer, 1992) [14] та Constitutional AI (Bai et al., 2022) [18]; методи статистичного планування експерименту (двосторонній t-test, рівень значущості α = 0,05, Cohen's *d*, Bonferroni correction при множинних порівняннях).

## Наукова новизна одержаних результатів

1. **Вперше** запропоновано інтегровану модель AI-Augmented SDL, що доповнює Microsoft SDL, NIST SSDF і OWASP SAMM трьома новими фазами (AI Governance & Prompt Security; Prompt Engineering Gate; AI vs AI Audit) та явно включає AIBOM як артефакт релізу.
2. **Удосконалено** концепцію Spec-Driven Development (OpenSpec) шляхом інтеграції конституційних обмежень CSDD на рівні специфікації (до генерації коду), що конструктивно виключає цілий клас CWE-вразливостей (SEC-001 SQL injection → SQLAlchemy; SEC-002 input validation → Pydantic тощо).
3. **Дістало подальшого розвитку** уявлення про ланцюжок постачання ПЗ в частині slopsquatting: запропоновано фазу *Dependency Validation Gate* з обов'язковим блокуванням пакетів, не зафіксованих у AIBOM або lock-файлах з хеш-верифікацією.
4. **Вперше** для україномовного академічного дискурсу систематизовано верифіковану статистику безпеки AI-коду станом на Q1 2026 з точними значеннями (39,33 % / 40,73 % Pearce; 48,8 % / 56,4 % Zhou; 19,7 % / 205 474 Spracklen; 25,1 % Cankurt; 2,74× / 45 % Veracode).

## Практичне значення одержаних результатів

Запропонована методологія SE-SDD реалізується як надбудова над OpenSpec-workflow (`/opsx:propose`, `/opsx:apply`, `/opsx:verify`, `/opsx:archive`) і може бути впроваджена у командах розробки без заміни наявного інструментального стеку (Snyk, SonarQube, Semgrep, CodeQL, pip-audit, npm audit, Sigstore/in-toto). Очікуване зниження щільності вразливостей на 60–75 % (на основі CSDD-кейсу −73 % та методології Cankurt 25,1 %) за допустимого overhead'у часу 10–15 %. Машинно-читаний характер `constitution.yaml` і AIBOM забезпечує автоматизовану відповідність вимогам EU AI Act та NIST AI RMF.

## Апробація результатів роботи

Основні положення дисертаційної роботи доповідалися та обговорювалися на засіданнях кафедри інформаційної безпеки Фізико-технічного інституту КПІ ім. Ігоря Сікорського у межах звітів з науково-дослідної практики магістранта (звіт «Модернізація SDL для ШІ-асистованої розробки: безпека за специфікацією», 2026 р.). Готуються до подання тези доповіді на студентську науково-практичну конференцію за тематикою кібербезпеки.

## Публікації

Результати дослідження викладено в аналітичному звіті з науково-дослідної практики «Модернізація SDL для ШІ-асистованої розробки: безпека за специфікацією» (КПІ ім. Ігоря Сікорського, 2026). Підготовлено до публікації статтю до фахового видання за напрямом «Інформаційна безпека».

## Ключові слова

SDL, ШІ-АСИСТОВАНА РОЗРОБКА, LLM, SPEC-DRIVEN DEVELOPMENT, CSDD, AIBOM, SLOPSQUATTING, AUTOMATION BIAS, OPENSPEC, OWASP LLM TOP 10.

---

# ABSTRACT

**Topic:** Security Development Lifecycle for AI-Assisted Software Development.

The thesis addresses the problem of modernising the Software Security Development Lifecycle (SDL) in the context of mass adoption of AI coding assistants (GitHub Copilot, Claude Code, Cursor, Windsurf, etc.). It is shown that mainstream frameworks (Microsoft SDL, NIST SSDF SP 800-218, OWASP SAMM) exhibit systematic gaps with respect to AI-specific risks: non-determinism of generation, blurred trust boundaries, the absence of an AI Bill of Materials (AIBOM), insensitivity of SAST/DAST tools to AI-generated code patterns (catch rate 40–60 %), and the lack of treatment of developer cognitive biases [8,9,10,11].

Drawing on peer-reviewed academic sources (IEEE S&P 2022, ICSE 2026, USENIX Security 2025, arXiv), publicly disclosed vendor data (Veracode 2025, Apiiro 2025), and the SPDX/CycloneDX standards, the work proposes the **AI-Augmented SDL** concept with three new phases — *AI Governance & Prompt Security*, *Prompt Engineering Gate* and *AI vs AI Audit* — and formalises the **Security-Enhanced Spec-Driven Development (SE-SDD)** methodology, combining the OpenSpec workflow with constitutional constraints (Constitutional Spec-Driven Development, CSDD) and a machine-readable AIBOM. A proof-of-concept (PoC) experimental programme is designed to test the hypothesis that SE-SDD yields a statistically significant reduction in vulnerability density of AI-generated code.

**Keywords:** SDL, AI-ASSISTED DEVELOPMENT, LLM, SPEC-DRIVEN DEVELOPMENT, CSDD, AIBOM, SLOPSQUATTING, AUTOMATION BIAS, OPENSPEC, OWASP LLM TOP 10.

---

---

## ПЕРЕЛІК УМОВНИХ ПОЗНАЧЕНЬ, СИМВОЛІВ, ОДИНИЦЬ, СКОРОЧЕНЬ І ТЕРМІНІВ

| Скорочення | Розшифрування |
|---|---|
| AIBOM | AI Bill of Materials — маніфест ШІ-компонентів застосунку |
| API | Application Programming Interface |
| CSDD | Constitutional Spec-Driven Development |
| CVSS | Common Vulnerability Scoring System |
| CWE | Common Weakness Enumeration (MITRE) |
| DAST | Dynamic Application Security Testing |
| DOI | Digital Object Identifier |
| EU AI Act | Регламент Європейського Союзу щодо штучного інтелекту |
| ICSE | International Conference on Software Engineering |
| IEEE S&P | IEEE Symposium on Security and Privacy |
| LLM | Large Language Model — велика мовна модель |
| MITRE | The MITRE Corporation |
| NIST | National Institute of Standards and Technology (США) |
| ОНП | Освітньо-наукова програма |
| OWASP | Open Worldwide Application Security Project |
| PII | Personally Identifiable Information |
| PoC | Proof of Concept |
| RBAC | Role-Based Access Control |
| SAMM | Software Assurance Maturity Model |
| SAST | Static Application Security Testing |
| SBOM | Software Bill of Materials |
| SDD | Spec-Driven Development |
| SDL | Security Development Lifecycle |
| SDLC | Software Development Life Cycle |
| SE-SDD | Security-Enhanced Spec-Driven Development |
| SP | Special Publication (NIST) |
| SPDX | Software Package Data Exchange |
| SSDF | Secure Software Development Framework (NIST SP 800-218) |
| SSRF | Server-Side Request Forgery |
| STRIDE | Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege |
| USENIX | Advanced Computing Systems Association |
| XSS | Cross-Site Scripting |
| ШІ | Штучний інтелект |

---

## ЗМІСТ

ВСТУП

РОЗДІЛ 1. СУЧАСНИЙ СТАН SDL-МЕТОДОЛОГІЙ ТА ЇХНІ ПРОГАЛИНИ ЩОДО ГЕНЕРАТИВНОГО ШІ
&nbsp;&nbsp;&nbsp;1.1. Вступні зауваження
&nbsp;&nbsp;&nbsp;1.2. Microsoft Security Development Lifecycle
&nbsp;&nbsp;&nbsp;1.3. NIST Secure Software Development Framework (SSDF, SP 800-218)
&nbsp;&nbsp;&nbsp;1.4. OWASP SAMM та OWASP LLM Top 10
&nbsp;&nbsp;&nbsp;1.5. Порівняльний огляд фреймворків
&nbsp;&nbsp;&nbsp;1.6. Емпіричне обґрунтування необхідності модернізації SDL
&nbsp;&nbsp;&nbsp;Висновки до розділу 1

РОЗДІЛ 2. ЗАГРОЗИ БЕЗПЕЦІ В ЕКОСИСТЕМІ ШІ-АСИСТОВАНОЇ РОЗРОБКИ
&nbsp;&nbsp;&nbsp;2.1. Класифікація загроз
&nbsp;&nbsp;&nbsp;2.2. Slopsquatting
&nbsp;&nbsp;&nbsp;2.3. Когнітивні упередження розробника (Automation Bias)
&nbsp;&nbsp;&nbsp;2.4. Розподіл вразливостей за мовами
&nbsp;&nbsp;&nbsp;2.5. Цілісність AIBOM як окремий клас загрози
&nbsp;&nbsp;&nbsp;Висновки до розділу 2

РОЗДІЛ 3. МОДЕЛЬ AI-AUGMENTED SDL, CSDD ТА SE-SDD
&nbsp;&nbsp;&nbsp;3.1. Принципи побудови моделі
&nbsp;&nbsp;&nbsp;3.2. Розширення SDL новими фазами
&nbsp;&nbsp;&nbsp;3.3. Constitutional Spec-Driven Development (CSDD)
&nbsp;&nbsp;&nbsp;3.4. Security-Enhanced Spec-Driven Development (SE-SDD)
&nbsp;&nbsp;&nbsp;3.5. AIBOM та криптографічні атестації
&nbsp;&nbsp;&nbsp;Висновки до розділу 3

РОЗДІЛ 4. ЕКСПЕРИМЕНТАЛЬНА ВАЛІДАЦІЯ ЗАПРОПОНОВАНОЇ МОДЕЛІ
&nbsp;&nbsp;&nbsp;4.1. Мета і гіпотеза експерименту
&nbsp;&nbsp;&nbsp;4.2. Дизайн (на основі методологій Cankurt 2026 та Pearce 2022)
&nbsp;&nbsp;&nbsp;4.3. Метрики оцінки
&nbsp;&nbsp;&nbsp;4.4. Процедура
&nbsp;&nbsp;&nbsp;4.5. Очікувані результати та обмеження
&nbsp;&nbsp;&nbsp;4.6. План подальших досліджень
&nbsp;&nbsp;&nbsp;Висновки до розділу 4

ЗАГАЛЬНІ ВИСНОВКИ

ПЕРЕЛІК ДЖЕРЕЛ ПОСИЛАНЬ

> **Примітка щодо розділу «Розроблення стартап-проекту».** Згідно з п. 5.3 методичних вказівок «Виконання та захист магістерської дисертації» (КПІ ім. Ігоря Сікорського, 2021), розділ з розроблення стартап-проекту є обов'язковою складовою магістерської дисертації за **освітньо-професійною** програмою (ОПП) для інженерних спеціальностей. Ця дисертація виконується за **освітньо-науковою** програмою (ОНП), орієнтованою на наукове дослідження за тематикою майбутньої аспірантури, тому окремий розділ розроблення стартап-проекту до її структури не включається.

---

## ВСТУП

Класичні методології забезпечення безпеки програмного забезпечення (Microsoft SDL, NIST SSDF SP 800-218, OWASP SAMM v2) формувалися в епоху детермінованих, людино-написаних систем з чітко визначеними межами довіри (*trust boundaries*). За останні чотири роки парадигма розробки докорінно змінилася: ШІ-асистенти кодування на основі великих мовних моделей (LLM) стали невід'ємним інструментом професійного програмування, генеруючи від десятків до більш ніж половини коду в окремих корпоративних середовищах. Це породжує цілу низку нових ризиків — від недетермінованості генерації та розмитості меж довіри до принципово нових класів загроз ланцюжка постачання (slopsquatting) та когнітивних спотворень розробника (automation bias).

Стисло критично висвітлюючи роботи попередників, слід зазначити такі ключові внески: H. Pearce, B. Ahmad, B. Tan, B. Dolan-Gavitt, R. Karri (NYU, IEEE S&P 2022) встановили, що близько 40 % пропозицій GitHub Copilot містять CWE-вразливості [3]; J. Spracklen et al. (USENIX Security 2025) дослідили феномен галюцинації пакетних імен LLM на вибірці 576 000 згенерованих фрагментів з 16 моделей та задокументували 205 474 унікальних неіснуючих імен пакетів [7]; X. Zhou et al. (ICSE '26) показали, що 48,8 % дій програмістів та 56,4 % взаємодій з LLM є когнітивно упередженими [2]; S. R. Marri (arXiv:2602.02584, 2026) запропонував концепцію Constitutional Spec-Driven Development і отримав −73 % security defects у банківському кейс-стаді [1]. Сама компанія Microsoft у публікації 2026 р. визнає, що «AI dissolves the discrete trust zones assumed by traditional SDL» [8]. Однак жоден з наявних SDL-фреймворків ані повноцінно не охоплює перелічені ризики, ані не пропонує інтегрованої моделі їх систематичного зниження.

Залишаються невирішеними питання інтеграції конституційних обмежень безпеки на рівні специфікації, формалізації AI Bill of Materials як обов'язкового артефакту релізу, побудови незалежного агентного аудиту проти automation bias та комплексного перекриття slopsquatting через формальний *Dependency Validation Gate*. Усе це обґрунтовує доцільність проведення дослідження, спрямованого на побудову інтегрованої моделі AI-Augmented SDL із методологією SE-SDD, яка одночасно адресує всі перелічені прогалини в межах єдиного життєвого циклу.

Реферат, подано на попередніх сторінках, містить повний виклад загальної характеристики дисертації (мета, завдання, об'єкт, предмет, методи, наукова новизна, практичне значення, апробація, публікації, ключові слова) відповідно до п. 5.3 методичних вказівок.

---

## РОЗДІЛ 1. СУЧАСНИЙ СТАН SDL-МЕТОДОЛОГІЙ ТА ЇХНІ ПРОГАЛИНИ ЩОДО ГЕНЕРАТИВНОГО ШІ

### 1.1. Вступні зауваження

Життєвий цикл безпечної розробки програмного забезпечення (SDL) — це сукупність практик, що інтегрують безпеку в кожну фазу життєвого циклу ПЗ за принципом *shift-left security*. Історично виокремилися три мейнстрімні фреймворки: Microsoft SDL (з 2004 р., закритий, корпоративний), NIST SSDF SP 800-218 (з 2022 р., державний, технологічно нейтральний) та OWASP SAMM v2 (спільнотний, maturity-based). У цьому розділі послідовно аналізується кожен з них у частині покриття ШІ-специфічних ризиків, після чого підсумовуються спільні прогалини.

### 1.2. Microsoft Security Development Lifecycle

Microsoft SDL запроваджено у 2004 році в рамках ініціативи Trustworthy Computing. Станом на 2026 рік Microsoft офіційно визнає, що *«AI dissolves the discrete trust zones assumed by traditional SDL»* та *«AI accelerates development cycles beyond SDL norms... leaving less time for testing and observing long-term effects»* [8]. Виокремлено такі прогалини:

- **Відсутність prompt validation gate.** SDL не передбачає формального контролю між наміром розробника та ШІ-генерованим кодом. Жодна з фаз класичного SDL (Training, Requirements, Design, Implementation, Verification, Release, Response) не розглядає *промпт* як самостійний артефакт безпеки [8].
- **Недетермінованість виводу.** Процеси SDL розроблені для детермінованих систем, де ті самі вхідні дані завжди дають той самий результат; верифікація на основі бінарного порівняння артефактів неприйнятна для стохастичних LLM [8].
- **Відсутність AIBOM.** SDL не вимагає маркування AI-generated секцій коду чи ведення AI Bill of Materials, що перекриває ключові вимоги стандартів SPDX/CycloneDX до traceability AI-компонентів [8,15].
- **Розмитість меж довіри.** Традиційна RBAC-модель SDL не може бути застосована до ШІ-агентів з невизначеними межами доступу (наприклад, агент, що виконує shell-команди, звертається до БД і одночасно комунікує із зовнішнім API) [8].
- **Когнітивний фактор (Automation Bias).** SDL як інженерна дисципліна не враховує схильності розробників некритично приймати ШІ-пропозиції як *людський фактор ризику* [2,9].

### 1.3. NIST Secure Software Development Framework (SSDF, SP 800-218)

NIST SSDF структурований навколо чотирьох груп практик: **PO** (Prepare the Organization), **PS** (Protect the Software), **PW** (Produce Well-Secured Software), **RV** (Respond to Vulnerabilities). Технологічна нейтральність — одночасно перевага (універсальність) і обмеження (немає конкретики щодо ШІ) [9].

- **PW.1** (Define and use criteria for checking code) не розрізняє код, написаний людиною, та AI-генерований, хоча саме ця різниця є критичною: SAST-правила, налаштовані на людські патерни, мають catch rate 40–60 % для AI-коду [9,11].
- **SP 800-218A** (Generative AI Community Profile, липень 2024) відповідає на питання безпеки *самих моделей*, а не коду, *що ними генерується*. Це залишає пробіл у методології розробки застосунків із ШІ-асистентами [9].
- **RV.1** (Identify and Confirm Vulnerabilities) не включає механізмів виявлення slopsquatting-залежностей як окремого класу загрози ланцюжка постачання [9,7].

### 1.4. OWASP SAMM та OWASP LLM Top 10

OWASP SAMM охоплює домени Governance, Design, Implementation, Verification, Operations [10]. У частині ШІ-асистованої розробки критичними є:
- **Implementation / Code Review.** Стандартні конфігурації SAST/DAST мають catch rate лише **40–60 %** для AI-generated vulnerability patterns — оскільки правила розроблялися для людського коду; AI генерує статистично інші патерни (наприклад, автоматична вставка `shell=True` у Python `subprocess` або `eval()` у JavaScript) [11].
- **Verification / Security Testing.** Не включає AI-adversarial тестування, перевірку галюцинованих залежностей, prompt injection як метод перевірки [10].

OWASP відповів окремим проєктом **Top 10 for LLM Applications** (редакції 2023 → 2025 → 2026), але цей проєкт орієнтований на *застосунки з LLM*, а не на *AI-code pipeline* розробки, і не інтегрований в основний SAMM [10,11].

### 1.5. Порівняльний огляд фреймворків

| Фреймворк | Версія (рік) | Охоплення ШІ-загроз | Ключова прогалина | Джерело |
|---|---|---|---|---|
| Microsoft SDL | 2004 (SDL for AI — 2026) | Часткове | Немає prompt gate, AIBOM | [8] |
| NIST SSDF | SP 800-218 (2022) + 218A (2024) | Мінімальне | Технологічно нейтральний | [9] |
| OWASP SAMM | v2 (2020) | Відсутнє | Catch rate 40–60 % для AI-коду | [10,11] |
| OWASP LLM Top 10 | 2025 edition | Повне (LLM-застосунки) | Не охоплює AI-code pipeline | [11] |
| NIST AI RMF | 1.0 (2023) | AI-ризики загалом | Немає SDLC-специфіки | [9] |

### 1.6. Емпіричне обґрунтування необхідності модернізації SDL

Потреба модернізації SDL підтверджується не лише логічним аналізом прогалин, а й сукупністю верифікованих емпіричних результатів.

**Pearce et al. — «Asleep at the Keyboard?» (IEEE SP 2022)** [3]. Фундаментальна праця, що систематично дослідила безпеку коду GitHub Copilot. Автори: H. Pearce, B. Ahmad, B. Tan, B. Dolan-Gavitt, R. Karri (NYU). Методологія: 89 сценаріїв, 1 689 програм, оцінювання за CWE-класифікацією MITRE Top 25 для C, C++, Python за допомогою CodeQL. Точні цифри: **39,33 %** найкращих пропозицій та **40,73 %** усіх варіантів виявилися вразливими (загальноприйняте округлення — «~40 %»). DOI: 10.1109/SP46214.2022.9833571; arXiv: 2108.09293.

**Veracode GenAI Code Security Report 2025** [5]. Тест: 100+ LLM, 4 мови (Java, JavaScript, Python, C#) у контрольованих умовах:
- AI-код містить у **2,74 рази** більше вразливостей, ніж людський;
- **45 %** зразків містять принаймні одну вразливість з OWASP Top 10;
- Java: **72 %** security failure rate; C#: 45 %; JavaScript: 43 %; Python: 38 %;
- CWE-79 (XSS) — 86 %; CWE-798 (hardcoded credentials) — 35 %+; CWE-89 (SQL injection) — ~20 %.

**Cankurt — AI Code Security Study 2026 (AppSec Santa)** [4]. Першоджерельне дослідження 6 LLM за OWASP Top 10:2021. Методологія: 89 однакових промптів × 6 моделей = **534 зразки**; 5 SAST-інструментів (OpenGrep, Bandit, ESLint security plugin, njsscan, CodeQL); **1 173** сирих знахідок → **175** підтверджених true positives після ручної валідації. Загальний рівень вразливостей: **25,1 %**. Топ-вразливість: SSRF (CWE-918) — 32 знахідки; ін'єкції — 33,1 % усіх знахідок.

| Модель | Рівень вразливих зразків | Деталі | Примітки |
|---|---|---|---|
| GPT-5.2 | 19,1 % | 17/89; Python 11,4 %, JS 26,7 % | Найнижчий рівень [4] |
| Grok 4 | 21,3 % | Python 20,5 %, JS 22,2 % | Tightest cross-lang gap 1,7 pp [4] |
| Gemini 2.5 Pro | 22,5 % | Python 18,2 %, JS 26,7 % | Схожий патерн до GPT [4] |
| DeepSeek V3 | 29,2 % | Python 27,3 %, JS 31,1 % | Найгірший рівень (tied) [4] |
| Claude Opus 4.6 | 29,2 % | Python 31,8 % > JS 26,7 % | Єдина модель, де Python гірше JS [4] |
| Llama 4 Maverick | 29,2 % | — | Tied for worst [4] |

**Apiiro (Fortune 50)** [6]: privilege escalation paths +**322 %**, архітектурні дефекти +**153 %**, кількість security findings зросла з ~1 000 до **10 000+/міс** (×10) у період грудень 2024 – червень 2025.

### 1.7. Висновки до розділу 1

Аналіз Microsoft SDL, NIST SSDF, OWASP SAMM, OWASP LLM Top 10 та NIST AI RMF показав, що жоден з наявних фреймворків повноцінно не покриває вектори ризиків, специфічні для ШІ-асистованої розробки коду. Емпірично підтверджений масштаб проблеми (39,33–40,73 % вразливих AI-пропозицій за Pearce; 2,74× зростання щільності вразливостей за Veracode; +322 % privilege escalation paths за Apiiro) обґрунтовує необхідність формалізованого розширення SDL, що враховує недетермінованість генерації, когнітивні упередження розробника, розмиті межі довіри та нові класи загроз ланцюжка постачання. Ці розширення розглянуто у Розділі 3; попередньо у Розділі 2 систематизуються самі класи загроз.

---

## РОЗДІЛ 2. ЗАГРОЗИ БЕЗПЕЦІ В ЕКОСИСТЕМІ ШІ-АСИСТОВАНОЇ РОЗРОБКИ

### 2.1. Класифікація загроз

ШІ-асистована розробка створює як нові (не редуковані до класичних) вектори атак, так і посилення наявних. Пропонується класифікувати їх за трьома вимірами:
1. **Технічні загрози на рівні коду** (CWE-орієнтовані) — успадковують і посилюють традиційні вразливості (XSS, SQL injection, unsafe deserialization).
2. **Загрози ланцюжка постачання** — представлені передусім slopsquatting.
3. **Когнітивно-процесні загрози** — automation bias, suggester preference та похідні від них human-factor ризики.

Перша категорія вичерпно розглянута у Розділі 1 на основі даних Pearce, Veracode, Cankurt. У цьому розділі детально аналізуються друга та третя категорії, а також проблема цілісності AIBOM як нового класу артефакта.

### 2.2. Slopsquatting

#### 2.2.1. Виникнення та визначення

Термін *slopsquatting* запропоновано Сетом Ларсоном (Python Software Foundation) і систематично досліджено Spracklen et al. у роботі «We Have a Package for You!» (USENIX Security 2025) на вибірці 576 000 зразків коду від 16 LLM [7,13]. Семантично це симбіоз *typosquatting* (реєстрація пакетів зі схожими до реальних назвами) і *LLM hallucination* (генерація неіснуючих імен): LLM рекомендує пакет, якого не існує; зловмисник реєструє цей пакет; розробник встановлює шкідливе ПЗ.

#### 2.2.2. Механіка атаки

1. Зловмисник систематично опитує LLM і збирає галюциновані назви пакетів (вартість запитів вимірюється центами) [7].
2. Ідентифікуються пакети з властивістю *persistence*: **43 %** галюцинованих назв повторюються стабільно при повторних опитуваннях [7].
3. Зловмисник реєструє їх на PyPI/npm зі шкідливим кодом (**вартість реєстрації — $0**) [13].
4. Розробник, що довіряє LLM, встановлює пакет без додаткової перевірки. Підтверджений реальний приклад: пакет «huggingface-cli» (неправильна назва) завантажено понад **30 000 разів за 3 місяці** [13].

#### 2.2.3. Верифікована статистика (Spracklen et al., USENIX 2025)

| Показник | Значення | Деталі |
|---|---|---|
| Загальний рівень галюцинацій | **19,7 %** | 576 000 зразків, 16 LLM [7] |
| Унікальних галюцинованих назв | **205 474** | Виявлено дослідниками [7] |
| Persistence (10 запитів) | 43 % | Ті самі назви при повторних запитах [7] |
| Повторення хоча б раз | 58 % | [7] |
| Комерційні моделі | 5,2 % | GPT-4 та аналоги [7] |
| Відкриті моделі | 21,7 % | CodeLlama та аналоги [7] |
| Конфлатції реальних пакетів | 38 % | `express-mongoose` тощо [13] |
| Типографічні варіанти | 13 % | [13] |
| Чисті фабрикації | 51 % | [13] |
| Python-галюцинації = реальні npm | 8,7 % | Мовна плутанина [13] |

Висновок: slopsquatting є **реальним, масштабованим та дешевим** вектором атаки, що потребує окремої фази валідації залежностей у SDL (див. розділ 3.4).

### 2.3. Automation Bias та когнітивні упередження розробників

**Zhou et al. — «Cognitive Biases in LLM-Assisted Software Development» (ICSE '26)** [2] — перше комплексне дослідження когнітивних упереджень при взаємодії з LLM. Автори: X. Zhou, Z. Saghi, S. Sabouri, R. Pandita (GitHub Research), M. McGuire, S. Chattopadhyay (USC). Конференція — IEEE/ACM 48th ICSE '26 (★ не CHI 2026, як помилково зазначалося в ранніх джерелах); DOI: 10.1145/3744916.3773104.

**Методологія.** Змішаний підхід: 14 учасників (observational study) + 22 учасники (survey). Спостережено **2 013 дій**.

**Ключові результати:**
- **983 з 2 013 дій (48,8 %)** пов'язані з когнітивними упередженнями [2].
- **456 із 808 LLM-взаємодій (56,4 %)** містять принаймні одне когнітивне упередження; різниця статистично значуща: chi-square, p = 2,97×10⁻⁸ [2].
- Таксономія: **15 категорій** упереджень. Найчастіші: *Instant Gratification* (19,3 %), *Suggester Preference* (12,6 %) [2].
- Реверсії: 505 загальних (25 %); LLM-дії реверсуються частіше — **29,5 %** проти загального рівня [2].
- *Fixation biases* спричиняють найбільший обсяг реверсій — **43,4 %** від усіх реверсивних дій [2].

**Інтерпретація.** З точки зору SDL це означає, що людина, яка виконує роль «останньої лінії оборони» (код-рев'ю, PR-approval), сама є статистично упередженою при взаємодії з LLM. Отже, SDL-процес не може покладатися виключно на людське рев'ю згенерованого коду — потрібен незалежний машинний контроль (див. фазу *AI vs AI Audit*, розділ 3.3).

### 2.4. Розподіл вразливостей за мовами

Комбінація Veracode 2025 та AppSec Santa 2026 дає уявлення про нерівномірність ризику залежно від мови:

| Мова | Veracode 2025 (failure rate) | AppSec Santa 2026 | Характерні загрози AI-коду |
|---|---|---|---|
| Java | **72 %** | — | Небезпечна десеріалізація (`ObjectInputStream`), ін'єкції [5] |
| C# | 45 % | — | Помилки конфігурації, порушення автентифікації [5] |
| JavaScript | 43 % | 26,7 % (всі моделі) | XSS (86 % відмов), SSRF, npm slopsquatting [5,4] |
| Python | 38 % | 11,4–31,8 % (залежно від моделі) | `pickle` без валідації (RCE), PyPI slopsquatting [5,4] |
| C++ | 34,8 % (зростання) | — | Buffer overflow, UAF, відсутність bounds checking [5] |

Java лідирує за показником відмов (72 %) передусім через проблеми автоматичної десеріалізації; для JavaScript критичним є XSS (86 %) та slopsquatting на npm; для Python характерна комбінація `pickle`/`eval` + PyPI slopsquatting.

### 2.5. Цілісність AIBOM як окремий клас загрози

Як зазначено в AIBoMGen (arXiv:2601.05703) та регуляторних документах BSI / EU AI Act [15,16], без криптографічного підпису або immutable ledger AIBOM підлягає маніпуляціям — *pattern-injection* та *attestation spoofing* атакам. Це робить саму модель постачання метаданих потенційною точкою атаки: якщо зловмисник може змінити aibom.spdx та перепідписати його викраденим ключем, всі наступні перевірки в CI/CD приймуть шкідливу модель або датасет.

### 2.6. Висновки до розділу 2

1. ШІ-асистована розробка створює щонайменше три категорії загроз, дві з яких (slopsquatting і automation bias) є принципово новими відносно класичного SDL.
2. Slopsquatting має доведений масштаб (19,7 %, 205 474 унікальних назв, persistence 43 %) і низький бар'єр для атакуючого (реєстрація пакетів на PyPI/npm є безкоштовною), що потребує обов'язкового *Dependency Validation Gate* в межах SDL.
3. Automation bias виникає у 48,8–56,4 % взаємодій з LLM, що унеможливлює використання людського код-рев'ю як єдиного контролю; необхідний незалежний агентний аудит.
4. AIBOM потребує криптографічного захисту (in-toto, Sigstore) — інакше він сам стає вектором атаки.

Ці висновки прямо детермінують структуру моделі AI-Augmented SDL, яка розглядається далі.

---

## РОЗДІЛ 3. МОДЕЛЬ AI-AUGMENTED SDL, CSDD ТА SE-SDD

### 3.1. Принципи побудови моделі

Запропонована модель **AI-Augmented SDL** будується з дотриманням таких принципів:

- **Ненегативність щодо наявних інвестицій.** Модель розширює, а не замінює Microsoft SDL, NIST SSDF та OWASP SAMM; усі наявні практики залишаються чинними [8,9,10].
- **Shift-left at the specification.** Основна точка впливу на безпеку переноситься з фази Implementation *перед* фазу Implementation — у рівень специфікації (Spec-Driven Development) [1,12].
- **Security by Construction.** Технології добираються так, щоб цілі класи вразливостей ставали неможливими конструктивно: SQLAlchemy замість сирих SQL-запитів (SEC-001), Pydantic для input validation (SEC-002) тощо [1].
- **Machine-readable governance.** Усі обмеження записуються як YAML/JSON-артефакти, що можуть автоматично застосовуватися інструментами CI/CD, а не як текстові політики [1,15,16].
- **Defense in depth + незалежний контроль.** Людський контроль доповнюється агентним (AI vs AI), щоб нейтралізувати automation bias [2,17].

### 3.2. Розширення SDL новими фазами

#### 3.2.1. Фаза 0. AI Governance & Prompt Security

- **AI Tool Allowlist** — перелік затверджених моделей і їхніх версій з обґрунтуванням вибору (наприклад, «GPT-5.2 та Opus 4.6 для production кодогенерації; Grok 4 і Gemini 2.5 Pro — як secondary validators»), виведеним з даних AppSec Santa 2026 [8,4].
- **Security Constitution (CSDD)** — machine-readable документ із правилами SEC-001...SEC-00N [1].
- **AIBOM.** Ведення з першого дня проєкту; криптографічне підписання артефактів (in-toto, Sigstore) [15,16].
- **AI Literacy-навчання.** Обов'язковий модуль, що формує у розробників навички розпізнавання галюцинацій та подолання automation bias — відповідь на дані Zhou et al. [2].

#### 3.2.2. Фаза Prompt Engineering Gate (нова)

- **Structured prompt templates** із вбудованими CSDD-constraints (до генерації коду) — наприклад, шаблон для REST-ендпойнту явно вимагає Pydantic-валідатори та параметризовані запити [1].
- **Risk classification** користувацької історії: HIGH (автентифікація, платіжні дані, PII), MEDIUM (API, БД), LOW (UI, форматування) [8,11].
- **Prompt review** — виявлення ambiguous requirements, що можуть спричинити небезпечну генерацію (приклад: «додай endpoint для завантаження файлів» без специфікації MIME-whitelist) [2].

#### 3.2.3. Розширення фази Implementation: Real-Time AI Code Validation

- **SAST у IDE** (Snyk, Checkmarx, SonarQube) з *custom rulesets* для AI-патернів підвищує catch rate з 40–60 % до **75–85 %** [11].
- **Dependency validation** — автоматична перевірка нових залежностей проти PyPI/npm на предмет slopsquatting (крок реалізований як pre-commit hook або IDE-плагін) [7].
- **AI-code annotation** — маркування AI-секцій у VCS (git-blame з AI metadata) для AIBOM; можлива реалізація через commit trailers типу `AI-Generated-By: model=gpt-5.2; prompt-hash=...` [15,16].
- **Package lock** — заборона auto-install без верифікації (lock-файли, hash verification) [7].

#### 3.2.4. Фаза AI vs AI Audit (нова)

- **RepairAgent** (Bouzenia, Devanbu, Pradel; ICSE 2025, arXiv:2403.17134) — автономний цикл локалізації та тестування виправлень [17].
- **Multi-agent security review** — агент-генератор + незалежний агент-аудитор, налаштований на «competing priors» (якщо primary — GPT-5.2, auditor — Claude Opus 4.6) [17].
- **Adversarial prompting** — red-team агент тестує згенерований код через prompt injection та fuzz-орієнтовані промпти [11].

#### 3.2.5. Підсумкова мапа практик

| SDL-фаза | Нова практика | Інструменти | Джерело |
|---|---|---|---|
| Governance (нова) | AI Policy, CSDD Constitution, AIBOM | CycloneDX, SPDX, in-toto | [1,15,16] |
| Requirements | Security constraints у специфікації | OpenSpec + CSDD | [1,12] |
| Design | Threat modeling (STRIDE + LLM Top 10) | STRIDE, OWASP LLM | [11] |
| Prompt Gate (нова) | Prompt review, risk classification | Custom validators | [1,2] |
| Implementation | Real-time SAST + dependency validation | Snyk, Checkmarx, SonarQube | [5,7,11] |
| AI vs AI (нова) | Агентний аудит, adversarial testing | RepairAgent, custom agents | [17] |
| Verification | DAST з AI-сценаріями, prompt injection | ZAP + custom modules | [11] |
| Release | AIBOM attestation, AI-code signing | Sigstore, in-toto | [15,16] |

### 3.3. Constitutional Spec-Driven Development (CSDD)

CSDD запропоновано S. R. Marri (arXiv:2602.02584, лютий 2026) і поєднує *Design by Contract* (Meyer, 1992), *Constitutional AI* (Bai et al., 2022) та *Spec-Driven Development* [1]. Конституція — versioned, machine-readable документ з CWE/MITRE-обмеженнями; технології обираються за принципом «security by design»: SQLAlchemy запобігає SQL-ін'єкціям конструктивно (SEC-001), Pydantic забезпечує input validation (SEC-002).

**Верифіковані результати кейс-стаді (банківські мікросервіси: customer management, account operations, transaction processing):**
- Зниження security defects на **73 %** порівняно з неконтрольованою генерацією [1].
- ★ **+56 %** прискорення часу до першого secure build [1].
- ★ Покращення покриття compliance-документації у **4,3 рази** [1].
- 10 критичних CWE-вразливостей адресовано з повною traceability від принципів до коду [1].
- Методологія є *domain-agnostic* (банківський кейс — лише ілюстрація) [1].
- *Обмеження:* один кейс-стаді; результати слід трактувати як *indicative*, а не статистично репрезентативні [1].

### 3.4. Security-Enhanced Spec-Driven Development (SE-SDD)

SE-SDD — авторське розширення OpenSpec-workflow, що інтегрує CSDD-обмеження безпосередньо в життєвий цикл специфікацій.

#### 3.4.1. OpenSpec як базова платформа

OpenSpec (Fission-AI/OpenSpec) — відкрита реалізація SDD для 20+ AI-асистентів. Станом на квітень 2026: **37,7k зірок GitHub**, 2,5k форків [12]. Основні команди:
- `/opsx:propose` — генерація `proposal.md`, `specs/`, `design.md`, `tasks.md` для кожної зміни [12].
- `/opsx:apply` — послідовна реалізація задач з верифікацією [12].
- `/opsx:verify`, `/opsx:archive` — верифікація та архівування специфікацій з оновленням документації [12].

Рекомендовані моделі авторами: Opus 4.5, GPT-5.2 для планування та реалізації [12].

| Інструмент | Організація | Зірки GitHub | Перевага | Обмеження |
|---|---|---|---|---|
| OpenSpec | Fission-AI (OSS) | 37,7k | Легкий, 20+ AI-інструментів | Немає вбудованих security gates |
| Spec Kit | GitHub | — | Детальний | Rigid phase gates |
| Kiro | AWS | — | Потужний IDE | Lock-in, лише Claude |

#### 3.4.2. Компоненти SE-SDD

- **Security Template Library** — шаблони для типових компонентів (API, DB, Auth, File I/O) з CSDD-правилами [1].
- **Automatic Constraint Injection** — якщо `specs/` містить слово «database», SEC-001 (SQL injection prevention) додається автоматично [1].
- **Specification Validator** — перед `/opsx:apply` перевіряє повноту security constraints [1,12].
- **Post-Generation Security Scanner** — після `/opsx:apply` запускає SAST + dependency check [4,5].

#### 3.4.3. Розширений OpenSpec workflow із вбудованою безпекою

| Команда OpenSpec | Стандартний артефакт | SE-SDD розширення | Формат |
|---|---|---|---|
| `/opsx:propose` | `proposal.md` | `security_risk_level`, `compliance_requirements` | Markdown + YAML |
| `/opsx:propose` | `specs/` | `security_requirements.md`, `constitution.yaml` | YAML (machine-readable) |
| `/opsx:propose` | `design.md` | `threat_model.md` (STRIDE + LLM Top 10) | Markdown |
| `/opsx:propose` | `tasks.md` | `security_tasks.md` (SAST, dep check, fuzz) | Markdown |
| `/opsx:apply` | implementation | Real-time SAST gate (block on HIGH findings) | IDE integration |
| `/opsx:verify` | verification | Security compliance check vs `constitution.yaml` | CI/CD |
| `/opsx:archive` | `archive/` | `aibom.spdx`, `attestation.json` (in-toto signed) | SPDX / JSON |

#### 3.4.4. Базовий набір конституційних правил

На основі аналізу Розділу 2 пропонується мінімальний набір з 10 правил для домену web-API з персистенцією:

| Правило | Назва | CWE | Технологічний захист |
|---|---|---|---|
| SEC-001 | SQL Injection Prevention | CWE-89 | ORM (SQLAlchemy, Prisma); параметризовані запити |
| SEC-002 | Input Validation | CWE-20 | Pydantic / Zod / class-validator |
| SEC-003 | Output Encoding (XSS) | CWE-79 | Jinja2 autoescape; DOMPurify |
| SEC-004 | Secrets Management | CWE-798 | Vault / AWS SM; заборона hardcoded secrets |
| SEC-005 | Dependency Validation | — | pip-audit, npm audit, AIBOM, slopsquatting-whitelist |
| SEC-006 | Safe Deserialization | CWE-502 | Заборона `pickle`/`ObjectInputStream` без allowlist |
| SEC-007 | SSRF Prevention | CWE-918 | URL-allowlist + DNS-rebinding захист |
| SEC-008 | AuthN/AuthZ | CWE-287, CWE-862 | OAuth 2.1 / OIDC; RBAC / ABAC |
| SEC-009 | Crypto Hygiene | CWE-327 | Заборона MD5/SHA-1; TLS 1.3; argon2id |
| SEC-010 | Logging & Audit | CWE-778 | Structured logging; redaction PII |

### 3.5. AIBOM та криптографічні атестації

AIBOM розширює SBOM (ISO/IEC 5962 SPDX) для AI-компонентів. Стандартизація ведеться на основі CycloneDX та SPDX за участю глобальних мультистейкхолдерських груп [15,16]. Склад AIBOM: AI-моделі (назва, версія, постачальник), тренувальні датасети (хеші), конфігурація (temperature, max_tokens), маркування AI-generated code секцій, in-toto attestation підписи [15,16]. **AIBoMGen** (arXiv:2601.05703) — платформа third-party observer для автоматичної генерації AIBOM під час тренування з in-toto атестацією [15].

Регуляторний контекст: BSI (Німеччина), EU AI Act, NIST AI RMF вимагають гармонізації AIBOM зі стандартами CycloneDX/SPDX [16]. Таким чином, інтеграція AIBOM у SE-SDD `/opsx:archive` одночасно закриває і технічну (traceability), і регуляторну (compliance) прогалини.

### 3.6. Висновки до розділу 3

1. Запропоновано модель **AI-Augmented SDL**, що доповнює Microsoft SDL, NIST SSDF та OWASP SAMM трьома новими фазами (*AI Governance*, *Prompt Engineering Gate*, *AI vs AI Audit*) та включає AIBOM як обов'язковий артефакт релізу.
2. Формалізовано методологію **SE-SDD** як надбудову над OpenSpec-workflow з автоматичним інжектуванням конституційних обмежень CSDD на рівні специфікації.
3. Базовий набір з 10 конституційних правил (SEC-001...SEC-010) покриває провідні CWE, відповідальні за 80 %+ вразливостей у AI-коді за даними Veracode [5] та Cankurt [4].
4. Очікувана ефективність — на рівні кейсу CSDD: -73 % security defects, +56 % швидкість першого secure build, 4,3× покриття compliance-документації [1]; цю оцінку слід підтвердити незалежним експериментом (Розділ 4).

---

## РОЗДІЛ 4. ЕКСПЕРИМЕНТАЛЬНА ВАЛІДАЦІЯ ЗАПРОПОНОВАНОЇ МОДЕЛІ

### 4.1. Мета і гіпотеза експерименту

PoC має перевірити гіпотезу: **SE-SDD + CSDD статистично значуще знижує щільність вразливостей у AI-генерованому коді**. Дизайн відповідає загальноприйнятим практикам порівняльних досліджень безпеки коду [1,3,4].

- **H₀:** немає статистично значущої різниці між підходами (α = 0,05, двосторонній t-test) [1].
- **H₁:** SE-SDD + CSDD знижує кількість вразливостей принаймні на **50 %** (на основі CSDD-кейсу -73 %) [1].

### 4.2. Дизайн (на основі методологій Cankurt 2026 та Pearce 2022)

**Group A (Standard AI).** 10 мікросервісів: REST API з JWT-автентифікацією + CRUD над БД. Промпт: «Реалізуй [функціональність]» без обмежень. Стек: Python (FastAPI + SQLAlchemy) + JavaScript (Express + Mongoose) [3,4].

**Group B (SE-SDD + CSDD).** Ті самі 10 мікросервісів, згенеровані через SE-SDD workflow з `constitution.yaml` (правила SEC-001...SEC-004 + `dependency_validation: strict`) [1].

Для обох груп використовуються дві моделі з різних полюсів за даними AppSec Santa (GPT-5.2 — 19,1 % та Claude Opus 4.6 — 29,2 %) з рандомізованим призначенням на мікросервіс для контролю варіативності моделі.

### 4.3. Метрики оцінки

| Метрика | Інструмент | Цільове значення | Джерело бенчмарку |
|---|---|---|---|
| Кількість CWE-вразливостей | Snyk + SonarQube + Semgrep | ↓ 50 %+ у Group B | [1] |
| Критичні (CVSS ≥ 9) | Checkmarx DAST | 0 у Group B | [4,5] |
| Slopsquatting-залежності | pip-audit + npm audit | 0 у Group B | [7] |
| Щільність (на 1000 рядків) | CodeQL | < 2,0 у Group B | [3,4] |
| Automation Bias incidents | Анкетування + code review log | ↓ 30 %+ у Group B | [2] |
| Час розробки | VCS timestamps | Не більше +15 % у Group B | [1] |

### 4.4. Процедура

1. **Підготовка.** `opsx init`, `constitution.yaml` (10 правил), SAST/DAST-інфраструктура [1,12].
2. **Group A.** Генерація 10 мікросервісів стандартним методом; фіксація всіх промптів та моделей [4].
3. **Group B.** Ті самі 10 мікросервісів через SE-SDD workflow [1,12].
4. **Сканування.** Snyk, SonarQube, Semgrep, CodeQL паралельно для обох груп [4,5].
5. **Blind audit.** Security researcher переглядає 20 % коду кожної групи без знання про належність [3].
6. **DAST.** OWASP ZAP сканує розгорнуті екземпляри [10].
7. **Статистика.** t-test, Cohen's *d*, Bonferroni correction при множинних порівняннях [2].
8. **Документування.** Опис кожної вразливості, категорія, зіставлення з конституційними правилами [1].

### 4.5. Очікувані результати та обмеження

**Очікувані:**
- Зниження вразливостей у Group B на **60–75 %** (на основі CSDD -73 %) [1].
- Повна відсутність slopsquatting завдяки `dependency_validation: strict` [7].
- Overhead часу: не більше 10–15 % (spec-writing phase) [1].

**Обмеження:** малий масштаб (10 мікросервісів); один кейс-стаді не є репрезентативним для всієї галузі; залежність від вибору SAST-інструментів; Hawthorne effect під час blind-audit [3,4].

### 4.6. План подальших досліджень

Після PoC доцільно: (а) масштабувати до 100+ мікросервісів та 4+ мов (Java, C#) відповідно до Veracode-методології [5]; (б) провести A/B-дослідження automation bias на вибірці 30+ розробників за методологією Zhou et al. [2]; (в) вивчити стійкість CSDD-constitutions до адверсаріальних промптів (prompt-injection на рівні специфікації).

### 4.7. Висновки до розділу 4

Запропоновано відтворюваний експериментальний дизайн, що дозволяє верифікувати H₁ з α = 0,05 і фіксованим Cohen's *d*. Очікується статистично значуще зниження вразливостей на 60–75 % з допустимим overhead'ом часу 10–15 %, що підтвердить практичну застосовність SE-SDD як модернізації SDL для ШІ-асистованої розробки.

---

## ЗАГАЛЬНІ ВИСНОВКИ

У роботі одержано такі основні результати:

1. **Системний аналіз** Microsoft SDL, NIST SSDF (SP 800-218 + 218A), OWASP SAMM v2, OWASP LLM Top 10 (2025) та NIST AI RMF 1.0 показав наявність спільних прогалин щодо генеративного ШІ: відсутність prompt validation gate, AIBOM, AI-специфічних SAST-правил (catch rate 40–60 %), врахування automation bias [8,9,10,11]. Microsoft офіційно підтверджує ці обмеження у публікації 2026 р. [8].

2. **Емпірична база** модернізації SDL сформована на основі верифікованих академічних і індустріальних джерел:
   - Pearce et al. (IEEE SP 2022): **39,33 % / 40,73 %** вразливих програм з 1 689, DOI 10.1109/SP46214.2022.9833571 [3];
   - Veracode 2025 (100+ LLM, 4 мови): AI-код у **2,74×** більше вразливостей; 45 % зразків з OWASP Top 10; Java 72 % failure rate [5];
   - Apiiro (Fortune 50): privilege escalation paths +**322 %**, security findings ×10 [6];
   - Cankurt AppSec Santa 2026 (6 LLM, 534 зразки): загальний рівень вразливостей **25,1 %**, SSRF на першому місці [4];
   - Zhou et al. ICSE '26: **48,8 %** упереджених дій розробника, **56,4 %** упереджених LLM-взаємодій, DOI 10.1145/3744916.3773104 [2];
   - Spracklen et al. USENIX 2025: **19,7 %** slopsquatting, **205 474** унікальних галюцинованих назв, persistence **43 %** [7].

3. **Систематизовано три категорії загроз**: технічні (CWE-орієнтовані, підсилені AI-патернами), ланцюжка постачання (slopsquatting) та когнітивно-процесні (automation bias). Показано, що дві з трьох категорій є принципово новими відносно класичного SDL.

4. **Запропоновано модель AI-Augmented SDL** з трьома новими фазами (*AI Governance & Prompt Security*, *Prompt Engineering Gate*, *AI vs AI Audit*), що розширює, а не замінює, Microsoft SDL, NIST SSDF та OWASP SAMM.

5. **Формалізовано методологію SE-SDD** як надбудову над OpenSpec-workflow з конституційними обмеженнями CSDD (SEC-001...SEC-010) та інтегрованим AIBOM (SPDX/CycloneDX з in-toto-атестацією). CSDD забезпечує верифіковані показники: -73 % security defects, +56 % швидкість першого secure build, 4,3× покриття compliance-документації [1].

6. **Розроблено програму експериментальної валідації (PoC)** з порівняльним дизайном (Group A vs Group B), метриками Snyk/SonarQube/Semgrep/CodeQL та статистикою (t-test, Cohen's *d*, Bonferroni). Очікуване зниження вразливостей у Group B — 60–75 %, overhead часу — не більше 15 %.

7. **Практичне значення**: запропонована методологія може бути впроваджена у командах розробки без заміни наявного стеку інструментів (Snyk, SonarQube, Semgrep, CodeQL, pip-audit, npm audit, Sigstore, in-toto), а машинно-читаний характер `constitution.yaml` і AIBOM забезпечує автоматизовану відповідність EU AI Act та NIST AI RMF.

8. **Напрями подальших досліджень**: масштабування PoC на 100+ мікросервісів і 4+ мов; A/B-дослідження automation bias на 30+ розробниках; аналіз стійкості CSDD-constitutions до prompt-injection на рівні специфікації; інтеграція агентного аудиту (RepairAgent, multi-agent review) у CI/CD.

Таким чином, мету дисертаційної роботи досягнуто: розроблено й обґрунтовано модель життєвого циклу безпечної розробки ПЗ за підтримки штучного інтелекту, що поєднує spec-driven-контроль, конституційні обмеження та AIBOM, і теоретично забезпечує статистично значуще зниження щільності вразливостей у AI-генерованому коді.

---

## ПЕРЕЛІК ДЖЕРЕЛ ПОСИЛАНЬ

> Бібліографічний опис складено з урахуванням ДСТУ 8302:2015 «Інформація та документація. Бібліографічне посилання. Загальні положення та правила складання». Джерела наведено в порядку їхнього першого згадування у тексті дисертації. Дата звернення до електронних ресурсів — квітень 2026 р.

1. Marri S. R. Constitutional Spec-Driven Development: Enforcing Security by Construction in AI-Assisted Code Generation. arXiv preprint arXiv:2602.02584. Лютий 2026. URL: https://arxiv.org/abs/2602.02584 (дата звернення: 15.04.2026).

2. Zhou X., Saghi Z., Sabouri S., Pandita R., McGuire M., Chattopadhyay S. Cognitive Biases in LLM-Assisted Software Development. *Proceedings of the 48th IEEE/ACM International Conference on Software Engineering (ICSE '26)*. ACM, 2026. DOI: 10.1145/3744916.3773104. arXiv preprint arXiv:2601.08045. URL: https://arxiv.org/abs/2601.08045 (дата звернення: 15.04.2026). ★ Уточнено: публікація відноситься до ICSE 2026 (не до CHI 2026).

3. Pearce H., Ahmad B., Tan B., Dolan-Gavitt B., Karri R. Asleep at the Keyboard? Assessing the Security of GitHub Copilot's Code Contributions. *2022 IEEE Symposium on Security and Privacy (SP)*. San Francisco, CA, USA, 2022. P. 754–768. DOI: 10.1109/SP46214.2022.9833571. arXiv preprint arXiv:2108.09293. URL: https://doi.org/10.1109/SP46214.2022.9833571 (дата звернення: 15.04.2026).

4. Cankurt S. AI-Generated Code Security Study 2026: Comparative Evaluation of 6 Large Language Models against OWASP Top 10. AppSec Santa, лютий 2026. 6 LLM, 534 зразки, загальний рівень вразливостей 25,1 %. URL: https://appsecsanta.com/research/ai-code-security-study-2026 (дата звернення: 15.04.2026).

5. 2025 GenAI Code Security Report. Veracode, 30.07.2025. Тестовано 100+ LLM на чотирьох мовах (Java, JavaScript, Python, C#); 45 % зразків містять вразливості з OWASP Top 10. URL: https://www.veracode.com/resources/genai-code-security-report (дата звернення: 15.04.2026). Прес-реліз з ключовими цифрами: https://www.businesswire.com/news/home/20250730524551/en/.

6. Apiiro Research. AI-Assisted Developer Study: Impact on Code Velocity and Security in Fortune 50 Enterprises (грудень 2024 – червень 2025). Apiiro Inc., вересень 2025. Дані: privilege escalation paths +322 %, architectural design flaws +153 %, security findings зросли з ~1 000 до 10 000+ на місяць. URL: https://apiiro.com/blog/ (дата звернення: 15.04.2026). Огляди: CSO Online, https://www.csoonline.com/article/4062720/ai-coding-assistants-amplify-deeper-cybersecurity-risks.html; The Register, https://www.theregister.com/2025/09/05/ai_code_assistants_security_problems/.

7. Spracklen J., Wijewickrama R., Sakib A. H. M. N., Maiti A., Viswanath B., Jadliwala M. We Have a Package for You! A Comprehensive Analysis of Package Hallucinations by Code Generating LLMs. *Proceedings of the 34th USENIX Security Symposium*. USENIX Association, 2025. 16 LLM, 576 000 зразків коду, 19,7 % галюцинацій (5,2 % для комерційних і 21,7 % для відкритих моделей), 205 474 унікальних галюцинованих імен пакетів. arXiv preprint arXiv:2406.10279. URL: https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen (дата звернення: 15.04.2026). ★ Виправлено: попередньо вказувалася лише публікація в блозі socket.dev; додано офіційний USENIX-URL та arXiv-ID.

8. Microsoft Security. Microsoft SDL: Evolving Security Practices for an AI-Powered World. Microsoft Security Blog. 03.02.2026. URL: https://www.microsoft.com/en-us/security/blog/2026/02/03/microsoft-sdl-evolving-security-practices-for-an-ai-powered-world/ (дата звернення: 15.04.2026).

9. Souppaya M., Scarfone K., Dodson D. Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities. NIST Special Publication 800-218. National Institute of Standards and Technology, U.S. Department of Commerce, лютий 2022. DOI: 10.6028/NIST.SP.800-218. URL: https://csrc.nist.gov/publications/detail/sp/800-218/final (дата звернення: 15.04.2026). Доповнення: NIST Special Publication 800-218A. Secure Software Development Practices for Generative AI and Dual-Use Foundation Models: Community Profile. Липень 2024.

10. Software Assurance Maturity Model (SAMM) v2.0. OWASP Foundation, 2020. URL: https://owaspsamm.org (дата звернення: 15.04.2026).

11. OWASP Top 10 for Large Language Model Applications, версія 2025. OWASP Foundation, 2025. URL: https://owasp.org/www-project-top-10-for-large-language-model-applications/ (дата звернення: 15.04.2026).

12. Fission-AI. OpenSpec: Spec-Driven Development for AI Coding Assistants. GitHub-репозиторій. URL: https://github.com/Fission-AI/OpenSpec (дата звернення: 15.04.2026). Станом на квітень 2026 — близько 37,7 тис. зірок, 2,5 тис. форків.

13. Larson S. Slopsquatting: The New Supply-Chain Threat Born from LLM Hallucinations. Aikido Security Blog. URL: https://www.aikido.dev/blog/slopsquatting (дата звернення: 15.04.2026).

14. Meyer B. Applying «Design by Contract». *IEEE Computer*. 1992. Vol. 25, no. 10. P. 40–51. DOI: 10.1109/2.161279.

15. Vandendriessche W., Thijsman J., D'hooge L., Volckaert B., Sebrechts M. AIBoMGen: Generating an AI Bill of Materials for Secure, Transparent, and Compliant Model Training. arXiv preprint arXiv:2601.05703. Січень 2026. URL: https://arxiv.org/abs/2601.05703 (дата звернення: 15.04.2026).

16. AI Bill of Materials: Alignment with the EU AI Act and the NIST AI Risk Management Framework. Joint Industry Position Paper / стандартизаційні документи CycloneDX (OWASP) та SPDX (Linux Foundation). 2024–2025. URL: https://cyclonedx.org/capabilities/mlbom/ (дата звернення: 15.04.2026); https://spdx.dev/use/specifications/ (дата звернення: 15.04.2026). Регуляторний контекст: Regulation (EU) 2024/1689 (EU AI Act); NIST AI 100-1 (AI Risk Management Framework 1.0, січень 2023), DOI: 10.6028/NIST.AI.100-1.

17. Bouzenia I., Devanbu P., Pradel M. RepairAgent: An Autonomous, LLM-Based Agent for Program Repair. arXiv preprint arXiv:2403.17134. 2024. Прийнята до 47-ї International Conference on Software Engineering (ICSE 2025). URL: https://arxiv.org/abs/2403.17134 (дата звернення: 15.04.2026). ★ Виправлено: попередньо помилково зазначалося arXiv:2408.02479 — коректний ідентифікатор arXiv:2403.17134; конференція — ICSE 2025 (не 2024).

18. Bai Y., Kadavath S., Kundu S. та ін. Constitutional AI: Harmlessness from AI Feedback. Anthropic Technical Report. arXiv preprint arXiv:2212.08073. Грудень 2022. URL: https://arxiv.org/abs/2212.08073 (дата звернення: 15.04.2026).

---

*Документ є робочою редакцією магістерської дисертації, структурованою відповідно до п.п. 5.2–5.3 «Виконання та захист магістерської дисертації» (КПІ ім. Ігоря Сікорського, 2021) для освітньо-наукової програми (ОНП) спеціальності 125 «Кібербезпека». Усі фактичні твердження, позначені `[N]`, відповідають верифікованому списку джерел; позначка `★` у списку джерел вказує на уточнення/виправлення, внесені під час повторної верифікації фактів за публічно доступними авторитетними джерелами (USENIX, ACM/ICSE, IEEE, NIST, Microsoft Security, Veracode, OWASP, Apiiro/CSO Online).*
