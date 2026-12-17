# Модель IBM Rational DOORS Classic

**Версия:** 0.6-draft, 2026-12-17  
**Связи:** issue #9, AUD-M-001…M-003  
**Важно:** подготовлены спецификация и CSV для последующего переноса. База DOORS, формальные модули и baselines в IBM DOORS фактически не созданы.

## 1. Дерево формальных модулей

```text
00_Project_Governance
01_Stakeholder_Needs
02_ConOps_and_Use_Cases
03_System_Requirements
04_Subsystem_Requirements
05_Interface_Requirements
06_Safety_and_Hazard_Requirements
07_Calibration_and_Metrology
08_Verification_and_Validation
09_Test_Procedures
10_Test_Results
11_Risks_FMEA_and_Actions
12_Architecture_Decisions
13_Change_Requests_and_Nonconformities
```

`04_Subsystem_Requirements` разделяется на TX optics, RX optics, photodetector/AFE, ADC/TDC & timing, FPGA, mechanics/drives, encoders, power, thermal, embedded software, application software, calibration, safety и enclosure/operation.

## 2. Атрибуты объектов

| Атрибут | Назначение и правило |
|---|---|
| `id` | Стабильный внешний ID; не зависит от номера строки |
| `title` | Короткий уникальный заголовок |
| `text` | Атомарная формулировка «Система должна…» |
| `type` | Один из словаря ниже |
| `source` | Потребность, решение, стандарт, риск или расчёт |
| `rationale` | Зачем требование необходимо |
| `owner` | Роль, ответственная за содержание и закрытие |
| `priority` | Must / Should / Could; не заменять критичность безопасности |
| `phase` | M0…M8 — фаза обязательной приёмки |
| `approval_status` | Draft / Reviewed / Approved / Baselined / Rejected |
| `implementation_status` | Not started / In progress / Implemented |
| `verification_status` | Not started / Planned / Running / Passed / Failed / Blocked |
| `applicability` | Дорожка, дальность, поверхность и условия |
| `numeric_criterion` | Число с единицами или `TBD/TBC` |
| `verification_method` | Inspection / Analysis / Test / Demonstration; комбинация через `+` |
| `acceptance_criterion` | Заранее утверждаемое правило решения |
| `risks` | Связанные R-… с двусторонними ссылками |
| `parent_ids` | Потребности/родители, генерируются из links и не являются вторым источником |
| `child_requirement_ids` | Нижестоящие требования; не содержит verification cases |
| `verification_ids` | Процедуры, генерируются из links и не являются вторым источником |

`verification_cases.csv` использует `execution_status`: Planned / Running / Passed / Failed / Blocked. `result_id` обязателен для Passed/Failed; Planned с непустым `result_id` запрещён.

## 3. Словарь `type`

Разрешены:

- `Stakeholder`
- `System`
- `Subsystem`
- `Interface`
- `Safety`
- `Calibration`
- `Verification`
- `Configuration`
- `Data`
- `Data Quality`
- `Diagnostics`
- `Environmental`
- `Timing`

Новый тип добавляется только через change request и обновление словаря и валидатора.

## 4. Типы и направление ссылок

| Link type | Направление | Смысл |
|---|---|---|
| `satisfies` | System → Stakeholder Need | Покрытие потребности |
| `refines` | Subsystem → System | Декомпозиция без изменения смысла |
| `derives` | Requirement → Source Requirement | Производное ограничение с обоснованием |
| `allocates_to` | Requirement → Design Element | Распределение на элемент проекта |
| `verifies` | Verification Procedure → Requirement | Метод доказательства |
| `has_result` | Verification Procedure → Test Result | Конкретный запуск и конфигурация |
| `mitigates` | Requirement/Design/Action → Risk | Снижение риска; остаточный риск отдельно |
| `affects` | Change Request → Object | Анализ влияния |
| `nonconforms` | Nonconformity → Requirement/Result | Несоответствие и повторная проверка |

`requirement_links.csv` — **единственный источник связей**. `parent_ids` и `verification_ids` являются денормализованными views для импорта и должны совпадать с links. Их нельзя редактировать независимо.

Для модуля `10_Test_Results` кандидатом на последующий импорт является `data/trr/result-register.json`: `result_id`, `procedure_id`, status, evidence class, configuration/hash, raw hashes, report URI и independent review. Для VC/EXP машинный валидатор требует совпадения status и `result_id` с `verification_cases.csv`; связь `has_result` не создаётся из одного заявления в JSON. Сейчас register пуст. Это exchange model, а не созданный DOORS result module или baseline.

Для исходных решений M0 используются `data/m0/question-decisions.json` и `data/m0/evidence-register.json`. Аспекты решений связываются с Q/TBD, SYS и EXP/VC, а gate evidence — с G0. Двойные решения и независимые reviews источников отделяются от approval требований и verification results. Родительский TBD закрывается только после принятия всех аспектов; частичное M0-решение не удаляет более поздние TBD. Это подготовка import mapping, а не созданная DOORS база.

## 5. Статусная модель и baseline

1. `Draft`: редактируется, не доказывает согласование.
2. `Reviewed`: проведён смысловой и quality review.
3. `Approved`: владелец и уполномоченные роли согласовали.
4. `Baselined`: зафиксирована версия; прямое редактирование запрещено.
5. `Implemented`: есть идентифицированный элемент HDL/ПО/конструкции.
6. `Verified`: закрыты все применимые процедуры с действительными результатами.
7. `Rejected`: запись сохраняется для истории, ID не переиспользуется.

Approval, implementation и verification не смешиваются в один статус. `Approved` не означает работоспособность; `Implemented` не означает `Verified`.

Baseline содержит версии всех связанных модулей, links, процедур, рисков и архитектурных решений. Тестовый результат привязывается к baseline и конфигурации изделия.

## 6. Suspect links и изменения

- При изменении текста, критерия или области применимости suspect links не удаляются автоматически.
- Владелец изменения формирует список затронутых родителей, потомков, бюджетов, интерфейсов, рисков и процедур.
- Reviewer подтверждает каждую suspect link либо создаёт новую работу/Change Request.
- Изменение acceptance criterion требует повторного утверждения процедуры до испытания; результат старой процедуры не переносится молча.
- `link.status=Deleted` недопустим в активном наборе. Для истории используется `Retired`, а не удаление без анализа влияния.

## 7. CCB и полномочия

| Роль | Полномочие |
|---|---|
| Заказчик | Изменение целей, области и допустимой ошибки |
| Systems/Requirements | Полнота, декомпозиция, трассировка |
| Метролог | Модели, калибровка, неопределённость и приёмка измерений |
| Safety | Блокирующее veto по опасностям и включению излучения |
| V&V | Независимость процедур и достаточность доказательств |
| Configuration Manager | Baseline, версии, архив и целостность |

Кворум, конкретные лица и порядок разрешения разногласий — `TBD` до SRR.

## 8. TBD register

`tbd_register.csv` содержит для каждого открытого значения:

`tbd_id`, `parent_type`, `parent_id`, `field`, `value_or_status`, `owner`, `closure_gate`, `closure_evidence`, `status`, `created_at`, `closed_at`, `notes`.

Правила:

1. Каждое `TBD/TBC` в CSV имеет ровно одну запись по `(notes,parent_id,field)`.
2. `owner`, `closure_gate` и требуемое `closure_evidence` обязательны.
3. `OPEN_TBD`, `OPEN_TBC`, `OPEN_MIXED` не считаются значением `0` и не удаляются для формального покрытия.
4. `CLOSED` требует `closed_at` и фактического доказательства, а не просто текста «утверждено».
5. Gate определяется фазой: M0-SRR, M1-TRR, M2-PDR, M3-CDR, M4-QR, M5-VALIDATION, M6-OUTDOOR-TRR, M7-QR, M8-ACCEPTANCE.
6. Safety-critical TBD блокирует TRR и излучение независимо от других результатов.

Текущий реестр содержит 156 записей: 130 OPEN_TBD, 22 OPEN_TBC и 4 OPEN_MIXED. Это управленческая нагрузка M0, а не число требований.

## 9. Обязательные матрицы

1. STK → SYS покрытие.
2. SYS → Subsystem декомпозиция.
3. Requirement → Verification Procedure → Result.
4. Requirements without owner / acceptance / verification.
5. Orphans и непроверенные требования.
6. Открытые TBD/TBC по control gate.
7. Suspect links.
8. Hazard → Safety Requirement → Test.
9. Изменённые требования → затронутые процедуры и результаты.

## 10. CSV-конвенция

- UTF-8, запятая-разделитель, все поля заключены в двойные кавычки.
- Множественные ID разделяются `;`.
- `requirement_links.csv`: `source_id,target_id,link_type,suspect,status,comment`.
- Пустой результат не обозначается как Passed.
- Импорт выполняется после резервной копии DOORS и пробного проекта; mapping атрибутов и DXL/процедура импорта — `TBD` согласно установленной версии DOORS Classic.

## 11. Архив результатов

Каждый результат включает ID запуска, дату, исполнителя, установку, эталон и сертификат, конфигурацию, HDL/bitstream/ПО/калибровку, raw hashes, скрипт анализа, условия, отклонения, несоответствия и решение. Внешний архив и политика хеширования/резервного копирования — `TBD`.

## 12. Автоматические проверки

`tools/validate_traceability.py` проверяет:

- непустые наборы и уникальные ID/title;
- словарь `type`, approval/implementation/verification/execution statuses, methods и link statuses;
- STK/SYS/case/result links и due-phase покрытие;
- двусторонние риски и rating;
- полное TBD coverage;
- JSON Schema meta-validation, `$ref`, examples, registration/check separation и quaternion norm.

Успех проверки не заменяет смысловой SRR, DOORS import review, аппаратные fault injection или метрологическую приёмку.
