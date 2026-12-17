# Remediation record: M1 стенд и TRR #1

**Версия:** 0.2-draft  
**Дата:** 2026-12-17  
**Связи:** PR #10, issue #1, DAL-M1-TRR-001  
**Статус:** программный и процедурный пакет готов к review; аппаратный dry-run, квалификация базы и TRR не выполнены.

## 1. Приоритет и граница решения

Issue #1 выбрано как следующее интеграционное препятствие: без воспроизводимого dry-run, независимой базы и однозначного TRR нельзя безопасно получить M1-результаты по дорожкам A/B.

Issues #2 и #3 содержат внешние блокеры: `workflow` scope и ответы заказчика/доступная измерительная база. Они не подменяются проектными допущениями. Настоящий пакет закрывает только выполнимую без аппаратуры часть #1 и не объявляет TRR авторизованным.

## 2. Закрываемые методические пробелы

| Пробел | Решение | Доказательство | Оставшееся доказательство |
|---|---|---|---|
| Нет единого raw transport contract | `raw-packet-v0.1.json`, canonical JSON, sequence/timestamp, полные версии, CRC-32 и SHA-256 | Schema, raw example, `verify_stream` | Адаптеры реальных A/B и аппаратные captures |
| Потери/дубли/reorder/config faults могли остаться текстовыми требованиями | 10 synthetic cases; archive сохраняет отклонённые пакеты; любой fault запрещает release | `dry_run_catalogue`, mutation tests | VC-DATA-001/VC-CFG-001 на физическом интерфейсе |
| Calibration/check freeze не был машинным | DOE manifest с ролями, n, порядком, acceptance/invalidity, analysis script и freeze hash | `m1-doe-freeze-v0.1.json`, synthetic fixture | APPROVED EXP manifest до серии |
| Check мог незаметно повлиять на модель | Role/DOE/config/stage проверки каждой записи; запрет fitting; контроль повторов и control returns | `analyze_m1_range`, mutation tests | Независимый review реальных raw и обработки |
| M1 исследование могло стать скрытым SYS-002 PASS | Результат жёстко `research_only`, `NOT_EVALUATED`, `sys_002_assessed=false` | Research-only output и tests | Формальная EXP-M2-001 в M2 |
| TRR зависел от ручной декларации | G1 evidence matrix, result register, обязательные procedures, 4 approvals и computed decision | `trr-gate-record-v0.1.json`, `evaluate_trr` | Реальные результаты и подписи уполномоченных лиц |
| JSON evidence мог расходиться с DOORS CSV | VC/EXP status и result_id перекрёстно проверяются с `verification_cases.csv` | `result_register_errors` и mutation test | Пробный DOORS import и независимый QA review |
| Synthetic fixture мог быть выдан за EXP | SIM class и synthetic IDs/test URI/SIM reviewer/approval/baseline запрещены в operational TRR | Negative tests и validator | Контроль реальных source identities при TRR |
| Критерии остановки были разрозненными | Немедленный inhibit, invalidity серии, NC, повторная квалификация и отдельный reset | DAL-M1-TRR-001 §9 | Drill и Safety Lead approval |

## 3. Обязательные TRR-контуры

1. **G1-01:** M0-SRR и baseline commit.
2. **G1-02:** VC-SAF-001, VC-SAF-003 и VC-SAF-004 — все, а не одна выбранная процедура.
3. **G1-03:** фактический источник, AEL и независимые измерения.
4. **G1-04:** аппаратная truth table; HIL может дополнять, но не заменять физический результат.
5. **G1-05:** VC-SAF-001 и VC-DIAG-001 для unknown/invalid/stale.
6. **G1-06:** VC-DATA-001 и VC-CFG-001, включая восстановление результата.
7. **G1-07:** EXP-M1-001 с действующей независимой базой и `U_ref`.
8. **G1-08:** утверждённый TRR package, DOE/setup/acceptance/invalidity.
9. **G1-09:** принятые residual decisions/risks; High и незакрытые риски блокируют.
10. **G1-10:** зона, персонал, E-stop, drill и повторная авторизация.

Safety Lead, Metrology, V&V и Operator должны быть разными лицами в machine record. Специальные gate evidence IDs не создают новых системных требований и не меняют существующие VC/EXP IDs.

## 4. Выполненные проверки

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

Ожидаемые и фактически воспроизведённые результаты пакета:

- 10/10 synthetic raw/transport cases классифицируются; все не-clean faults запрещают release;
- 12 calibration distances, 10 check distances и 4 control returns проходят synthetic holdout-анализ;
- 16 JSON Schemas и 11 examples проходят schema validation;
- 38 новых M1 baseline/mutation tests; всего 96 tests в репозитории;
- synthetic полный TRR имеет валидный логический путь, но operational TRR отклоняет его synthetic markers;
- текущий record согласован с `TRR_NOT_READY` и `laser_permit=false`;
- текущие зависимости: 12 консервативно safety-critical M1-TRR TBD, 19 Pending residual decisions и 18 рисков без принятого residual решения.

Эти результаты являются software self-tests. Они не являются EXP, HIL, подтверждённой точностью, аппаратной безопасностью или CI status check.

## 5. Оставшиеся блокеры issue #1

1. M0_PASS и ответы заказчика #3, включая допуски, поверхности и измерительную базу.
2. Идентифицированная аппаратура A/B, component gate record и независимый interlock.
3. Аппаратные VC-DATA-001/VC-CFG-001 и VC-SAF-001/003/004 с raw и result IDs.
4. Действующий эталон, сертификат, `U_ref`, EXP-M1-001 и metrology review.
5. APPROVED EXP DOE/setup/analysis freezes и реальные A/B runs.
6. AEL, контролируемая зона, компетенции, drill, residual decisions и Safety Lead.
7. Независимый review пакета и авторизованный TRR; затем пилот и EXP-M1-002…007.
8. GitHub Actions после `workflow` scope #2; ручной PASS не выдаётся за CI.

## 6. Решение по issue

Issue #1 остаётся открытым. Пакет устраняет программные и методические пробелы подготовки, но критерий закрытия требует авторизованный TRR, пригодную базу и восстановление фактических результатов из raw и конфигурации.

**Текущее состояние: `M0_NOT_READY`; `TRR_NOT_READY`; `LASER_PERMIT=0`.**
