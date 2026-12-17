# Remediation record: PDR #6 и DOORS/QA #9

**Версия:** 0.7-draft  
**Дата:** 2026-12-17  
**Связи:** PR #10, issues #6 и #9  
**Статус:** архитектура, схемы и проверки готовы к review; аппаратные и метрологические результаты отсутствуют.

## 1. Issue #6 — PDR и data architecture

| Finding | Решение | Доказательство | Оставшееся доказательство |
|---|---|---|---|
| AUD-M-004 — субъективная trade matrix | Четыре сценария и 9 one-way perturbations с фактическим пересчётом; разделены метод и make/buy | `trade-study.md`, `trade_study_scenarios.csv`, `trade_study_sensitivity.csv` | Компонентные бюджеты и M1-данные |
| AUD-M-005 — неоднозначные СК | Нотация `T_AB`, `R_z(α)R_y(−β)`, encoder zero/sign, boresight, lever arm, station-to-world и примеры | `coordinate-frames-and-transformations.md`, `validate_coordinate_model.py` | Проверка на реальной механике и калибровка |
| AUD-M-007 — нет модели данных | 16 связанных схем, 11 примеров, Data Dictionary и Glossary; добавлены raw packet, DOE freeze и TRR evidence | `data/schemas`, `data/examples`, `data-dictionary.md`, `glossary.md` | Реальные run/station records и независимый review |
| AUD-M-012 — PDR и закупка | M1-CSR перед dev kit, M2-PDR для архитектуры, make/buy/rent/outsource и gate record | `pdr-and-component-selection.md` | Утверждение бюджетов и фактическая закупка |

## 2. Issue #9 — DOORS/QA

| Finding | Решение | Доказательство | Оставшееся доказательство |
|---|---|---|---|
| AUD-M-001 — TBD не управляются | 156 записей с owner, gate, closure evidence, status и полным покрытием всех CSV-вхождений | `tbd_register.csv` и validator | Закрытие значений по фактическим данным |
| AUD-M-002 — несовместимая модель | Расширенный словарь `type`; разделены `verification_ids` и `child_requirement_ids`; approval/implementation/execution разделены | `doors-classic-model.md`, нормализованные CSV | Импорт в пробную базу DOORS Classic |
| AUD-M-003 — ложные PASS | Полная проверка enums, phases, results, risks, TBD, schemas и 96 baseline/mutation tests | `validate_traceability.py`, `validate_data_schemas.py`, `validate_coordinate_model.py` | CI после workflow scope и независимый review |

## 3. Проверки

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

Текущие результаты:

- 13 STK, 44 SYS, 35 процедур, 18 рисков, 114 связей;
- 28 allocations и 30 инъекций;
- 156 TBD/TBC записей: 130 OPEN_TBD, 22 OPEN_TBC, 4 OPEN_MIXED;
- 96 baseline/mutation tests: пустые таблицы, неверный тип, Passed без результата, Deleted link, uncovered TBD, неверный риск-рейтинг и ранняя фаза отклоняются;
- JSON Schema meta-validation и `$ref`: 16 схем, 11 примеров;
- registration/check separation, quaternion normalization и coordinate rotation examples: PASS.

Проверки не подтверждают аппаратную реализацию, оптическую дальность, лазерную безопасность или метрологическую точность.

## 4. Оставшиеся блокеры

1. **#3:** ответы заказчика и доступная измерительная база.
2. Независимые PDR/DOORS/metrology reviews и назначение CCB/Safety Lead.
3. Фактические component selection, TRR и result IDs.
4. **#2:** GitHub Actions после предоставления workflow scope.

**Текущее состояние: `M0_NOT_READY`; `TRR_NOT_READY`; `LASER_PERMIT=0`.**

## 5. Решение по issues

Issues #6 и #9 рекомендуется оставить открытыми до независимого review PR и принятия, что документационная часть удовлетворяет критериям. Наличие схем и валидаторов не означает создание базы DOORS или прохождение PDR.
