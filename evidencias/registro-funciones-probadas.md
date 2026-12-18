# Registro de funciones probadas — Pruebas y Diagnóstico

Este registro vincula las funciones ejercitadas con los tests que las cubren y
con las filas de la matriz F01–F16. Se actualizó el 2026-12-18 con la suite
offline y la reejecución de integración de F10.

## Matriz de trazabilidad

| Función o helper | Caso(s) | Tests | Tipo de doble / verificación |
|---|---|---|---|
| `receiver.webhook` (HMAC por bytes crudos, límites, validación, 202/503) | F04, F05, F06, F07, F13 | `tests/test_fenix.py::test_signature_authenticates_raw_bytes_and_rejects_ambiguous_headers`, `test_signature_failures_return_401_without_publishing`, `test_duplicate_signature_headers_return_401`, `test_signed_invalid_json_is_400_and_signed_list_is_422`, `test_valid_signed_event_returns_202_only_after_publish_confirmation`, `test_published_event_logs_observed_latency_ms`, `test_invalid_utf8_duplicate_keys_and_oversized_body_are_rejected`, `test_bad_alias_and_extra_event_fields_return_422_without_publish`, `test_sqs_failure_returns_503_without_false_acceptance` | ASGI `httpx` offline + `receiver.publish`/`queue_url`/`load` simulados |
| `demo.inject_fault` — rama EC2 | F02 | `tests/test_fenix.py::test_f02_inject_fault_rejects_unknown_alias_before_cloud_access` (4 alias), `test_f02_inject_fault_requires_ready_owned_inventory`, `test_f02_inject_fault_rejects_foreign_expected_owner_before_stop`, `test_f02_inject_fault_rejects_cloud_tags_from_another_group`, `test_f02_inject_fault_stops_owned_ec2_once_and_confirms_state`, `test_f02_inject_fault_reports_terminal_ec2_state`, `test_f02_inject_fault_bounds_stop_confirmation_polling` | `FakeEC2` offline; inventario en `tmp_path`; `time.sleep` simulado |
| `demo.inject_fault` — rama S3 | F03 | `tests/test_fenix.py::test_f03_inject_fault_removes_only_bucket_owner_tag_and_is_idempotent`, `test_f03_inject_fault_rejects_bucket_owner_from_another_group`, `test_f03_inject_fault_requires_verifiable_bucket_ownership`, `test_f03_inject_fault_rejects_bucket_name_outside_group` | `FakeS3` offline; inventario en `tmp_path` |
| `notifications.notify` — 429 y fallo permanente | F14 | `tests/test_fenix.py::test_f14_notify_stub_simulates_429_without_real_telegram_http`, `test_f14_notify_stub_permanent_failure_is_not_retried`; cobertura previa de timeout/5xx/4xx en `tests/test_scenarios.py` | `tests/stubs.py::TelegramStub` reemplaza `notifications.requests.post`; no existe llamada HTTP real |
| `_delete_owned_resources` (limpieza de integración) | Revisión de aislamiento entre grupos | `tests/test_localstack_integration.py::test_cleanup_refuses_queue_prefix_from_another_group`, `test_cleanup_skips_cloud_resources_with_foreign_ownership_tags` | Clientes falsos locales; verifican que no se crean clientes ni se borran recursos ajenos |
| `remediation.handle` + `worker.run` + `sqs` real (DLQ) | F10 | `tests/test_localstack_integration.py::test_f10_persistent_handler_failure_reaches_real_dlq_without_ack` | LocalStack + Boto3 (`receive_message` sobre la DLQ real) con activación explícita |

## Revisión de limpieza entre grupos

- El fixture de integración genera `group = "it-" + uuid4().hex[:8]` y
  `prefix = "fenix-" + group`; cada ejecución usa nombres de cola irrepetibles.
- `_delete_owned_resources` ahora rechaza cualquier `prefix` que no sea
  `fenix-<group>` antes de crear clientes de nube; las llamadas de prueba con
  prefijo ajeno fallan sin tocar LocalStack.
- EC2 y el security group se eliminan solo si sus etiquetas reales coinciden con
  `ManagedBy=ppa2`, `Project=fenix`, `GroupId=<group>` (y `Owner=<group>` en EC2).
- El bucket S3 se elimina solo si sus etiquetas reales contienen
  `GroupId=<group>`, `ManagedBy=ppa2` y `Project=fenix`; no se exige `Owner`
  porque `inject_fault bucket-01` puede haberlo quitado durante un test fallido.
- No hay borrado por wildcard ni listado masivo: las colas se eliminan por nombre
  exacto derivado del grupo del fixture. `scripts/check_dlq.py` y
  `scripts/inspect_resources.py` son de solo lectura. `tests/test_fenix.py` usa
  `QUEUE_PREFIX="fenix-grupo-01"` con `queue_url`/`publish`/clientes simulados,
  por lo que no toca recursos reales.
- Los tests `test_cleanup_*` son offline y fijan la garantía en la suite.

## Defensa: log del programa vs consulta independiente con Boto3

- `evidencias/ejecuciones/2026-12-18_F10-log-fallo.json` es un log estructurado
  escrito por la propia aplicación (`fenix.utils.logging_json` desde
  `worker`/`remediation`). Documenta lo que el programa observó y decidió, pero
  no es prueba independiente del estado de la nube.
- `evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.json` y su `.log` son la
  salida de `scripts/check_dlq.py --peek --require-message`, que consulta SQS
  directamente con Boto3 (`get_queue_attributes`, `receive_message` con
  `VisibilityTimeout=0`); no lee el ledger ni los logs de la aplicación.
- `tests/test_localstack_integration.py::{_run_until_dlq,test_f10_...}` usan
  `client("sqs").receive_message` de Boto3 contra la DLQ real y comparan el
  cuerpo recibido; por eso la aprobación de ese test (log
  `evidencias/ejecuciones/2026-12-18_F10-repro-dlq.log`) es verificable con
  Boto3 y no depende de un log escrito por el programa.
- `scripts/inspect_resources.py` hace la misma verificación independiente para
  EC2, S3 y el security group (`describe_instances`, `get_bucket_tagging`,
  `describe_security_groups`).
- Los tests offline con `FakeEC2`/`FakeS3`/`TelegramStub` prueban la lógica sin
  afirmar estado real de LocalStack; la evidencia de nube es únicamente la de
  integración.

## Comandos reproducibles ejecutados el 2026-12-18

```bash
./.venv/bin/python -m pytest -m "not integracion" -q
FENIX_CATEDRA_APPROVED=1 FENIX_RUN_LOCALSTACK=1 \
  ./.venv/bin/python -m pytest \
  tests/test_localstack_integration.py::test_f10_persistent_handler_failure_reaches_real_dlq_without_ack -v
```

Resultados observados: ver `evidencias/ejecuciones/2026-12-18_pruebas-diagnostico-offline.log`
y `evidencias/ejecuciones/2026-12-18_F10-repro-dlq.log`.
