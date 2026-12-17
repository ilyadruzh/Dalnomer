# Remediation record: приоритетные issues #7 и #5

**Версия:** 0.4-draft  
**Дата:** 2026-12-17  
**Исходный аудит:** `2026-12-17-initial-baseline-audit.md`  
**Статус:** документационные исправления подготовлены; независимый review и аппаратная верификация не выполнены.

## 1. Принцип закрытия

Issues #7 и #5 не должны закрываться только из-за появления новых файлов. Для закрытия требуется review PR, успешные структурные/логические проверки и явное понимание оставшихся внешних блокеров. Safety-испытания и residual decisions остаются отдельными доказательствами.

## 2. Issue #7 — SRR

| Finding | Исправление | Доказательство | Состояние |
|---|---|---|---|
| AUD-C-001 — нет критерия здания | Добавлены SYS-026/027/028; VC-REG-001 принимает RMS 20 мм, max 50 мм и `U_reg(k=2)` на замороженных check points | `system_requirements.csv`, `verification_cases.csv`, `semantic-coverage.md` | Design ready for review; значения TBC и эксперимент не выполнен |
| AUD-C-002 — неполное покрытие STK | Добавлены SYS-029…044 и STK-013; покрыты FOV, шаг, время, полнота, транспортировка, периодический контроль, электробезопасность, ЭМС и нелазерные риски | 13 STK / 44 SYS; матрица покрытия | Design ready for review; числовые TBD остаются |
| AUD-C-003 — неоднозначные gates | Введены G0/G1, запрет Failed/Blocked/Planned и safety waiver, due-phase правило | `control-gates.md`, обновленный M0–M1 plan | Design ready for review; текущее решение M0_NOT_READY |
| Фазы SYS-002/VC-SAF/CFG/SCAN | M1-исследования отделены от M2-приёмки; motion M3, CFG и SCAN разделены по фазам | 35 процедур; due-phase validator | Проверено структурно |

## 3. Issue #5 — Safety/TRR

| Finding | Исправление | Доказательство | Состояние |
|---|---|---|---|
| AUD-C-004 — «снимает inhibit» | Заменено на активацию `LASER_INHIBIT` и снятие `LASER_POWER_ENABLE`; добавлен сигнальный словарь | `system-architecture.md`, `safety-concept-and-truth-table.md` | Проверено текстом и Mermaid render |
| AUD-C-005 — универсальный SERVICE permit | NORMAL и SERVICE разделены; неизвестный режим/permit запрещён; SERVICE не расширяет AEL | 20 STT-векторов и mutation test | Логика проверена; аппаратура не проверена |
| AUD-C-006 — неполные опасности | Все HAZ-001…008 связаны с требованиями и процедурами; residual policy явно оставляет Pending как блокер | 8 hazards / 19 hazard links | Покрытие есть; residual decisions не выполнены |
| AUD-C-007 — нет raw/safety paths | Добавлены raw packetizer/store, raw reference, независимые `LASER_INHIBIT` и `MOTION_DISABLE` | Функциональная и контекстная диаграммы | Mermaid проверен; VC-DATA и fault injection впереди |

## 4. Новые проверки

```bash
python3 tools/validate_traceability.py
python3 tools/validate_srr_safety.py
python3 tools/validate_metrology_procedures.py
python3 tools/validate_data_schemas.py
python3 tools/validate_coordinate_model.py
python3 tools/validate_m0_inputs.py
python3 tools/validate_m1_readiness.py
python3 -m unittest discover -s tools/tests -p 'test_*.py'
```

Проверяются:

- структурные ID и двусторонние связи;
- due-phase покрытие каждого требования;
- RMS/max/`U_reg` в требованиях и VC-REG-001;
- семантические дети ключевых STK;
- все HAZ-001…008 и существование их требований/процедур;
- 20 truth-table векторов;
- запрет небезопасной формулировки и универсального `SERVICE_AUTHORIZED`;
- наличие raw-to-archive и независимых safety-выходов;
- M0 aspect/source/review/parent-TBD/gate/approval mutations и вычисляемый M0_NOT_READY;
- M1 sequence/CRC/SHA-256/config faults и запрет TRR без обязательных результатов, approvals и закрытых safety-зависимостей;
- отклонение намеренно повреждённых truth vector, hazard link, phase, threshold и semantic child;
- allocations и fault injection с независимой истиной, method-specific процедуры и decision rules (см. `remediation-metrology-procedures.md`).

Эти проверки не заменяют смысловой SRR, DOORS import, HIL, аппаратные fault injection и метрологическую приёмку.

## 5. Оставшиеся блокеры

1. **#1:** подготовлен M1 evidence package; аппаратный dry-run, квалификация базы, действительные результаты и TRR остаются открытыми.
2. **#3:** подготовлены машинные aspect decisions, evidence и M0 gate logic; фактические ответы заказчика, источники, reviews и измерительная база остаются открытыми.
3. **#4:** подготовлены measurand, ковариации, decision rules, allocations и оптические модели; требуется независимый metrology review.
4. **#6:** подготовлены trade study, coordinate model и data architecture; требуются независимый PDR/data review и фактический component selection.
5. **#8:** подготовлены method-specific процедуры A/B и fault-injection catalogue; требуются TRR и фактические результаты.
6. **#9:** подготовлены TBD register и DOORS/QA validators; требуются пробный import и независимый review.
7. **#2:** GitHub Actions после предоставления workflow scope.
8. Назначение независимых рецензентов, CCB и Safety Lead.

Следовательно, после данного remediation остаются `M0_NOT_READY`, `TRR_NOT_READY`, `LASER_PERMIT=0`.

## 6. Предлагаемое решение по issues

- PR может быть принят как **завершение документационной части remediation #7/#5 после review**.
- Сами issues #7/#5 рекомендуется оставить открытыми до подтверждения критериев их закрытия и явной регистрации оставшихся зависимостей.
- Любое закрытие должно ссылаться на этот record и не содержать утверждения о пройденных аппаратных или метрологических испытаниях.
