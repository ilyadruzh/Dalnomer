# Data Dictionary и модель измерительных конвертов

**ID:** DAL-DATA-001  
**Версия:** 0.7-draft, 2026-12-17  
**Связи:** issues #1, #3 и #6, AUD-M-007

## 1. Иерархия данных

```text
Measurement Run
├── Station envelope
├── Environment envelope
├── Reference instrument(s)
├── Configuration / frame conventions
├── Timebase
├── Point record(s)
└── Registration (если применимо)
```

- `point-record-v0.1.json` — исходная схема точки.
- `point-record-v0.2.json` — известная дорожка A/B/C и структурированная `timebase`.
- `measurement-run-v0.1.json` — полный конверт run с обязательной конфигурацией и независимыми ссылками.
- `station-envelope-v0.1.json` — оси, encoder zero/sign, boresight, lever arm и механические пределы.
- `calibration-envelope-v0.1.json` — область применимости и хэши calibration/check.
- `environment-envelope-v0.1.json` — фактические условия, а не заявленный класс среды.
- `reference-instrument-v0.1.json` — сертификат, прослеживаемость и неопределённость.
- `registration-envelope-v0.1.json` — станции, мишени, check points, ковариации и метрики.
- `metadata-timebase-v0.1.json` — эпоха, шкала, clock, событие и синхронизация.
- `raw-packet-v0.1.json` — исходный транспортный пакет M1 с sequence, полной конфигурацией, CRC-32 и SHA-256.
- `m1-doe-freeze-v0.1.json` — calibration/check/control роли, acceptance/invalidity, analysis version и freeze hash.
- `trr-result-register-v0.1.json` — действительные результаты, raw/config/report и independent review для TRR.
- `trr-gate-record-v0.1.json` — G1-01…G1-10, approvals, вычисляемое решение и запрет излучения.
- `m0-question-decisions-v0.1.json` — 18 вопросов, 25 аспектов, applicability, evidence и dual independent reviews.
- `m0-evidence-register-v0.1.json` — предметные источники решений и gate evidence с source type, hash и review.
- `m0-gate-record-v0.1.json` — G0-01…G0-10, baseline, approvals и вычисляемый M0/M1-entry статус.

Примеры находятся в `data/examples/` и являются синтетическими fixtures, а не измерениями. Исключения `trr-gate-record-example.json` и `m0-gate-record-example.json` содержат текущие `NOT_READY` статусы без результатов. `data/trr/result-register.json` пуст. `data/m0/evidence-register.json` содержит 5 ответов заказчика `PROPOSED` с PENDING reviews; `data/m0/question-decisions.json` — 20 UNANSWERED и 5 PROPOSED aspects. Synthetic M0/M1 PASS существует только в памяти mutation tests и не сохраняется как свидетельство.

## 2. Обязательная семантика

| Поле | Смысл и правило |
|---|---|
| `run_id` | Уникальный ID запуска, а не номер строки в обработке |
| `experiment_id` | Существующий EXP/VC ID из verification_cases |
| `track` | `A`, `B` или `C`; для валидного результата `UNKNOWN` запрещён |
| `station_id` | Стабильная станция `ST-…`, связанная с frame conventions |
| `configuration_version` | Полная конфигурация, а не только версия FPGA |
| `calibration_version` | Конкретная калибровка и область применимости |
| `frame_conventions_version` | Версия осей, знаков, нулей и station transforms |
| `raw_reference` | URI/ID исходных данных, а не производного результата |
| `config_hash` | Хэш фактической конфигурации |
| `doe_freeze_hash` | Хэш DOE, check IDs, acceptance и decision rules |
| `valid` | Только валидированная точка/run, а не просто наличие чисел |
| `validity_flags` | Причина невалидности; для valid=true пустой массив |
| `timebase` | Эпоха, шкала, clock, событие, sync status и uncertainty |
| `timestamp_event` | `TRIGGER`, `ADC_SAMPLE`, `MODULE_RESPONSE`, `ENCODER_SAMPLE` или `FINAL_RECORD` |
| `synchronization_status` | `SYNCED`, `UNSYNCED`, `DEGRADED`, `UNKNOWN`; для valid=true требуется SYNCED |
| `timestamp_uncertainty_ns` | Неопределённость метки времени, а не jitter всего тракта |
| `reference_instrument_id` | ID прибора с сертификатом и прослеживаемостью |
| `u_reg` | Расширенная неопределённость регистрации по XYZ, а не невязка мишеней |
| `decision` | `PASS`, `FAIL`, `INDETERMINATE` или `NOT_EVALUATED` |

Нулевые значения не подменяются `UNKNOWN`. Для валидного результата должны быть известны track, конфигурация, эталон, время и применимая калибровка.

## 3. Время

`epoch` задаёт начало шкалы; `timescale` — UTC/TAI/MONOTONIC/GPS/OTHER. Для MONOTONIC нужен `source_reference_id`, позволяющий связать счётчик с внешним временем.

`timestamp_event` определяет физическое событие. Смешивать `TRIGGER` и `FINAL_RECORD` без вычисления latency запрещено. Для каждого домена записываются clock ID и synchronization status.

`timestamp_uncertainty_ns` описывает только неопределённость метки и не заменяет jitter, phase noise или group delay.

## 4. Система координат

`station.frame_conventions` содержит:

- `right_handed=true`;
- `x_axis=FORWARD`, `y_axis=LEFT`, `z_axis=UP`;
- `angle_order=AZIMUTH_THEN_ELEVATION`;
- `azimuth_positive=X_TO_Y`, `elevation_positive=X_TO_Z`;
- знаки и нули энкодеров;
- `coordinate_units=M` или `MM`;
- `frame_conventions_version`.

`R_BL=R_z(α)R_y(−β)R_EL(κ_boresight)`. Обратный порядок поворотов запрещён без новой версии модели.

## 5. Калибровка

`calibration-envelope` содержит:

- `range_m`, температуру, питание и угол падения с min/max;
- `amplitude_unit`;
- `surface_ids`;
- `parameter_covariance_uri` и `uncertainty_model_uri`;
- `calibration_set_hash` и `check_set_hash`;
- `status=DRAFT/ACTIVE/EXPIRED/SUPERSEDED`.

Для `ACTIVE` запрещён `amplitude_unit=UNKNOWN`. Просроченная калибровка не делает результат подтверждённым.

## 6. Регистрация

- `target_ids` и `check_point_ids` должны быть уникальными и непересекающимися.
- `station_transforms` содержит translation и quaternion. Quaternion нормализуется; `det(R)=+1` проверяется валидацией.
- `covariance` разделяет параметры регистрации, внешнюю основу и model mismatch.
- `rms_3d_mm`, `max_error_mm` и `u_reg` — разные величины.
- `decision=NOT_EVALUATED` используется до фактической оценки; `PASS` без результата запрещён.

## 7. Статусы и доказательства

- `Draft/Planned` — проект, не результат.
- `valid=true` — только при выполнении всех ограничений схемы и подтверждённой доказательной цепочке.
- `INDETERMINATE` — недопустимо трактовать как `PASS`.
- Любой unknown/invalid/stale safety-вход запрещает излучение, а не просто помечает запись.

## 8. Проверка схем

```bash
python3 tools/validate_data_schemas.py
python3 tools/validate_m0_inputs.py
python3 tools/validate_m1_readiness.py
```

Проверка включает:

1. Meta-validation всех JSON Schema по Draft 2020-12.
2. Регистрацию схем и разрешение `$ref`.
3. Положительные примеры всех 11 конвертов, 5 M0 PROPOSED evidence records и пустой TRR result register.
4. Негативные тесты: `UNKNOWN track`, неверный timestamp event/sync, неверная эпоха, пересечение target/check, неверная норма quaternion и неверная калибровочная область.
5. Координатные примеры поворотов и station-to-world из DAL-FRAMES-001.
6. M1 sequence/CRC/SHA-256/config/timestamp faults, DOE/hash/holdout mutations и TRR evidence mutations из [`m1-trr-and-dry-run.md`](m1-trr-and-dry-run.md).
7. M0 aspect/source/review/parent-TBD/gate/approval mutations из [`../00-governance/m0-input-decisions-and-srr.md`](../00-governance/m0-input-decisions-and-srr.md).

`raw_hash` и CRC не являются подписью происхождения. `FROZEN` не означает `APPROVED`. TRR result register перекрёстно сверяется с `verification_cases.csv`, а решение вычисляется из доказательств, а не из вручную записанного `overall_decision`.
