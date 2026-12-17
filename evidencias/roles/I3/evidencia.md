# Role evidence — I3 Webhooks y Reparación

> Borrador preparado el 2026-12-15 para revisión del responsable. La firma y la
> fecha de aprobación permanecen pendientes.

## Role

- **Course role:** I3 — Webhooks y Reparación
- **Owner:** Juan Alejandro Rastellini (asignación vigente en `evidencias/roles/README.md`)
- **Module scope:** `src/fenix/services/receiver.py`, `src/fenix/utils/crypto.py` y `src/fenix/services/remediation.py`; filas F02–F07. La firma del webhook se comparte con I1; la orquestación durable y el ACK se comparten con I5; los avisos se comparten con I4.
- **Assignment source:** `evidencias/roles/README.md`; guía del curso, rol 3.2.3 (Webhooks y Reparación).

## Scope and responsibilities

I3 cubre la aceptación de webhooks firmados, la verificación HMAC sobre bytes
crudos, los rechazos HTTP y la reparación convergente de EC2 y S3. La
configuración inicial de los recursos pertenece a I2 y la persistencia durable
del ledger a I5. La evidencia de F02/F03 es de integración y la de F04–F07 es
offline; el commit `d44fec8` agrega cobertura offline de las ramas de reparación.

## Commands executed

Ejecutados desde la raíz del repositorio el 2026-12-15:

```text
./.venv/bin/python -m pytest tests/test_remediation.py \
  tests/test_fenix.py::test_signature_failures_return_401_without_publishing -q

./.venv/bin/python -m pytest -m "not integracion" -q
```

No se ejecutó la suite de integración en esta sesión. La referencia histórica
del 2026-11-21 está en los logs de ejecución y en la matriz.

## Observed results

El comando dirigido terminó con **23 passed in 1.03s**. La suite offline completa
terminó con **99 passed, 6 deselected in 2.18s**. El commit `d44fec8` incorpora
`tests/test_remediation.py` con 19 tests nuevos sobre `_repair_bucket`,
`_repair_instance` y crash-resume S3.

| Check | Observed | Evidence |
|---|---|---|
| Reparación S3/EC2 y firma inválida (I3) | PASS — 23 passed in 1.03s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; ejecución dirigida registrada arriba |
| Suite offline completa | PASS — 99 passed, 6 deselected in 2.18s el 2026-12-15 | `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log` |
| F02: reparación EC2, ledger y ACK real | PASS histórico — no reejecutado | `evidencias/ejecuciones/2026-11-21_integration-tests-verbose.log` |
| F03: reparación de bucket preservando tags ajenos | PASS histórico — no reejecutado | `evidencias/ejecuciones/2026-11-21_final-verification.log` |
| F04–F07: rechazos de firma, JSON/lista, alias y campos extra | PASS histórico | `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log` |

## Screenshots and log paths

- **Logs:** `evidencias/ejecuciones/2026-12-15_offline-tests-remediation.log`; `evidencias/ejecuciones/2026-11-21_offline-tests-verbose.log`; `evidencias/ejecuciones/2026-11-21_final-verification.log`; `evidencias/ejecuciones/2026-11-21_integration-tests-verbose.log`.
- **Screenshots:** N/A.
- **Telegram evidence:** N/A.

Revisión de privacidad: el 2026-12-15 se buscaron patrones de token, secreto,
contraseña, credencial, autorización, recibo y URL en los logs referenciados; no
aparecieron valores sensibles. Queda pendiente la revisión final del responsable.

## Defense explanation

`verify` valida el encabezado con formato estricto `t=<unix>,v1=<hex>`, una
ventana de 300 segundos y HMAC con `hmac.compare_digest`. El webhook responde 401
si la firma es inválida, 400 si el JSON es inválido, 422 si el evento no cumple
el contrato y 503 si SQS no está disponible; solo devuelve aceptación después de
publicar. `repair` despacha a `_repair_instance` o `_repair_bucket`.

`_repair_instance` solo inicia una instancia `stopped` y luego verifica que quede
`running`; si ya está `running` devuelve `already_ok` sin llamar a
`start_instances`; si queda `pending` o vuelve a `stopped`, es reintentable; si
entra en un estado inesperado, es permanente. Se usa `start`, no `reboot`:
reiniciar una instancia que ya corre no es convergente y puede repetir efectos.
`_repair_bucket` lee los tags, verifica pertenencia, mezcla las tags esperadas
conservando las no relacionadas, escribe solo si hubo cambios y vuelve a leer para
verificar. Un conflicto de tag o más de 50 tags es permanente; `NoSuchTagSet` no
se interpreta como “bucket libre”, sino como imposibilidad de verificar
pertenencia.

Limitaciones conocidas: la cobertura offline de reparación es nueva en
`d44fec8`, pero la integración F02/F03 no se reejecutó; el estado del ledger y el
ACK pertenecen a I5.

## AI assistance

- **Where AI was used:** redacción del borrador, organización de la evidencia y ejecución/verificación de los comandos de prueba el 2026-12-15.
- **What the owner reviewed:** `[PENDING: revisión personal del responsable]`.
- **What remains the owner's responsibility:** revisar el contenido, confirmar los comandos en su entorno, completar la fecha y firmar.

## Sign-off

- **Name or institutional identifier:** Juan Alejandro Rastellini
- **Date:** `[PENDING: fecha de revisión del responsable]`
- **Result:** `[PENDING: ready for defense | needs more evidence]`
