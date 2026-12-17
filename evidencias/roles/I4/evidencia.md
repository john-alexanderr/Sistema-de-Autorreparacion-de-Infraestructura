# Role evidence — I4 Observabilidad y Comunicación

> Borrador preparado el 2026-12-15 para revisión del responsable. La firma y la
> fecha de aprobación permanecen pendientes.

## Role

- **Course role:** I4 — Observabilidad y Comunicación
- **Owner:** Juan Alejandro Rastellini (asignación vigente en `evidencias/roles/README.md`)
- **Module scope:** `src/fenix/services/notifications.py` y `src/fenix/utils/logging_json.py`; filas F02, F14 y F16. La invocación de `notify` desde I3/I5 es compartida; la confirmación real de Telegram de F02 es evidencia compartida.
- **Assignment source:** `evidencias/roles/README.md`; guía del curso, rol 3.2.4 (Observabilidad y Comunicación).

## Scope and responsibilities

I4 cubre el aviso por consola/Telegram, el tratamiento de errores del proveedor
(429, 5xx, timeout, 4xx), la redacción de secretos y URLs privadas, el formato
JSON, la rotación comprimida y la cola interna de logging. Los tests de F14 usan
Telegram simulado; la confirmación real de F02 se capturó por separado. El commit
`d44fec8` no modificó el código de I4.

## Commands executed

Ejecutados desde la raíz del repositorio el 2026-12-15:

```text
./.venv/bin/python -m pytest tests/test_logging.py tests/test_inspection_scripts.py -q

./.venv/bin/python -m pytest -m "not integracion" -q
```

No se ejecutó la suite de integración en esta sesión. La referencia histórica
del 2026-11-21 está en los logs de ejecución y en la matriz.

## Observed results

El comando dirigido terminó con **13 passed in 0.49s**. La suite offline completa
terminó con **99 passed, 6 deselected in 2.18s**. La evidencia real de Telegram
es del 2026-11-21; F14 sigue usando un transporte simulado.

| Check | Observed | Evidence |
|---|---|---|
| Logging, redacción y scripts de inspección (I4) | PASS — 13 passed in 0.49s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; ejecución dirigida registrada arriba |
| Suite offline completa | PASS — 99 passed, 6 deselected in 2.18s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log` |
| F14: rate limit/timeout de Telegram sin repetir reparación | PASS histórico con Telegram simulado | `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log` |
| F16: rotación a gzip JSONL legible, UTC y sin secretos | PASS histórico | `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log` |
| F02: aviso real por Telegram con `ok: true` | PASS histórico — 2026-11-21T06:01:38Z | `evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json` |

## Screenshots and log paths

- **Logs:** `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log`; `evidencias/ejecuciones/2026-11-21_integration-tests-verbose.log`.
- **Screenshots:** N/A.
- **Telegram evidence:** `evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`.

Revisión de privacidad: el 2026-12-15 se buscaron patrones de token, secreto,
contraseña, credencial, autorización, recibo y URL en los logs referenciados y
en la evidencia de Telegram; no aparecieron valores sensibles. Queda pendiente la
revisión final del responsable.

## Defense explanation

`notify` envía por consola o Telegram; valida la configuración, trata 429, 5xx,
timeout y errores de conexión como reintentables, los 4xx como permanentes y
exige `ok: true` de Telegram. No registra el token ni la URL. Si el aviso falla,
`handle` no marca `notified` y el worker no hace ACK: el mensaje se reintenta o
va a la DLQ. Un error de comunicación no borra el trabajo.

Hay dos colas distintas. SQS es la cola de trabajo durable entre receiver y
worker: tiene mensajes, `ReceiptHandle`, visibilidad, ACK y DLQ. El `queue.Queue`
de `logging_json` es una cola en memoria del proceso para pasar registros al hilo
que escribe el archivo; no tiene ACK, no sobrevive a la caída del proceso y no se
usa para trabajo de negocio. `logging_json` escribe JSON con `JSONFormatter`,
redacta URLs, firmas y hashes de 64 hex, sanea trazas sin mensajes ni rutas
absolutas y rota a gzip. Una URL privada de Telegram contiene el token del bot;
por eso `_safe_message` la reemplaza por `[REDACTED_URL]` antes de escribir.

Limitaciones conocidas: los logs por paso son parciales; la notificación no es
transaccional con el ledger, de modo que una caída después de que Telegram acepta
y antes de guardar `notified` puede duplicar el aviso. Los tests de F14 usan un
transporte simulado; la evidencia real es el JSON redactado de F02.

## AI assistance

- **Where AI was used:** redacción del borrador, organización de la evidencia y ejecución/verificación de los comandos de prueba el 2026-12-15.
- **What the owner reviewed:** `[PENDING: revisión personal del responsable]`.
- **What remains the owner's responsibility:** revisar el contenido, confirmar los comandos en su entorno, completar la fecha y firmar.

## Sign-off

- **Name or institutional identifier:** Juan Alejandro Rastellini
- **Date:** `[PENDING: fecha de revisión del responsable]`
- **Result:** `[PENDING: ready for defense | needs more evidence]`
