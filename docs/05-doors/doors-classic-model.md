# Модель IBM Rational DOORS Classic

**Версия:** 0.1-draft, 2026-12-17.  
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

## 2. Атрибуты объектов требований

| Атрибут | Назначение / правило |
|---|---|
| `id` | Стабильный внешний ID; не зависит от номера строки |
| `title` | Короткий уникальный заголовок |
| `text` | Атомарная формулировка «Система должна…» |
| `type` | Stakeholder / System / Subsystem / Interface / Safety / Calibration / Verification |
| `source` | Потребность, решение, стандарт, риск или расчёт |
| `rationale` | Зачем требование необходимо |
| `owner` | Роль, ответственная за содержание и закрытие |
| `priority` | Must / Should / Could; не заменять критичность безопасности |
| `phase` | M0…M8 |
| `status` | Draft / Reviewed / Approved / Baselined / Implemented / Verified / Rejected |
| `applicability` | Дорожка, дальность, поверхность и условия |
| `numeric_criterion` | Число с единицами или `TBD/TBC` |
| `verification_method` | Inspection / Analysis / Test / Demonstration; комбинация разделяется `+` |
| `acceptance_criterion` | Предварительно утверждаемое правило решения |
| `risks` | Связанные R-… |
| `parent_ids` / `child_ids` | Навигация; авторитетная связь также в links table |
| `verification_status` | Not started / Planned / Running / Passed / Failed / Blocked |

## 3. Типы и направление ссылок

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

В CSV текущей итерации используются `satisfies` и `verifies`. Направление не инвертируется между файлами.

## 4. Статусная модель и baseline

1. `Draft`: редактируется, не доказывает согласование.
2. `Reviewed`: проведён смысловой и quality review.
3. `Approved`: владелец и уполномоченные роли согласовали.
4. `Baselined`: зафиксирована версия; прямое редактирование запрещено.
5. `Implemented`: есть идентифицированный элемент HDL/ПО/конструкции.
6. `Verified`: закрыты все применимые процедуры с действительными результатами.
7. `Rejected`: запись сохраняется для истории, ID не переиспользуется.

Baseline содержит версии всех связанных модулей, links, процедур, рисков и архитектурных решений. Тестовый результат привязывается к baseline и конфигурации изделия.

## 5. Suspect links и изменения

- При изменении текста, критерия или области применимости DOORS suspect links не удаляются автоматически.
- Владелец изменения формирует список затронутых родителей, потомков, бюджетов, интерфейсов, рисков и процедур.
- Reviewer подтверждает каждую suspect link либо создаёт новую работу/Change Request.
- Изменение acceptance criterion требует повторного утверждения процедуры до испытания; результат старой процедуры не переносится молча.

## 6. CCB и полномочия

| Роль | Полномочие |
|---|---|
| Заказчик | Изменение целей, области и допустимой ошибки |
| Systems/Requirements | Полнота, декомпозиция, трассировка |
| Метролог | Модели, калибровка, неопределённость и приёмка измерений |
| Safety | Блокирующее veto по опасностям и включению излучения |
| V&V | Независимость процедур и достаточность доказательств |
| Configuration Manager | Baseline, версии, архив и целостность |

Кворум, конкретные лица и порядок разрешения разногласий — `TBD` до SRR.

## 7. Обязательные матрицы

1. STK → SYS покрытие.
2. SYS → Subsystem декомпозиция.
3. Requirement → Verification Procedure → Result.
4. Requirements without owner / acceptance / verification.
5. Orphans и непроверенные требования.
6. Открытые TBD/TBC по control gate.
7. Suspect links.
8. Hazard → Safety Requirement → Test.
9. Изменённые требования → затронутые процедуры и результаты.

## 8. CSV-конвенция

- UTF-8, запятая-разделитель, все текстовые поля заключены в двойные кавычки.
- Множественные ID разделяются `;`.
- `requirement_links.csv`: `source_id,target_id,link_type,suspect,status,comment`.
- Пустой результат не обозначается как Passed.
- Импорт выполняется после резервной копии DOORS и пробного проекта; mapping атрибутов и DXL/процедура импорта — `TBD` согласно установленной версии DOORS Classic.

## 9. Архив результатов

Каждый результат включает ID запуска, дату, исполнителя, установку, эталон и сертификат, конфигурацию, HDL/bitstream/ПО/калибровку, raw hashes, скрипт анализа, условия, отклонения, несоответствия и решение. Внешний архив и политика хеширования/резервного копирования — `TBD`.