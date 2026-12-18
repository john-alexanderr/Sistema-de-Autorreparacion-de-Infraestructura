# Role evidence — I6 Pruebas y Diagnóstico

> Borrador preparado el 2026-12-15 y actualizado el 2026-12-18 para revisión del
> responsable. La firma y la fecha de aprobación permanecen pendientes.

## Role

- **Course role:** I6 — Pruebas y Diagnóstico
- **Owner:** Juan Alejandro Rastellini (asignación vigente en `evidencias/roles/README.md`)
- **Module scope:** matriz F01–F16, tests, `src/fenix/services/demo.py` (`inject_fault`), `scripts/check_dlq.py`, `scripts/inspect_resources.py` e informes de ejecución. Cubre todas las filas F01–F16 como verificación; el código de producción de cada módulo pertenece a I1–I5.
- **Assignment source:** `evidencias/roles/README.md`; guía del curso, rol 3.2.6 (Pruebas y Diagnóstico).

## Scope and responsibilities

I6 cubre la reproducibilidad y el diagnóstico: tests offline, evidencia de
integración de referencia, `inject_fault`, stubs de notificación, aislamiento de
recursos de prueba y verificación con Boto3. La matriz no vive solo en
`tests/test_fenix.py`: F04–F07/F13 están allí; F01/F08/F10/F13 de LocalStack en
`tests/test_localstack_integration.py`; F09/F11/F12/F14/F15 en
`tests/test_scenarios.py`; F16 en `tests/test_logging.py`; y F03/F09/F11/F12
tienen cobertura offline adicional en `tests/test_remediation.py`. El registro
de funciones probadas está en `evidencias/registro-funciones-probadas.md`.

## Commands executed

Ejecutados desde la raíz del repositorio el 2026-12-18:

```text
./.venv/bin/python -m pytest -m "not integracion" -q
FENIX_CATEDRA_APPROVED=1 FENIX_RUN_LOCALSTACK=1 ./.venv/bin/python -m pytest \
  tests/test_localstack_integration.py::test_f10_persistent_handler_failure_reaches_real_dlq_without_ack -v
```

Los logs quedaron en
`evidencias/ejecuciones/2026-12-18_pruebas-diagnostico-offline.log` y
`evidencias/ejecuciones/2026-12-18_F10-repro-dlq.log`. La ejecución anterior del
2026-12-15 (`./.venv/bin/python -m pytest -m "not integracion" -q`, 99 passed)
sigue en `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`.

## Observed results

La suite offline del 2026-12-18 terminó con **119 passed, 6 deselected in 3.26s**.
La reejecución de integración de F10 terminó con **1 passed in 28.63s** usando la
imagen aprobada `localstack/localstack:2026.10`; el test leyó la DLQ real con
Boto3 `receive_message` y verificó el cuerpo original con `repair_done=false` y
`notified=false` en el ledger.

| Check | Observed | Evidence |
|---|---|---|
| Suite offline completa (2026-12-18) | PASS — 119 passed, 6 deselected in 3.26s | `evidencias/ejecuciones/2026-12-18_pruebas-diagnostico-offline.log` |
| 18 tests nuevos de Pruebas y Diagnóstico | PASS — 10 casos F02 + 4 F03 + 2 F14 con stub + 2 guardas de limpieza | `evidencias/ejecuciones/2026-12-18_pruebas-diagnostico-offline.log`; `evidencias/registro-funciones-probadas.md` |
| F10: fallo persistente llega a la DLQ real sin ACK | PASS — 1 passed in 28.63s el 2026-12-18; cuerpo verificado con Boto3 | `evidencias/ejecuciones/2026-12-18_F10-repro-dlq.log` |
| Integración LocalStack F01/F02/F03/F08/F13 | PASS histórico del 2026-11-21; F02/F10 tienen además evidencia manual del 2026-12-18; solo F10 se reejecutó el 2026-12-18 | `evidencias/ejecuciones/2026-11-21_final-verification.log`; `evidencias/matriz-verificacion.md` |
| Matriz F01–F16 y estado de evidencia | 16 filas con resultado observado y suplemento del 2026-12-18 | `evidencias/matriz-verificacion.md` |
| Inspección de cola/DLQ y recursos | Evidencia histórica de solo lectura más `--peek` Boto3 del 2026-12-18 | `evidencias/ejecuciones/2026-11-21_check-dlq.log`; `evidencias/ejecuciones/2026-11-21_inspect-resources.log`; `evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.json` |

## Screenshots and log paths

- **Logs:** `evidencias/ejecuciones/2026-12-18_pruebas-diagnostico-offline.log`; `evidencias/ejecuciones/2026-12-18_F10-repro-dlq.log`; `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log`; `evidencias/ejecuciones/2026-11-21_final-verification.log`; `evidencias/ejecuciones/2026-11-21_integration-tests-verbose.log`; `evidencias/ejecuciones/2026-11-21_check-dlq.log`; `evidencias/ejecuciones/2026-11-21_inspect-resources.log`; `evidencias/ejecuciones/2026-12-18_F10-log-fallo.json`; `evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.log`; `evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.json`.
- **Screenshots:** N/A (no hay capturas nuevas en esta revisión).
- **Telegram evidence:** `evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json` (evidencia real compartida de F02; F14 usa un stub sin envío real).
- **Registro de funciones probadas:** `evidencias/registro-funciones-probadas.md`.

Revisión de privacidad: el 2026-12-18 se buscaron patrones de token, secreto,
contraseña, credencial, autorización, recibo y URL en los dos logs nuevos; la
salida de pytest solo contiene nombres de tests y resultados, y no se
imprimieron valores sensibles. Queda pendiente la revisión final del responsable.

## Defense explanation

I6 sostiene la matriz F01–F16 con tests reproducibles y separa la evidencia
offline de la de integración. `demo.inject_fault` ya estaba implementado para
alias `node-01`/`bucket-01`; esta revisión lo fijó con 14 casos offline en
`tests/test_fenix.py`: rechaza alias desconocidos, inventario no `ready`,
etiquetas esperadas o reales de otro grupo, nombres de bucket ajenos y estados
terminales; detiene la EC2 una sola vez y confirma `stopped`; quita solo `Owner`
del bucket propio conservando etiquetas no relacionadas y es idempotente.

Los tests no envían spam real: `tests/stubs.py` instala un `TelegramStub` que
reemplaza `notifications.requests.post`; los casos F14 simulan 429 con
`Retry-After=90` (acotado a 30) y un rechazo permanente 400, con una sola
llamada y sin HTTP. El envío real a Telegram del 2026-11-21 está capturado
aparte y redactado. La integración usa grupos únicos `it-*`; la revisión agregó
dos guardas offline: `_delete_owned_resources` rechaza prefijos de cola que no
sean `fenix-<group>` antes de crear clientes, y omite EC2/S3/SG con etiquetas de
pertenencia de otro grupo.

Un log del programa no prueba por sí solo el estado de la nube. El log JSON
(`2026-12-18_F10-log-fallo.json`) lo escribe la aplicación y muestra qué observó
y decidió; los tests de integración, `scripts/check_dlq.py` e
`scripts/inspect_resources.py` consultan Boto3 (`get_queue_attributes`,
`receive_message`, `describe_instances`, `get_bucket_tagging`, `list_queues`).
`test_inspection_scripts.py` usa un Boto3 falso; la reejecución F10 del
2026-12-18 (`test_f10_persistent_handler_failure_reaches_real_dlq_without_ack`)
usó LocalStack real y Boto3 `receive_message` para verificar el cuerpo en la DLQ,
por eso pasó en 28.63s sin depender del log de la aplicación.

Limitaciones conocidas: F10 es el único test de integración reejecutado el
2026-12-18; F01/F02/F03/F08/F13 conservan la evidencia histórica del 2026-11-21
y F02/F10 tienen además evidencia manual del 2026-12-18 en la matriz. No hay
capturas nuevas; la firma del responsable y las evidencias individuales de los
otros roles siguen pendientes.

## AI assistance

- **Where AI was used:** redacción del borrador, organización de la evidencia, ejecución/verificación de los comandos de prueba el 2026-12-15 y el 2026-12-18, y extensión de los tests de `inject_fault`, stub de `notify` y guardas de limpieza.
- **What the owner reviewed:** `[PENDING: revisión personal del responsable]`.
- **What remains the owner's responsibility:** revisar el contenido, confirmar los comandos en su entorno, completar la fecha y firmar.

## Sign-off

- **Name or institutional identifier:** Juan Alejandro Rastellini
- **Date:** `[PENDING: fecha de revisión del responsable]`
- **Result:** `[PENDING: ready for defense | needs more evidence]`
