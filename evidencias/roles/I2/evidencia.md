# Role evidence — I2 Mensajería e Inventario Cloud

> Borrador preparado el 2026-12-15 y actualizado el 2026-12-17 para revisión del
> responsable. La firma y la fecha de aprobación permanecen pendientes.

## Role

- **Course role:** I2 — Mensajería e Inventario Cloud
- **Owner:** Juan Alejandro Rastellini (asignación vigente en `evidencias/roles/README.md`)
- **Module scope:** `src/fenix/services/sqs.py`, `src/fenix/services/demo.py` y configuración asociada; filas F01, F08 y F10. `retry_later` y la visibilidad se comparten con I5; el diagnóstico de cola/DLQ se comparte con I6.
- **Assignment source:** `evidencias/roles/README.md`; guía del curso, rol 3.2.2 (Mensajería e Inventario Cloud).

## Scope and responsibilities

I2 cubre la creación y reutilización idempotente de la cola de trabajo y la DLQ,
la política de redirección, la conservación del `QueueUrl` entregado por el SDK,
la preparación/recuperación de la instancia mock, el security group y el bucket
con tags de grupo y `ClientToken`, y el guardado del inventario. La evidencia de
F01/F08/F10 es de integración LocalStack; `retry_later` se prueba offline y se
comparte con I5.

## Commands executed

Ejecutados desde la raíz del repositorio el 2026-12-17:

```text
./.venv/bin/python -m pytest tests/test_demo.py \
  tests/test_scenarios.py::test_retry_later_changes_visibility_on_current_receipt \
  tests/test_scenarios.py::test_retry_after_is_a_minimum_without_inner_retries -q

./.venv/bin/python -m pytest -m "not integracion" -q
```

No se ejecutó la suite de integración en esta sesión. La referencia histórica
del 2026-11-21 está en los logs de ejecución y en la matriz.

## Observed results

El comando dirigido terminó con **10 passed in 0.46s**. La suite offline completa
terminó con **101 passed, 6 deselected in 2.05s**. Los seis tests de LocalStack
están deseleccionados en la corrida offline y su último resultado registrado es
del 2026-11-21 (F01, F08 y F10: PASS).

| Check | Observed | Evidence |
|---|---|---|
| Inventario, tags, `ClientToken` y reintentos por visibilidad | PASS — 10 passed in 0.46s el 2026-12-17 | `evidencias/ejecuciones/2026-12-17_i2-targeted-tests.log` |
| Suite offline completa | PASS — 101 passed, 6 deselected in 2.05s el 2026-12-17 | `evidencias/ejecuciones/2026-12-17_offline-tests.log` |
| F01: dos ejecuciones de cola y demo sin duplicados; redrive y `maxReceiveCount=3` | PASS histórico — no reejecutado | `evidencias/ejecuciones/2026-11-21_final-verification.log` |
| F08/F10: mensajes que llegan a la DLQ real | PASS histórico — no reejecutado | `evidencias/ejecuciones/2026-11-21_final-verification.log` |
| Inspección de cola/DLQ y recursos | Evidencia histórica del 2026-11-21; scripts de solo lectura | `evidencias/ejecuciones/2026-11-21_check-dlq.log`; `evidencias/ejecuciones/2026-11-21_inspect-resources.log` |

## Screenshots and log paths

- **Logs:** `evidencias/ejecuciones/2026-12-17_i2-targeted-tests.log`; `evidencias/ejecuciones/2026-12-17_offline-tests.log`; `evidencias/ejecuciones/2026-11-21_final-verification.log`; `evidencias/ejecuciones/2026-11-21_check-dlq.log`; `evidencias/ejecuciones/2026-11-21_inspect-resources.log`; `evidencias/ejecuciones/2026-12-18_F10-log-fallo.json`; `evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.log`; `evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.json`; `evidencias/ejecuciones/2026-12-18_cleanup.log`.
- **Screenshots:** N/A.
- **Telegram evidence:** N/A.

Revisión de privacidad: el 2026-12-17 se buscaron patrones de token, secreto,
contraseña, credencial, autorización, firma, recibo y URL en los dos registros
nuevos; solo apareció la palabra `receipt` en el nombre de un test y no se
encontraron valores sensibles. Queda pendiente la revisión final del responsable.

## Defense explanation

`ensure_queues` crea o reutiliza la DLQ y la cola de trabajo, conserva el
`QueueUrl` que devuelve el SDK y configura `RedrivePolicy` con
`maxReceiveCount=3`. `setup_demo` crea o recupera la instancia mock, su security
group y el bucket con tags de grupo y `ClientToken`; guarda el inventario después
de cada etapa para poder reanudar sin duplicar recursos. La creación del bucket y
su etiquetado usan checkpoints separados.

`retry_later` no republica el mensaje: cambia la visibilidad sobre el
`ReceiptHandle` vigente. `MessageId` identifica el mensaje, pero no sirve para
borrarlo ni para modificar su visibilidad; el `ReceiptHandle` es el recibo de esa
recepción y cambia si SQS reentrega. La visibilidad de la cola de trabajo es de
45 segundos; `retry_later` aplica `min(30, 2**ApproximateReceiveCount)` y respeta
`Retry-After` como mínimo. Si el mensaje no se confirma, vuelve a ser visible y,
después de tres recepciones, SQS lo mueve a la DLQ.

Las ubicaciones principales son `src/fenix/services/sqs.py:14-52` (`_ensure_queue`
y `ensure_queues`), `src/fenix/services/sqs.py:97-136` (`retry_later`),
`src/fenix/services/demo.py:233-367` (`setup_demo`) y
`src/fenix/services/demo.py:38-40` (`_save_entry`); las pruebas de idempotencia e
integración están en `tests/test_localstack_integration.py:147-176` y
`tests/test_scenarios.py:374-413`.

Limitaciones conocidas: la creación del security group no verifica reglas de
ingress; la reutilización de un `QueueUrl` existente está cubierta por la
integración F01 y no por un test unitario dedicado. La integración no se
revalidó en esta sesión. La evidencia F01 ejecuta dos veces `ensure_queues` y
`setup_demo` dentro del test de integración, no mediante dos invocaciones CLI
capturadas. La captura real de una lectura de la DLQ existe en
`evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.log` y
`evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.json`: el mensaje se leyó
con `VisibilityTimeout=0` sin eliminarse y los conteos de recepción observados
fueron 4, 5 y 6 en lecturas repetidas, con el mensaje aún visible; la opción
`--peek` sigue cubierta por tests offline.

## AI assistance

- **Where AI was used:** redacción del borrador, organización de la evidencia, actualización de ubicaciones y referencias, y ejecución/verificación de los comandos de prueba el 2026-12-15 y el 2026-12-17.
- **What the owner reviewed:** `[PENDING: revisión personal del responsable]`.
- **What remains the owner's responsibility:** revisar el contenido, confirmar los comandos en su entorno, completar la fecha y firmar.

## Sign-off

- **Name or institutional identifier:** Juan Alejandro Rastellini
- **Date:** `[PENDING: fecha de revisión del responsable]`
- **Result:** `[PENDING: ready for defense | needs more evidence]`
