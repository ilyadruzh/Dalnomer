# Журнал изменений

Проект использует стабильные идентификаторы и семантическое версионирование документной базы до появления первой утверждённой базовой линии.

## 0.6.1-draft — 2026-12-17

### Зарегистрированы ответы заказчика по issue #3

- Q-001: Россия и Дубай, ОАЭ; Q-002-INDOOR: 100 м; Q-003-RANGE: 5 мм; Q-004-M1-SURFACES: кирпич, дерево/растительность, вода, стекло и заросли; Q-012-M1-REFERENCE: доступной базы нет, создаётся собственная.
- Все ответы имеют статус `PROPOSED` и `PENDING` independent review, а не `ACCEPTED`. Добавлены 5 evidence records с исходными URI и SHA-256.
- SYS-001 и критерии экспериментов обновлены до цели 100 м `PROPOSED`; диапазон 1–20 м и 126+9 wrap cases сохранены только как исследовательское подмножество, полная матрица 100 м не утверждена.
- `customer-decision-log.md`: impact analysis двух юрисдикций, 100 м, 5 мм, классов поверхностей и собственной независимой базы.
- Требуются новый trade/energy/safety analysis для 100 м, пересмотр `U_ref` для 5 мм, ограниченная классами DOE поверхностей и внешняя квалификация собственной базы.
- Добавлен тест, запрещающий принять PROPOSED за M0_PASS; всего 96 tests.

### Состояние

20 аспектов UNANSWERED и 5 PROPOSED, 5 evidence records с PENDING reviews и 19 blockers. `M0_NOT_READY`, `M1_ENTRY_AUTHORIZED=0`, `TRR_NOT_READY`, `LASER_PERMIT=0`. Issue #3 остаётся открытым.

## 0.6.0-draft — 2026-12-17

### Добавлено по issue #3

- `m0-input-decisions-and-srr.md`: правила исходных решений, доказательств, impact analysis и вычисляемого M0/SRR gate.
- 18 вопросов разделены на 25 аспектов: indoor/outdoor, M1/full envelope, M1/M5 reference и другие самостоятельные сроки закрытия.
- `m0-question-decisions-v0.1.json`, `m0-evidence-register-v0.1.json` и `m0-gate-record-v0.1.json`: applicability, source types, dual independent reviews, parent TBD и шесть раздельных approvals.
- `tools/m0_inputs.py`, `validate_m0_inputs.py` и 27 новых baseline/mutation tests; всего 95 tests и 8 валидаторов.
- Запрет placeholders, SIM/synthetic evidence, закрытия родительского TBD с открытым аспектом и M0_PASS без полного G0 evidence.

### Состояние

Все 25 аспектов остаются UNANSWERED, evidence register пуст, вычислено 19 blockers. `M0_NOT_READY`, `M1_ENTRY_AUTHORIZED=0`, `TRR_NOT_READY`, `LASER_PERMIT=0`. Issue #3 остаётся открытым.

## 0.5.0-draft — 2026-12-17

### Добавлено по issue #1

- `m1-trr-and-dry-run.md`: исполняемый M1 evidence package для dry-run без лазера, квалификации EXP-M1-001, DOE freeze, TRR, остановки и повторного допуска.
- `raw-packet-v0.1.json`: canonical packet, sequence/timestamp, полная конфигурация, CRC-32 и SHA-256; 10 synthetic transport/config fault cases.
- `m1-doe-freeze-v0.1.json`: calibration/check/control роли, acceptance/invalidity, analysis script hash и research-only holdout-анализ без закрытия SYS-002.
- `trr-result-register-v0.1.json` и `trr-gate-record-v0.1.json`: обязательные процедуры G1-01…G1-10, независимые approvals, cross-check с verification cases и вычисляемый TRR.
- `tools/m1_evidence.py`, `validate_m1_readiness.py` и 38 новых baseline/mutation tests; всего 68 tests.
- Защита от synthetic evidence, неполного набора процедур, blocking issues, общего лица на независимых ролях, открытых safety TBD и residual risks.

### Состояние

Программные self-tests и процедуры готовы к review. Аппаратный dry-run, квалифицированная база, действительные result IDs, M0_PASS и TRR_PASS отсутствуют. `M0_NOT_READY`, `TRR_NOT_READY`, `LASER_PERMIT=0`. Issue #1 остаётся открытым.

## 0.4.0-draft — 2026-12-17

### Добавлено по issues #6 и #9

- Четыре сценария trade study и 9 one-way perturbations с фактическим пересчётом; разделены метод измерения и make/buy-стратегию.
- `coordinate-frames-and-transformations.md`: нотация `T_AB`, порядок `R_z(α)R_y(−β)`, encoder zero/sign, boresight, lever arm и station-to-world.
- M1-CSR перед закупкой и M2-PDR для полной архитектуры и выбора компонентов.
- Связанные схемы run/station/calibration/environment/reference/registration/point/timebase, 7 синтетических примеров и Data Dictionary/Glossary.
- Полный `tbd_register.csv`: 156 записей с owner, gate и closure evidence; полное покрытие всех TBD/TBC в CSV.
- Нормализованная DOORS-модель: `verification_ids`, `child_requirement_ids`, approval/implementation/execution statuses и расширенный словарь `type`.
- Полный `validate_traceability.py`, `validate_data_schemas.py`, `validate_coordinate_model.py`, `validate_trade_study.py` и 30 baseline/mutation tests.
- `remediation-pdr-doors.md` со статусом и оставшимися доказательствами.

### Состояние

Архитектура, схемы и проверки готовы к review. `M0_NOT_READY`, `TRR_NOT_READY`, `LASER_PERMIT=0`: независимые reviews, ответы заказчика, аппаратные и метрологические результаты отсутствуют. База DOORS не создана.

## 0.3.0-draft — 2026-12-17

### Добавлено по issues #4 и #8

- `measurement-uncertainty-plan.md`: покомпонентная ковариационная модель, `U_X/U_Y/U_Z`, `U_reg`, отдельные RMS/d_max и `Pass/Fail/Indeterminate`.
- 28 инженерных allocations с моделями, единицами, владельцами, требованиями и процедурами; правила исключения двойного учёта.
- EXP-A-M1-001/002, EXP-A-M2-001 и EXP-B-M1-001/002/003, EXP-B-M2-001, EXP-B-HIL-001: раздельные процедуры COTS и фазового тракта.
- 126 boundary cases для 100 МГц, 9 для 10 МГц, synthetic coarse unwrap, 256 фазовых шагов, 32 delay points, fixed-point и HIL.
- `ground-truth-and-data.md`: точные DOE levels, raw fields, ROC ground truth и freeze-порядок.
- 30 инъекций с независимой истиной; ограничение «100%» только для действительных каталожных runs.
- `validate_metrology_procedures.py` и пять дополнительных mutation tests; всего 11 тестов.
- Обновлённые оптическая и SNR-модели: дальняя асимптотика `w≈θR`, моностатические допущения, PIN/APD и average/peak.
- `remediation-metrology-procedures.md` со статусом и оставшимися доказательствами.

### Состояние

Документация, модель и логические тесты готовы к review. `M0_NOT_READY`, `TRR_NOT_READY`, `LASER_PERMIT=0`: числовые TBD/TBC, независимые reviews, аппаратные и метрологические результаты отсутствуют. Issues #4 и #8 не закрываются только из-за наличия документации.

## 0.2.0-draft — 2026-12-17

### Добавлено по приоритетным issues #7 и #5

- SYS-026…044 и STK-013: результат здания, FOV, шаг, время, полнота, транспортировка, обслуживание, электробезопасность, ЭМС и нелазерная безопасность.
- `control-gates.md`: однозначные M0/M1 правила, due-phase приёмка, запрет `Failed/Blocked/Planned` и safety waiver.
- Отдельные процедуры M1/M2/M3/M4, 27 verification cases и 96 связей без изменения существующих ID.
- `safety-concept-and-truth-table.md`, 20 машинно проверяемых векторов, раздельные NORMAL/SERVICE permit и fail-safe для unknown/stale.
- `hazards.csv`, `hazard_links.csv` и `hazard-coverage.md`: все HAZ-001…008, 19 связей.
- Явные raw-to-archive и независимые safety-пути в архитектуре; исправлена двусмысленная формулировка inhibit.
- Целевой валидатор `validate_srr_safety.py` и mutation tests для фаз, building thresholds, опасностей, семантического покрытия и truth table.
- `remediation-srr-safety.md` со статусом исправлений и оставшимися блокерами.

### Состояние

Документационная часть подготовлена к review. `M0_NOT_READY`, `TRR_NOT_READY`, `LASER_PERMIT=0`: ответы заказчика, #3/#4/#6/#8/#9, независимые review, residual decisions и аппаратные испытания не завершены.

## 0.1.0-draft — 2026-12-17

### Добавлено

- Project Charter, ConOps, реестр исходных допущений и критических вопросов.
- Предварительное сравнение триангуляционного, многочастотного фазового, импульсного времяпролётного методов и готового модуля.
- Общая архитектура, границы сменных модулей и ADR-001.
- Первичный бюджет ошибки дальности, углов, координат точки и регистрации.
- Начальные потребности заинтересованных сторон, системные требования и CSV-таблицы для DOORS Classic.
- План M0–M1, первые эксперименты, реестр рисков и опасностей.
- Схема записи точки и автоматическая проверка трассировки.

### Не подтверждено

- Выбор FPGA, ADC/TDC, лазера, фотоприёмника, оптики, энкодеров и приводов.
- Дальность, ошибка, неопределённость, скорость и класс лазерной безопасности.
- Результаты моделирования, HIL и экспериментов.

### Открытые вопросы

См. `docs/00-governance/open-questions.md`. Ни один статус `Draft` не следует интерпретировать как утверждение требования или результата.
