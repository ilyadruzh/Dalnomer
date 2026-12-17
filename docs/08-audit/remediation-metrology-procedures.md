# Remediation record: Metrology #4 и Procedures #8

**Версия:** 0.6-draft  
**Дата:** 2026-12-17  
**Связи:** PR #10, issues #4 и #8  
**Статус:** документация, модель и логические тесты готовы к review; экспериментальные и HIL результаты отсутствуют.

## 1. Issue #4 — Metrology

| Finding | Решение | Машинное/документальное доказательство | Оставшееся доказательство |
|---|---|---|---|
| AUD-C-008 — скаляр вместо XYZ | `Σ_p=JΣ_qJᵀ+Σ_model`; `u_i=√Σ_p[i,i]`; `U_i=k_i·u_i`; скалярный пример явно запрещён для приёмки SYS-004 | `measurement-uncertainty-plan.md`, `initial-error-budget.md`, VC-SCAN-003 | Независимый metrology review и измеренная модель |
| AUD-C-009 — нет decision rule | Замороженные `PASS/FAIL/INDETERMINATE` для bias, RMS и d_max; `u_ref`, `u_cal`, ковариации и guard band | DAL-MU-001, SYS-002/026/027/028, EXP-M2-001, VC-REG-001 | Утверждённые числовые TBD/TBC и фактический holdout |
| AUD-M-010 — allocations и двойной учёт | 28 allocations с моделями, units, owners, requirements, cases, targets и evidence status | `engineering_allocations.csv`, `engineering-allocations.md` | Измеренные/residual значения и ковариации |
| AUD-M-011 — оптическая модель | Дальняя асимптотика `w≈θR`; моностатические допущения; PIN/APD; average/peak | DAL-MU-001 §7 и DAL-BUDGET-001 §7 | Параметры фактической оптики и AFE |

## 2. Issue #8 — Procedures A/B

| Finding | Решение | Доказательство | Оставшееся доказательство |
|---|---|---|---|
| Разделение A и B | EXP-A-M1-001/002, EXP-A-M2-001; EXP-B-M1-001/002/003, EXP-B-M2-001, EXP-B-HIL-001 | `track-a-cots.md`, `track-b-phase.md`; 35 cases, 114 links | Реальные A и B configurations и отдельные результаты |
| Wrap и coarse/fine | 126 boundary cases для 100 МГц, 9 для 10 МГц, synthetic coarse errors; правильный unwrap или RANGE_AMBIGUITY | DAL-PROC-B-001 §4, FI-004/005 | HIL/оптические результаты и независимая истина целого цикла |
| Cyclic error | 256 фазовых шагов по 2π, гармоники 1…4, каждый четвёртый holdout | DAL-PROC-B-001 §3 | Измеренный phase/delay sweep и остаток |
| Jitter | 5/10/100 МГц TBC, два clock configs, phase-noise/time-interval и Allan deviation | DAL-PROC-B-001 §2 | Фактические clock measurements |
| ADC/TDC INL | Code-density ramp/sine и 32 delay points на цикл, явные DNL/INL для ramp | DAL-PROC-B-001 §5 | DNL/INL и вклад в `u_cal` |
| Fixed-point/HIL | Q-format range analysis, bit-exact model, min/max/overflow/underflow и CDC/transport faults | DAL-PROC-B-001 §6 и EXP-B-HIL-001 | RTL/HIL execution report |
| Settle | Одновременные окна `\|Δθ\|` и `\|ω\|` плюс спектр при необходимости | SYS-006 и VC-SCAN-001 | Измеренная динамика осей |
| DOE и independent truth | Exact calibration/check distances, raw fields, ROC truth, freeze order | DAL-DOE-001 | Утверждённые фактические условия и instruments |
| Fault catalogue | 30 инъекций с independent truth; «100%» только для каталога и действительных runs | DAL-FI-001 и CSV | Аппаратные fault-injection отчёты |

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

Результаты на рабочей ветке:

- 13 STK, 44 SYS, 35 процедур, 18 рисков, 114 связей;
- 28 allocations и 30 инъекций с независимой истиной;
- 96 baseline/mutation tests: PASS;
- targeted checks: due-phase, building acceptance, semantic coverage, raw/safety paths, allocations, faults, A/B procedures, covariance и decision rules.

Проверки не подтверждают оптическую дальность, аппаратную реализацию, метрологическую точность или лазерную безопасность.

## 4. Оставшиеся блокеры

1. Независимый metrology review #4 и утверждение числовых TBD/TBC.
2. Исполнение процедур #8 на идентифицированной аппаратуре и получение result IDs.
3. #3 — ответы заказчика и измерительная база.
4. #6 — независимый PDR/data review, утверждение бюджетов и фактический component selection.
5. #9 — независимый DOORS/QA review, пробный DOORS Classic import и CI после предоставления workflow scope.
6. #2 — GitHub Actions после предоставления workflow scope.

**Текущее состояние: `M0_NOT_READY`; `TRR_NOT_READY`; `LASER_PERMIT=0`.**

## 5. Решение по issues

Issues #4 и #8 рекомендуется оставить открытыми до независимого review PR и явного принятия, что документационная часть удовлетворяет критериям. Аппаратные/метрологические результаты остаются отдельными обязательными доказательствами и не подменяются документацией.
