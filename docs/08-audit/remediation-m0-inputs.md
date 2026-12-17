# Remediation record: исходные решения M0/SRR #3

**Версия:** 0.2-draft  
**Дата:** 2026-12-17  
**Связи:** PR #10, issue #3, DAL-M0-INPUT-001  
**Статус:** получены 5 ответов `PROPOSED` с evidence hashes; независимые reviews и approvals отсутствуют.

## 1. Приоритет и граница

Issue #3 является следующим блокером после подготовки M1 evidence package: без утверждённых исходных данных нельзя получить M0_PASS, а без M0_PASS нельзя авторизовать TRR.

Заказчик, юрисдикция, допуски, приборы и независимые рецензенты не моделировались и не «назначались» проектной командой. Пакет устраняет только программные и методические пробелы управления исходными решениями.

## 2. Основные находки и решения

| Находка | Решение | Машинное доказательство | Оставшееся доказательство |
|---|---|---|---|
| Один Q объединял разные сроки | 25 аспектов у 18 вопросов: indoor/outdoor, M1/full envelope, M1/M5 reference | `m0-question-decisions-v0.1.json` | Принятие каждого применимого аспекта |
| M0-аспект мог быть перепутан с полным закрытием Q | M0 требует только относящиеся к M0 аспекты; родительский TBD закрывается после всех аспектов | `validate_question_model`, parent closure mutations | Change control после фактических ответов |
| `TBC/ASSUME` могло стать утверждением | Placeholder tokens запрещены в ACCEPTED; UNANSWERED/PROPOSED не считаются решением | Semantic validator и tests | Реальные значения и applicability |
| Комментарий мог заменить доказательство | Evidence ID, subject, source type, URI, SHA-256, owner и independent review | `m0-evidence-register-v0.1.json` | Реальные документы и hashes |
| Заявление заказчика могло заменить приборный сертификат | Source types ограничены по аспекту; Q-012/Q-017 требуют manufacturer/EXP/CONF | Source-type mutation test | Сертификаты, `U_ref`, пригодная база |
| Решение и источник могли иметь разные независимые статусы | APPROVED требуется и для решения, и для каждого evidence | Dual-review mutation tests | Действительные независимые рецензенты |
| G0 зависел от ручного статуса | Обязательные evidence и aspects для каждого G0, computed M0 decision | `m0-gate-record-v0.1.json`, `evaluate_m0` | Полный SRR package и baseline |
| Одно лицо могло занять все независимые роли | Customer, Systems, Requirements, Metrology, V&V и Safety — разные people IDs | Approval mutations | Назначение лиц и подписи |
| Synthetic record мог стать operational PASS | SIM source, test URI, SIM reviewer/approval/baseline запрещены | Operational negative tests | Проверка реальных identities на SRR |

## 3. M0-критические аспекты

Для G0-02 требуются Q-003-RANGE, Q-003-POINT и Q-003-BUILDING. Для G0-04 — Q-001-JURISDICTION, Q-002-INDOOR, Q-004-M1-SURFACES, Q-012-M1-REFERENCE и Q-017-M1-REFERENCE. G0-07 дополнительно требует Q-014-DOORS-PRODUCT, G0-10 — Q-013-TEAM.

M0 не требует преждевременного Q-002-OUTDOOR, Q-004-FULL-ENVELOPE или Q-017-M5-NETWORK. Эти аспекты остаются обязательными для своих последующих gates и не исчезают из TBD register.

## 4. Зарегистрированные ответы заказчика

Получены и зарегистрированы 5 ответов `PROPOSED` с evidence hashes и `PENDING` reviews:

- Q-001: Россия и Дубай, ОАЭ — требуется нормативная матрица двух юрисдикций;
- Q-002-INDOOR: 100 м — требуется новый trade/energy/time/safety и 100-метровой базы;
- Q-003-RANGE: 5 мм — требуется пересмотр `U_ref` и всего бюджета;
- Q-004-M1-SURFACES: кирпич, дерево/растительность, вода, стекло и заросли — требуется ограниченная классами DOE без обещания измеримости любой поверхности;
- Q-012-M1-REFERENCE: доступной базы нет; создаётся собственная с обязательной внешней калибровкой и квалификацией.

Первоисточник и impact analysis находятся в `../00-governance/customer-decision-log.md`. Ответы не переведены в `ACCEPTED`, родительские TBD не закрыты, M0 остаётся непройденным.

## 5. Выполненные проверки

```bash
python3 tools/validate_traceability.py
python3 tools/validate_srr_safety.py
python3 tools/validate_metrology_procedures.py
python3 tools/validate_trade_study.py
python3 tools/validate_data_schemas.py
python3 tools/validate_coordinate_model.py
python3 tools/validate_m0_inputs.py
python3 tools/validate_m1_readiness.py
python3 -m unittest discover -s tools/tests -p 'test_*.py'
```

Фактические результаты пакета:

- 18 вопросов и 25 независимо проверяемых аспектов;
- 16 JSON Schemas и 11 examples;
- 28 новых M0 baseline/mutation tests; всего 96 tests;
- 20 аспектов остаются UNANSWERED, 5 — PROPOSED с 5 evidence records; все reviews PENDING;
- полный synthetic M0 record проходит логику только в явно разрешённом self-test mode;
- operational-валидатор отклоняет synthetic evidence, source-type mismatch, отсутствие reviews, незакрытые аспекты и approvals;
- текущий record согласован с `M0_NOT_READY` и `m1_entry_authorized=false`; вычислено 19 blockers.

Это software self-tests и текущий status validation, а не ответы заказчика, независимый SRR, CI или подтверждённые характеристики.

## 6. Оставшиеся блокеры #3

1. Ответы по M0-аспектам и фактические документы с hashes.
2. Независимые reviews каждого решения и каждого источника.
3. Доступная M1 база, сертификаты, `U_ref` и геометрическая основа.
4. Назначенные CCB, Safety Lead и шесть раздельных SRR approvals.
5. Пробный DOORS import после Q-014.
6. Impact analysis и изменение требований/бюджетов/DOE после ответов.
7. GitHub Actions после `workflow` scope #2.

## 7. Решение по issue

Issue #3 остаётся открытым. Наличие схемы и валидатора не закрывает ни один Q/TBD. Закрытие возможно только после фактических решений и независимых доказательств, либо после явно зарегистрированных блокирующих TBD с сохранением `M0_NOT_READY`.

**Текущее состояние: `M0_NOT_READY`; `M1_ENTRY_AUTHORIZED=0`; `TRR_NOT_READY`; `LASER_PERMIT=0`.**
