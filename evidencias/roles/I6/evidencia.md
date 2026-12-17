# Role evidence — I6 Pruebas y Diagnóstico

> Borrador preparado el 2026-12-15 para revisión del responsable. La firma y la
> fecha de aprobación permanecen pendientes.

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
tienen cobertura offline adicional en `tests/test_remediation.py`.

## Commands executed

Ejecutados desde la raíz del repositorio el 2026-12-15:

```text
./.venv/bin/python -m pytest -m "not integracion" -q
```

El log de la suite completa quedó en
`evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`. No se ejecutó
la suite de integración en esta sesión; Docker/LocalStack no estaba disponible.

## Observed results

La suite offline terminó con **99 passed, 6 deselected in 2.18s**; el log
compartido registra la corrida de la misma suite con **99 passed, 6 deselected
in 2.31s**. El commit `d44fec8` agrega 20 tests offline nuevos: 19 en
`tests/test_remediation.py` y 1 en `tests/test_contracts.py`.

| Check | Observed | Evidence |
|---|---|---|
| Suite offline completa | PASS — 99 passed, 6 deselected in 2.18s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; ejecución registrada arriba |
| 20 tests nuevos de la revisión | PASS — 19 de remediación + 1 de `ttl_seconds` dentro de la suite offline | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log` |
| Integración LocalStack F01/F02/F03/F08/F10/F13 | PASS histórico — 6 tests; no reejecutados | `evidencias/ejecuciones/2026-11-21_final-verification.log`; `evidencias/ejecuciones/2026-11-21_integration-tests-verbose.log` |
| Matriz F01–F16 y estado de evidencia | 16 filas con resultado observado; video y evidencia individual pendientes al momento de la matriz | `evidencias/matriz-verificacion.md` |
| Inspección de cola/DLQ y recursos | Evidencia histórica de solo lectura; scripts con Boto3 | `evidencias/ejecuciones/2026-11-21_check-dlq.log`; `evidencias/ejecuciones/2026-11-21_inspect-resources.log` |

## Screenshots and log paths

- **Logs:** `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log`; `evidencias/ejecuciones/2026-11-21_final-verification.log`; `evidencias/ejecuciones/2026-11-21_integration-tests-verbose.log`; `evidencias/ejecuciones/2026-11-21_check-dlq.log`; `evidencias/ejecuciones/2026-11-21_inspect-resources.log`.
- **Screenshots:** N/A (no hay capturas nuevas en esta revisión).
- **Telegram evidence:** `evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json` (evidencia real compartida de F02; F14 usa un transporte simulado).

Revisión de privacidad: el 2026-12-15 se buscaron patrones de token, secreto,
contraseña, credencial, autorización, recibo y URL en los logs referenciados; no
aparecieron valores sensibles. Queda pendiente la revisión final del responsable.

## Defense explanation

I6 sostiene la matriz F01–F16 con tests reproducibles y separa la evidencia
offline de la de integración. `inject_fault` solo muta el recurso autorizado del
grupo: valida alias, inventario, tags y pertenencia; en EC2 detiene la instancia
propia y en S3 quita `Owner` del bucket propio. Los tests no envían spam real:
`test_scenarios.py` usa un stub de `notify` para 429, 5xx, timeout y fallo
permanente; el envío real a Telegram está capturado aparte y redactado. La
integración usa grupos únicos `it-*` y limpia solo recursos con tags de
pertenencia del grupo; no hay un borrado genérico de recursos ajenos.

Un log del programa no prueba por sí solo el estado de la nube. El log JSON lo
escribe la aplicación y muestra qué observó y decidió; los tests de integración,
`scripts/check_dlq.py` e `scripts/inspect_resources.py` consultan Boto3
(`get_queue_attributes`, `receive_message`, `describe_instances`,
`get_bucket_tagging`, `list_queues`). `test_inspection_scripts.py` usa un Boto3
falso; `test_localstack_integration.py` usa LocalStack. Por eso F08/F10 se
verifican con la DLQ real en integración y con `check_dlq` como diagnóstico.

Limitaciones conocidas: los 6 tests de LocalStack son referencia del 2026-11-21 y
no se reejecutaron; no hay capturas nuevas; la firma del responsable y las
evidencias individuales de los otros roles siguen pendientes.

## AI assistance

- **Where AI was used:** redacción del borrador, organización de la evidencia y ejecución/verificación de los comandos de prueba el 2026-12-15.
- **What the owner reviewed:** `[PENDING: revisión personal del responsable]`.
- **What remains the owner's responsibility:** revisar el contenido, confirmar los comandos en su entorno, completar la fecha y firmar.

## Sign-off

- **Name or institutional identifier:** Juan Alejandro Rastellini
- **Date:** `[PENDING: fecha de revisión del responsable]`
- **Result:** `[PENDING: ready for defense | needs more evidence]`
