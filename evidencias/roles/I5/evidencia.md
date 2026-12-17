# Role evidence — I5 Integración y Worker

> Borrador preparado el 2026-12-15 para revisión del responsable. La firma y la
> fecha de aprobación permanecen pendientes.

## Role

- **Course role:** I5 — Integración y Worker
- **Owner:** Juan Alejandro Rastellini (asignación vigente en `evidencias/roles/README.md`)
- **Module scope:** `src/fenix/services/worker.py`, `src/fenix/utils/state.py`, `src/fenix/services/remediation.py` (orquestación durable) y `src/fenix/services/sqs.py` (ACK/visibilidad, compartido con I2); filas F08–F12. La reparación de bajo nivel es de I3 y el aviso de I4.
- **Assignment source:** `evidencias/roles/README.md`; guía del curso, rol 3.2.5 (Integración y Worker).

## Scope and responsibilities

I5 cubre el procesamiento durable del worker: recepción, validación, ledger por
`event_id`, intentos, persistencia antes de continuar, recuperación tras
reinicio, reintentos por visibilidad y ACK solo después del éxito. También cubre
la recuperación después de una reparación confirmada o de un checkpoint fallido.
El commit `d44fec8` agrega el test de crash-resume S3 con fallo de checkpoint.

## Commands executed

Ejecutados desde la raíz del repositorio el 2026-12-15:

```text
./.venv/bin/python -m pytest tests/test_scenarios.py -q

./.venv/bin/python -m pytest -m "not integracion" -q
```

No se ejecutó la suite de integración en esta sesión. La referencia histórica
del 2026-11-21 está en los logs de ejecución y en la matriz.

## Observed results

El comando dirigido terminó con **25 passed in 0.55s**. La suite offline completa
terminó con **99 passed, 6 deselected in 2.18s**. El test nuevo
`tests/test_remediation.py::test_bucket_repair_converges_when_ledger_checkpoint_save_fails`
forma parte de la suite offline y cubre el checkpoint S3 fallido.

| Check | Observed | Evidence |
|---|---|---|
| Escenarios de worker, ledger, reintentos y ACK (I5) | PASS — 25 passed in 0.55s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; ejecución dirigida registrada arriba |
| Suite offline completa, incluido el crash-resume S3 nuevo | PASS — 99 passed, 6 deselected in 2.18s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log` |
| F08: mensaje corrupto llega a la DLQ sin detener al worker | PASS histórico — no reejecutado | `evidencias/ejecuciones/2026-11-21_final-verification.log` |
| F09/F11/F12: intentos persistentes, duplicado tras reinicio y reanudación de notificación | PASS histórico | `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log` |
| F10: fallo persistente llega a la DLQ real sin ACK ni reparación | PASS histórico — no reejecutado | `evidencias/ejecuciones/2026-11-21_final-verification.log` |

## Screenshots and log paths

- **Logs:** `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log`; `evidencias/ejecuciones/2026-11-21_final-verification.log`.
- **Screenshots:** N/A.
- **Telegram evidence:** N/A (el aviso se prueba con doble simulado en los escenarios de I5; la evidencia real es de I4).

Revisión de privacidad: el 2026-12-15 se buscaron patrones de token, secreto,
contraseña, credencial, autorización, recibo y URL en los logs referenciados; no
aparecieron valores sensibles. Queda pendiente la revisión final del responsable.

## Defense explanation

`worker.run` recibe un mensaje por vez, lo decodifica, ejecuta `handler(event)` y
solo hace ACK si el handler termina bien. Si falla, conserva el mensaje y cambia
la visibilidad con `retry_later`. El ACK se hace con el `ReceiptHandle` de la
recepción actual y está después del handler, no antes.

`remediation.handle` carga el inventario, vuelve a validar el evento, busca el
`event_id` en el ledger e incrementa `attempts`; guarda antes de reparar. Cuando
la reparación termina, guarda `repair_done` y `repair_result` antes de notificar.
Recién después marca `notified` y `complete`. Si el evento ya estaba reparado, no
vuelve a reparar; si faltaba avisar, solo notifica.

Si el proceso cae entre el efecto externo y el guardado local, SQS reentrega el
mensaje. Al reintentar, `_repair_instance` o `_repair_bucket` observan el estado
convergido y devuelven `already_ok`; no repiten el efecto. Si la caída ocurre
después de que Telegram acepta y antes de guardar `notified`, el reintento vuelve
a notificar: el sistema es **at-least-once**, no exactly-once. No hay transacción
distribuida entre SQS, la nube, Telegram y el ledger JSON. El test nuevo de S3
verifica que un checkpoint fallido no provoque un segundo `put` y que el aviso se
emita una sola vez.

Limitaciones conocidas: la integración F08/F10 no se revalidó en esta sesión;
`data/events.json` es el ledger local de demostración y no reemplaza la evidencia
de integración de la DLQ.

## AI assistance

- **Where AI was used:** redacción del borrador, organización de la evidencia y ejecución/verificación de los comandos de prueba el 2026-12-15.
- **What the owner reviewed:** `[PENDING: revisión personal del responsable]`.
- **What remains the owner's responsibility:** revisar el contenido, confirmar los comandos en su entorno, completar la fecha y firmar.

## Sign-off

- **Name or institutional identifier:** Juan Alejandro Rastellini
- **Date:** `[PENDING: fecha de revisión del responsable]`
- **Result:** `[PENDING: ready for defense | needs more evidence]`
