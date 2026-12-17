# M1 dry-run, DOE freeze и TRR evidence package

**ID:** DAL-M1-TRR-001  
**Версия:** 0.1-draft, 2026-12-17  
**Связи:** issue #1; M1-01…M1-04; VC-DATA-001; VC-CFG-001; VC-SAF-001/003/004; EXP-M1-001/002  
**Статус:** программные self-tests подготовлены; аппаратный dry-run, квалификация базы, независимые reviews и TRR не выполнены.

## 1. Назначение и границы

Документ объединяет подготовку одноточечного стенда в четыре проверяемых контура:

1. raw/configuration integrity без излучения;
2. квалификацию независимой измерительной базы;
3. заранее замороженные calibration/check наборы и воспроизводимый анализ;
4. TRR, который вычисляется из действительных результатов, approvals и остаточных рисков.

Никакой файл или synthetic `PASS` в репозитории не является разрешением на излучение. Текущее состояние остаётся `M0_NOT_READY`, `TRR_NOT_READY`, `LASER_PERMIT=0`.

## 2. Классы свидетельств

| Обозначение | Допустимый смысл | Может авторизовать TRR |
|---|---|---|
| `SIM` | Детерминированный программный fixture или fault vector | Нет |
| `HIL` | Результат идентифицированного RTL/HIL-стенда | Только в предусмотренной gate-роли |
| `EXP` | Реальный запуск с raw, конфигурацией, условиями и отчётом | Да, после независимого review |
| `INSPECTION` | Протокол осмотра, SRR, package или risk review | Да, для соответствующего gate |
| `ANALYSIS` | Проверенный расчёт с входными данными и версией модели | Да, для соответствующего gate |

`RES-SIM-*`, `test://`, `SIM-*` в reviewer/configuration/approval identity и synthetic baseline commit запрещены в operational TRR даже при ошибочной записи `evidence_class=EXP`. Положительный synthetic TRR-вектор используется только для проверки того, что логика не блокирует действительно полный комплект.

## 3. M1-01 — raw/configuration dry-run без лазера

### 3.1. Минимальный raw packet

Схема: `data/schemas/raw-packet-v0.1.json`. Каждый пакет содержит:

- `packet_id`, `run_id`, `experiment_id`, `track`;
- `sequence`, начиная с нуля для каждого run, и `timestamp_ns`;
- полные `fpga_version`, `software_version`, `configuration_version`, `calibration_version`, `frame_conventions_version`;
- `config_hash` и `doe_freeze_hash`;
- исходный `payload`, а не производную XYZ-точку;
- `crc32` и `raw_hash`.

Проектная каноническая форма — UTF-8 JSON с сортированными ключами, без пробелов, `ensure_ascii=false`, запретом NaN/Infinity. Это явно определённый проектный формат, а не заявление поддержки RFC 8785/JCS.

```text
integrity_content = packet без полей crc32 и raw_hash
crc32   = CRC32(canonical_bytes(integrity_content)), 8 lowercase hex
raw_hash = SHA-256(canonical_bytes(integrity_content)), 64 lowercase hex
```

CRC проверяет транспортную целостность, SHA-256 — идентичность содержимого. Ни один из них не является цифровой подписью или доказательством происхождения. Происхождение обеспечивается контролируемым архивом, журналом доступа и configuration management.

### 3.2. Правила классификации

1. Все полученные пакеты сохраняются в archive report, включая повреждённые и отклонённые.
2. `accepted` относится только к отдельному пакету; `release_permitted=true` возможно лишь при отсутствии любых ошибок run.
3. Пропуск, дубль, переупорядочивание, неверный CRC/SHA-256, timestamp regression, смена run/config и неизвестное поле не исправляются молча.
4. Изменение любой версии конфигурации требует нового run identity. Нельзя переподписать пакет новым hash и продолжить старый run.
5. Timestamp проверяется в transport order; синхронизация часов и физический `timestamp_event` остаются отдельными требованиями timebase.
6. Raw archive хранит исходный пакет и причинные коды отклонения. Отклонённый пакет не превращается в валидную измерительную точку.

### 3.3. Машинный synthetic catalogue

| Case | Повреждение | Обязательная классификация |
|---|---|---|
| CLEAN | Корректная последовательность | Нет ошибок; release разрешён только для SIM self-test |
| PACKET_LOSS | Пропущенный sequence | `PACKET_LOSS` |
| DUPLICATE_SEQUENCE | Повторный sequence | `DUPLICATE_SEQUENCE` |
| OUT_OF_ORDER | Sequence пришёл позже следующего | `OUT_OF_ORDER` |
| CRC_CORRUPTION | Изменён CRC | `CRC_MISMATCH` |
| RAW_HASH_CORRUPTION | Изменён SHA-256 | `RAW_HASH_MISMATCH` |
| PAYLOAD_CORRUPTION | Payload изменён без пересчёта | `CRC_MISMATCH` и/или `RAW_HASH_MISMATCH` |
| CONFIG_DRIFT | Новая внутренне согласованная конфигурация в старом run | `CONFIG_MISMATCH` |
| TIMESTAMP_REGRESSION | Метка времени уменьшилась | `TIMESTAMP_REGRESSION` |
| UNKNOWN_FIELD | Неизвестное поле пакета | `SCHEMA_ERROR` |

Утверждение `10/10` относится только к этому synthetic catalogue. Оно не означает диагностический охват FPGA, COTS-модуля или реального стенда.

### 3.4. Аппаратная процедура, пока `Planned`

1. Зафиксировать setup, схему соединений, версии, configuration/DOE hashes и ID эквивалента нагрузки.
2. Физически отключить оптический источник либо заменить его идентифицированным эквивалентом нагрузки. Независимо подтвердить отсутствие оптического излучения; программного флага недостаточно.
3. Проверить power-on/reset: до отдельного разрешения фактический `LASER_POWER_ENABLE=0`, независимый `LASER_INHIBIT` активен.
4. Передать заранее сформированные clean и fault vectors через реальный интерфейс A или B отдельно.
5. Независимым измерительным каналом регистрировать физические permit/inhibit, sequence, timestamps и независимое время. Не использовать показания проверяемой FPGA как единственную истину.
6. Выполнить packet loss, duplicate, reorder, CRC, timestamp, config и communication faults по VC-DATA-001/VC-CFG-001 и применимым FI.
7. Снять питание и повторно включить стенд. Автоматического возобновления излучения, движения или старой команды быть не должно.
8. Сохранить все принятые и отклонённые пакеты, fault log, физические осциллограммы/измерения, config и отчёт в result register.
9. Повторно восстановить run из архива на отдельном рабочем месте и сравнить hashes и классификацию.

Приёмка выполняется по VC-DATA-001 и VC-CFG-001. Любая неучтённая потеря, ложная валидная запись, неизвестная конфигурация или невозможность восстановления делает результат недействительным. Численные временные пределы должны быть утверждены до испытания; здесь они не выдумываются.

## 4. M1-02 — независимый interlock без излучения

Аппаратный тест выполняется отдельно от synthetic raw catalogue и до TRR:

- источник заменён нагрузкой либо физически обесточен;
- независимый измеритель наблюдает энергетическую цепь, а не только логический сигнал FPGA;
- power-on, open/short interlock, watchdog, thermal/PSU/E-stop, NORMAL/SERVICE permit, unknown/invalid/stale и latch/reset проверяются по VC-SAF-001/003/004;
- для каждого вектора фиксируются независимая истина, фактическое состояние цепи, время перехода, остаточная энергия и необходимость отдельного reset;
- любой программный или FPGA-обход аппаратного запрета является safety nonconformity;
- motion-specific испытания выполняются повторно в M3 и не выдаются за выполненные в M1.

До идентифицированной схемы, измеренных физических выходов и действительных result IDs состояние G1-02…G1-05 остаётся непройденным.

## 5. M1-03 — квалификация независимой базы EXP-M1-001

### 5.1. Входные доказательства

Для EQ-001 и связанной базы фиксируются:

- производитель, модель, серийный номер, firmware и фактические настройки;
- сертификат, отображаемый результат, опорная точка, прослеживаемость и область применимости;
- `U_ref`, coverage factor `k`, распределение и условия сертификата;
- геометрия направляющей, мишени, температурные/оптические условия и независимые датчики;
- повторные установки, операторы, контрольные возвраты и дрейф;
- raw показания эталона, а не только итоговая таблица.

Сертификат должен быть действителен на дату измерения и применим к фактической величине, диапазону и опорной точке. Просроченный или неприменимый сертификат не компенсируется большим числом повторов.

### 5.2. Решение о пригодности

Проектный предпочтительный критерий из M0–M1 plan:

```text
TUR = half_width_EUT_tolerance / U_ref(k=2)
TUR >= 4
```

Если допуск EUT или `U_ref` не утверждены, TUR не вычисляется и `PASS` запрещён. Альтернатива TUR требует заранее утверждённого guard band и полного бюджета; решение остаётся `INDETERMINATE` либо испытание недействительно при недостаточной истине.

Отдельно оцениваются повторяемость базы, повторная установка, дрейф и температурный вклад. Их пределы и число серий утверждаются до подтверждающей серии. Результат EXP-M1-001 должен иметь `evidence_class=EXP`, raw hashes и независимый metrology review. Synthetic fixture не квалифицирует базу.

## 6. Замороженный DOE и holdout-анализ

### 6.1. Машинный manifest

`data/schemas/m1-doe-freeze-v0.1.json` фиксирует:

- calibration, check и control-return distances;
- диапазон, track, stage, минимальное число повторов и порядок;
- ссылку на randomization seed record;
- acceptance references, invalidity и outlier rules;
- analysis ID, URI и SHA-256 скрипта;
- запрет использования check для fitting;
- `freeze_hash` над canonical manifest без самого поля `freeze_hash`.

`FROZEN` означает неизменность содержимого, а не утверждение. Поставляемый `m1-doe-freeze-example.json` имеет `SIM` и `approval_status=DRAFT`, поэтому не разрешает эксперимент. Для `EXP` требуется `APPROVED`; для `CONFIRM` — `FROZEN` и не менее 30 повторов до precision/power review.

### 6.2. Контроль утечки check

1. Роль записи `CALIBRATION`, `CHECK` или `CONTROL` должна соответствовать заранее замороженной дальности.
2. `doe_freeze_hash`, `config_hash`, stage и evidence class проверяются для каждой записи.
3. Недостаток повторов, пропущенный control return, дубль `measurement_id` и смена конфигурации останавливают анализ.
4. Пилот не смешивается с подтверждающей серией.
5. Изменение manifest или analysis script требует нового freeze, а не пересчёта hash задним числом.

### 6.3. Разрешённый M1-результат

`analyze_m1_range` публикует на каждой check distance:

- `n_total`, `n_valid`, `n_invalid`, `valid_rate`;
- `bias_mm = mean(R_meas - R_ref)`;
- выборочное `s` с знаменателем `n-1`;
- `RMS = sqrt(mean(e_i^2))` и `max(abs(e_i))`;
- hash входных записей и ограничения анализа.

Невалидные записи не удаляются молча: они видны в `n_invalid` и `valid_rate`. Автоматические выбросы не удаляются. Результат всегда имеет:

```text
research_only = true
formal_decision = NOT_EVALUATED
sys_002_assessed = false
check_data_for_fitting = false
```

Формальная приёмка SYS-002 выполняется только в M2 по EXP-M2-001 с утверждённой калибровкой, `U_b` и guard-banded decision rule.

## 7. TRR result register и вычисление решения

### 7.1. Доказательная цепочка результата

`data/trr/result-register.json` использует `trr-result-register-v0.1.json`. Каждый результат содержит `result_id`, `procedure_id`, status, evidence class, configuration/hash, raw hashes, report URI и independent review.

Для VC/EXP дополнительно выполняется перекрёстная проверка с `verification_cases.csv`:

- процедура существует;
- статус совпадает;
- `result_id` совпадает.

`Passed` требует approved independent review и не может иметь `evidence_class=SIM`. `Planned` gate с result ID отклоняется.

### 7.2. Обязательный состав G1

| Gate | Обязательные procedure IDs в действительных результатах | Текущее состояние |
|---|---|---|
| G1-01 | `M0-SRR` | BLOCKED |
| G1-02 | `VC-SAF-001`, `VC-SAF-003`, `VC-SAF-004` | PLANNED |
| G1-03 | `VC-SAF-001` с AEL/фактическим источником | BLOCKED |
| G1-04 | `VC-SAF-001`; `EXP-B-HIL-001` может дополнять, но не заменять аппаратный результат | PLANNED |
| G1-05 | `VC-SAF-001`, `VC-DIAG-001` | PLANNED |
| G1-06 | `VC-DATA-001`, `VC-CFG-001` | PLANNED |
| G1-07 | `EXP-M1-001` | BLOCKED |
| G1-08 | `M1-TRR-PACKAGE` с утверждёнными DOE/setup/acceptance/invalidity | PLANNED |
| G1-09 | `M1-RESIDUAL-RISK-ACCEPTANCE` | BLOCKED |
| G1-10 | `M1-ZONE-AND-DRILL` | BLOCKED |

Специальные IDs `M0-SRR`, `M1-TRR-PACKAGE`, `M1-RESIDUAL-RISK-ACCEPTANCE` и `M1-ZONE-AND-DRILL` обозначают gate evidence types, а не новые системные требования и не подменяют verification cases.

Форма M0-SRR evidence и вычисления `M0_PASS` определены в [`../00-governance/m0-input-decisions-and-srr.md`](../00-governance/m0-input-decisions-and-srr.md). G1-01 принимает только действительный M0 baseline и не заменяется M1 evidence package.

### 7.3. Независимые условия PASS

`computed_decision=PASS` возможен только при одновременном выполнении:

1. все G1-01…G1-10 имеют `PASS` и полный обязательный набор процедур;
2. каждый результат Passed, не SIM, имеет raw/config/report и approved independent review;
3. `M0_PASS` и реальный baseline commit существуют;
4. отсутствуют blocking issues и open safety-critical TBD;
5. residual decisions приняты, residual risks формально Accepted/Closed и не High;
6. Safety Lead, Metrology, V&V и Operator дали `APPROVE`; одно лицо не занимает несколько независимых ролей;
7. вычисленное решение совпадает с `overall_decision` и `laser_permit`.

До явного criticality review консервативно safety-critical считаются M1-TRR TBD требований, связанных с hazard либо с риском начальной severity ≥4. На дату версии таких открытых записей 12; также 19 residual decisions Pending и 18 рисков без принятого остаточного решения. Эти числа являются диагностикой текущего реестра, а не новыми требованиями.

`laser_permit` в JSON — поле gate record, а не физический выход. Даже при TRR_PASS фактическое излучение требует исправной независимой safety-цепи, действительного задания и выполнения truth table.

## 8. Текущий TRR record

`data/examples/trr-gate-record-example.json` отражает текущий статус, а не synthetic PASS:

- `baseline_commit=null`, поскольку утверждённая baseline отсутствует;
- `m0_gate=NOT_READY`;
- все обязательные результаты и approvals пусты;
- `overall_decision=NOT_READY`;
- `laser_permit=false`;
- открыты ISSUE-1, ISSUE-2 и ISSUE-3.

После появления реальных результатов current record следует перенести в versioned gate evidence storage с baseline commit. Изменение статуса без результата будет отклонено валидатором.

## 9. Критерии остановки и повторного допуска

### 9.1. Немедленный аппаратный запрет

Активировать независимый `LASER_INHIBIT`, снять power enable и остановить серию при:

- открытии ограждения, входе человека в контролируемую зону или потере контроля зоны;
- E-stop, interlock/watchdog/thermal/PSU unknown, invalid или stale;
- неожидаемом излучении, движении либо превышении утверждённого режима/AEL;
- потери независимого контроля источника или отказе измерительного канала safety;
- неправильной конфигурации источника, оптики или защитной цепи.

Восстановление питания или цепи не запускает источник автоматически.

### 9.2. Недействительность затронутой серии

Серия не допускается к метрологическому решению при:

- потере raw, hash mismatch, неучтённом sequence gap/dup/reorder или timestamp/config fault;
- изменении калибровки, firmware, setup, reference или acceptance без нового freeze;
- нестабильности эталона, просроченной/неприменимой калибровке либо неизвестной опорной точке;
- использовании check для fitting, LUT, порога, guard band или выбора модели;
- незарегистрированном движении цели/стенда, выходе условий за утверждённый конверт;
- ретроспективном удалении выбросов или изменении критерия после просмотра check.

Первичные данные и отклонённые записи сохраняются; недействительность не оформляется как «PASS с замечаниями».

### 9.3. Повторный допуск

Повторный запуск требует:

1. устранения причины и регистрации nonconformity;
2. анализа затронутых runs и отзыва недействительных результатов;
3. новой идентификации изменённой конфигурации/DOE;
4. повторной квалификации затронутой эталонной или safety-цепи;
5. отдельного авторизованного reset;
6. для safety-события — повторного решения Safety Lead и V&V, без waiver.

## 10. Пилот и изменения

Пилот определяет рабочий диапазон, стабилизацию и precision/power план, но не входит в confirm. После пилота изменения оформляются amendment до открытия check:

`doe_freeze → setup_freeze → pilot → model/analysis_freeze → confirm → report`.

Если amendment выполнен после просмотра check, прежняя подтверждающая серия недействительна для изменённого критерия; требуется новая независимая серия. Увеличение числа повторов не устраняет систематику и не повышает допустимую мощность лазера.

## 11. Воспроизводимые команды

```bash
python3 tools/validate_m1_readiness.py
python3 -m unittest tools.tests.test_m1_readiness -v
python3 -m unittest discover -s tools/tests -p 'test_*.py'
```

`validate_m1_readiness.py` проверяет:

- schemas и положительные fixtures;
- 10 synthetic raw/transport cases;
- freeze hash, analysis script hash, роли и полноту повторов;
- research-only holdout output;
- положительный и отрицательный synthetic TRR logic;
- текущий TRR record против результатов, TBD, residual decisions и рисков.

Успешная команда доказывает только согласованность реализации и текущего статуса. Она не проводит аппаратный dry-run, не квалифицирует базу и не авторизует TRR.

## 12. Состояние чек-листа issue #1

| Пункт #1 | Подготовлено в этом пакете | Что остаётся для фактического закрытия |
|---|---|---|
| Dry-run raw/versions/sequence/CRC/loss | Raw schema, canonical CRC/SHA-256, 10 fault vectors, archive/release rules | Реальные A/B runs, физический интерфейс, VC-DATA-001/VC-CFG-001 result IDs |
| Независимый interlock без излучения | Исполняемая процедура и связь с VC-SAF-001/003/004 | Схема, эквивалент нагрузки, независимые измерения, safety report |
| Квалификация базы EXP-M1-001 | Входные доказательства, TUR/guard-band и invalidity rules | Доступная база, сертификат, raw, независимый metrology result |
| Calibration/check и processing script | Машинный manifest, hashes, holdout analysis и mutation tests | APPROVED EXP manifest, реальная серия и независимый review |
| AEL/зона/safety TBD | TRR блокирует их отсутствие | Фактический источник, AEL/зона, Safety Lead и закрытые TBD |
| TRR и критерии остановки | G1 evidence matrix, current NOT_READY record, stop/resume rules | M0_PASS, все результаты, approvals и TRR_PASS |
| Пилот и EXP-M1-002…007 | Freeze/amendment и research-only правила | TRR_PASS, пилот, подтверждающие runs и действительные отчёты |

Issue #1 нельзя закрыть только на основании этого пакета: критерий требует авторизованный TRR, пригодную базу и воспроизводимые фактические результаты.
