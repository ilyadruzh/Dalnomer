# Dalnomer

Проект наземного лазерного измерительного комплекса на FPGA для архитектурных обмеров зданий: сначала внутри помещений, затем — снаружи и на больших расстояниях.

## 1. Текущий статус

**Этап:** M0 — требования, ConOps, безопасность и измерительная база.  
**Версия базы:** 0.6.1-draft, 2026-12-17.  
**Статус:** `M0_NOT_READY`; `M1_ENTRY_AUTHORIZED=0`; `TRR_NOT_READY`; `LASER_PERMIT=0`. Оборудование не собрано, испытания не проводились, метрологические характеристики не подтверждены.

Предлагаемая цель первого прототипа — участок помещения на дальности до 100 м (`PROPOSED`, не подтверждённая характеристика) с проверкой ошибки на независимых контрольных точках. Диапазон 1–20 м сохраняется только как исследовательский поддиапазон текущих процедур. Числовые цели являются предметом анализа осуществимости, а не заявленными параметрами изделия.

## 2. Предварительная стратегия

1. **Дорожка A — системный стенд M1:** готовый калиброванный дальномерный модуль для отработки синхронизации, механики, формата данных, калибровки и регистрации.
2. **Дорожка B — исследовательский тракт:** одноточечный многочастотный фазовый дальномер с обработкой на FPGA для внутреннего варианта.
3. **Дорожка C — после подтверждённого бюджета:** импульсный времяпролётный тракт для дальних наружных измерений.

Дорожки не должны смешивать результаты: характеристики готового модуля не засчитываются как характеристики собственного FPGA-тракта.

## 3. Классы свидетельств

| Метка | Значение |
|---|---|
| `REQ` | требование |
| `ASSUME` | проектное допущение или предлагаемая цель |
| `CALC` | аналитический расчёт с указанными допущениями |
| `SIM` | результат моделирования |
| `EXP` | результат эксперимента со ссылкой на исходные данные |
| `CONF` | подтверждённая характеристика с областью применимости |

Неизвестные значения обозначаются `TBD`; предварительные значения, требующие подтверждения, — `TBC`.

## 4. Структура репозитория

- [`docs/00-governance/`](docs/00-governance/) — Charter, допущения, вопросы, стандарты, [`m0-input-decisions-and-srr.md`](docs/00-governance/m0-input-decisions-and-srr.md), [`customer-decision-log.md`](docs/00-governance/customer-decision-log.md), [`control-gates.md`](docs/00-governance/control-gates.md), [`pdr-and-component-selection.md`](docs/00-governance/pdr-and-component-selection.md) и [`glossary.md`](docs/00-governance/glossary.md).
- [`docs/01-conops/conops.md`](docs/01-conops/conops.md) — концепция эксплуатации и сценарии.
- [`docs/02-architecture/`](docs/02-architecture/) — trade study, архитектура, ADR и [`coordinate-frames-and-transformations.md`](docs/02-architecture/coordinate-frames-and-transformations.md).
- [`docs/03-budgets/`](docs/03-budgets/) — бюджет ошибок, [`measurement-uncertainty-plan.md`](docs/03-budgets/measurement-uncertainty-plan.md) и [`engineering-allocations.md`](docs/03-budgets/engineering-allocations.md).
- [`docs/04-requirements/requirements-overview.md`](docs/04-requirements/requirements-overview.md) и [`semantic-coverage.md`](docs/04-requirements/semantic-coverage.md) — 13 потребностей, 44 системных требования и смысловое покрытие.
- [`docs/05-doors/doors-classic-model.md`](docs/05-doors/doors-classic-model.md) — модель IBM Rational DOORS Classic.
- [`docs/06-verification/`](docs/06-verification/) — M0–M1, DOE и independent truth, процедуры A/B, fault-injection catalogue, [`m1-trr-and-dry-run.md`](docs/06-verification/m1-trr-and-dry-run.md) и [`data-dictionary.md`](docs/06-verification/data-dictionary.md).
- [`docs/07-safety/`](docs/07-safety/) — опасности, риски, [`safety-concept-and-truth-table.md`](docs/07-safety/safety-concept-and-truth-table.md) и [`hazard-coverage.md`](docs/07-safety/hazard-coverage.md).
- [`docs/08-audit/`](docs/08-audit/) — независимый аудит, [`remediation-srr-safety.md`](docs/08-audit/remediation-srr-safety.md), [`remediation-metrology-procedures.md`](docs/08-audit/remediation-metrology-procedures.md), [`remediation-pdr-doors.md`](docs/08-audit/remediation-pdr-doors.md), [`remediation-m1-trr.md`](docs/08-audit/remediation-m1-trr.md) и [`remediation-m0-inputs.md`](docs/08-audit/remediation-m0-inputs.md).
- [`doors/csv/`](doors/csv/) — таблицы для подготовки импорта в DOORS; **база DOORS здесь не создана**.
- [`data/schemas/`](data/schemas/) — run/station/calibration/environment/reference/registration/point/timebase, raw packet, DOE freeze и TRR evidence схемы; synthetic примеры находятся в [`data/examples/`](data/examples/).
- [`data/safety/safety-truth-table.csv`](data/safety/safety-truth-table.csv) — 20 машинно проверяемых safety-векторов.
- [`data/trr/result-register.json`](data/trr/result-register.json) — фактические результаты для TRR; сейчас пуст.
- [`data/m0/question-decisions.json`](data/m0/question-decisions.json) и [`data/m0/evidence-register.json`](data/m0/evidence-register.json) — 20 UNANSWERED и 5 PROPOSED aspects с 5 evidence records; reviews PENDING.
- [`tools/validate_traceability.py`](tools/validate_traceability.py), [`validate_srr_safety.py`](tools/validate_srr_safety.py), [`validate_metrology_procedures.py`](tools/validate_metrology_procedures.py), [`validate_trade_study.py`](tools/validate_trade_study.py), [`validate_data_schemas.py`](tools/validate_data_schemas.py), [`validate_coordinate_model.py`](tools/validate_coordinate_model.py), [`validate_m0_inputs.py`](tools/validate_m0_inputs.py) и [`validate_m1_readiness.py`](tools/validate_m1_readiness.py) — структурные, M0/SRR, M1, Safety, metrology, trade и data/schema-проверки.

## 5. Проверка базы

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

Проверки подтверждают структурную целостность CSV и специально заданные инварианты SRR/Safety. Они не подтверждают смысловую полноту требований, осуществимость конструкции, аппаратную независимость запрета или точность измерений.

## 6. Правила разработки

1. Стабильные ID требований, рисков, интерфейсов и экспериментов не переиспользуются.
2. Изменение baselined-требования выполняется через Change Request, анализ влияния и CCB.
3. Калибровочные и независимые проверочные наборы данных разделяются до начала обработки.
4. Необработанные данные, условия измерений и версии конфигурации сохраняются.
5. Переход M0 → M1 и далее выполняется по критериям готовности, а не по календарю.
6. До закрытия критических вопросов лазерной безопасности излучение аппаратно заблокировано.
7. Новые направления сравниваются количественно; компоненты не выбираются до согласования входных бюджетов.

## 7. Следующая контрольная точка

SRR/M0: утвердить область применения, числовые цели, план независимой метрологической проверки и концепцию безопасности. Открытые вопросы собраны в [`open-questions.md`](docs/00-governance/open-questions.md). Текущие блокеры и правила решения определены в [`control-gates.md`](docs/00-governance/control-gates.md); документационные исправления #7/#5 не означают готовность к SRR или TRR.
