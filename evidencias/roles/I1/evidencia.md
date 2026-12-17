# Role evidence — I1 Entradas y Excepciones

> Borrador preparado el 2026-12-15 para revisión del responsable. La firma y la
> fecha de aprobación permanecen pendientes.

## Role

- **Course role:** I1 — Entradas y Excepciones
- **Owner:** Juan Alejandro Rastellini (asignación vigente en `evidencias/roles/README.md`)
- **Module scope:** `src/fenix/services/events.py`, `src/fenix/utils/validation.py`, `src/fenix/services/receiver.py` y `src/fenix/utils/crypto.py` (firma compartida con I3); filas F04–F07 y F13.
- **Assignment source:** `evidencias/roles/README.md`; guía del curso, rol 3.2.1 (Entradas y Excepciones).

## Scope and responsibilities

I1 cubre el contrato de entrada firmado y la validación del evento: bytes crudos,
límite de tamaño, firma HMAC, parseo JSON, campos cerrados, `event_type`,
`resource_id`, inventario, tags de pertenencia y versión de esquema. También
cubre los rechazos HTTP de F04–F07 y el rechazo sin aceptación falsa de F13.
La verificación de firma en `crypto.py` se comparte con I3; la publicación en SQS
y la reparación pertenecen a I2/I3/I5.

## Commands executed

Ejecutados desde la raíz del repositorio el 2026-12-15:

```text
./.venv/bin/python -m pytest \
  tests/test_fenix.py::test_signature_failures_return_401_without_publishing \
  tests/test_fenix.py::test_signature_authenticates_raw_bytes_and_rejects_ambiguous_headers \
  tests/test_fenix.py::test_signed_invalid_json_is_400_and_signed_list_is_422 \
  tests/test_fenix.py::test_bad_alias_and_extra_event_fields_return_422_without_publish \
  tests/test_contracts.py -q

./.venv/bin/python -m pytest -m "not integracion" -q
```

## Observed results

El comando dirigido terminó con **20 passed in 1.03s**. La suite offline completa
terminó con **99 passed, 6 deselected in 2.18s**. Los tests de integración de
F13 son evidencia histórica del 2026-11-21 y no se reejecutaron en esta sesión
porque Docker/LocalStack no está disponible.

| Check | Observed | Evidence |
|---|---|---|
| Contratos de validación y firma (I1) | PASS — 20 passed in 1.03s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; ejecución dirigida registrada arriba |
| Suite offline completa | PASS — 99 passed, 6 deselected in 2.18s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log` |
| F04–F07: firma inválida, bytes crudos, JSON/lista y alias/campos extra | PASS histórico — sin publicación SQS | `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log` |
| F13: fallo de SQS sin aceptación falsa | PASS histórico — 503 sin aceptación | `evidencias/ejecuciones/2026-11-21_final-verification.log` |

## Screenshots and log paths

- **Logs:** `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log`; `evidencias/ejecuciones/2026-11-21_final-verification.log`.
- **Screenshots:** N/A.
- **Telegram evidence:** N/A.

Revisión de privacidad: el 2026-12-15 se buscaron patrones de token, secreto,
contraseña, credencial, autorización, recibo y URL en los logs referenciados; no
aparecieron valores sensibles. Queda pendiente la revisión final del responsable.

## Defense explanation

`receiver.webhook` lee los bytes crudos, aplica el límite de 16 KiB, exige una
única cabecera de firma y verifica el HMAC con `crypto.verify` antes de parsear
el JSON. Después llama a `events.validate`, que exige un objeto JSON, exactamente
los campos de `EVENT_FIELDS`, versión 1, identificadores válidos, timestamp UTC,
`simulate_failures` entero entre 0 y 5, `event_type` permitido, alias autorizado e
inventario `ready` con tags de pertenencia correctos. Si falla, devuelve
`ValidationError`; si pasa, devuelve una copia `dict(event)`.

`ttl_seconds` es un helper independiente de validación entre 60 y 600 segundos y
no es un campo del evento; el test nuevo
`test_ttl_seconds_is_a_standalone_helper_and_not_an_event_field` fija esa
separación. En el código actual no hay un llamador de producción para ese helper;
su origen está en la plantilla inicial como validación de un TTL didáctico para
entornos efímeros, no como parte del contrato de eventos. Una lista JSON no es un
evento válido porque `validate`
empieza con `isinstance(event, dict)`: el webhook responde 422 sin publicar. El
worker vuelve a llamar a `validate(evento, inventario)` en `remediation.handle`
antes de cualquier efecto, porque SQS puede entregar un mensaje corrupto enviado
directo o el inventario puede haber cambiado.

Estado del contrato: el inventario debe declarar `status` con valor `ready`; un
registro sin ese campo o con otro estado se rechaza en `events.validate`. El
endurecimiento se agregó en `2761ccf` y está cubierto por
`tests/test_contracts.py::test_event_contract_rejects_inventory_without_status`.
La evidencia de integración de F13 es histórica.

## AI assistance

- **Where AI was used:** redacción del borrador, organización de la evidencia y ejecución/verificación de los comandos de prueba el 2026-12-15.
- **What the owner reviewed:** `[PENDING: revisión personal del responsable]`.
- **What remains the owner's responsibility:** revisar el contenido, confirmar los comandos en su entorno, completar la fecha y firmar.

## Sign-off

- **Name or institutional identifier:** Juan Alejandro Rastellini
- **Date:** `[PENDING: fecha de revisión del responsable]`
- **Result:** `[PENDING: ready for defense | needs more evidence]`
