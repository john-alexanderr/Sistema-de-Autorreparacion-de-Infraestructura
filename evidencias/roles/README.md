# Guía de evidencias por rol

El curso define seis roles, identificados como I1 a I6. La asignación actual del
equipo es que Juan Alejandro Rastellini cubre los seis roles (I1–I6). No inventes
nombres, correos ni aprobaciones distintas; completa los datos que falten
únicamente a partir de la guía aprobada del curso.

| Rol | Enfoque del módulo | Enfoque de las evidencias |
|---|---|---|
| I1 Entradas y Excepciones | `receiver.py`, `events.py`, validación y gestión de firmas | Evidencia de rechazo de entradas firmadas y errores HTTP (F04-F07, F13). |
| I2 Mensajería e Inventario Cloud | `sqs.py`, `demo.py` y configuración | Comportamiento de la cola/DLQ, inventario propiedad del grupo y evidencias de conciliación (F01, F08, F10). |
| I3 Webhooks y Reparación | `receiver.py` y `remediation.py` | Aceptación de webhooks y remediación verificada de EC2/S3 (F02-F07). |
| I4 Observabilidad y Comunicación | `notifications.py` y `logging_json.py` | Evidencias de entrega y reintentos de Telegram, y registros rotativos redactados (F02, F14, F16). |
| I5 Integración y Worker | `worker.py`, `state.py` y `sqs.py` | Procesamiento durable, reintentos mediante cambios del tiempo de visibilidad en SQS, recuperación y confirmación (F08-F12). |
| I6 Pruebas y Diagnóstico | Informes de pruebas vinculados con la matriz de verificación | Evidencias sin conexión y de integración para F01-F16. |

## Reglas de carpetas

1. Crea `I1/` a `I6/` a medida que completes la evidencia de cada rol asignado.
   En este equipo los seis roles están asignados a Juan Alejandro Rastellini; no
   crees carpetas para personas sin asignación.
2. Copia `PLANTILLA.md` en cada carpeta asignada y cambia el nombre del archivo
   según el rol; por ejemplo, `I2/evidencia.md`.
3. Limita al mínimo los datos personales. Basta con la etiqueta del rol y un
   identificador institucional; no confirmes documentos de identidad, domicilios,
   teléfonos ni correos privados, salvo que el curso los exija explícitamente.
4. Cada rol conserva sus propios comandos, resultados observados, capturas de
   pantalla, rutas de registros, explicación para la defensa, declaración de
   asistencia de IA y aprobación.
5. No copies en tu carpeta las evidencias de otro rol. Haz referencia al
   artefacto compartido en `ejecuciones/` o `capturas/` y explica tu aporte.

## Notas para la defensa

Cada rol debe poder explicar:

- Qué módulo y filas de verificación corresponden al rol.
- Qué comandos o pruebas se ejecutaron realmente y qué resultados se observaron.
- Por qué el diseño deniega por defecto ante fallos o funciona en modo de solo lectura cuando así lo exige la consigna.
- Qué produjo la asistencia de IA y qué revisó personalmente la persona responsable del rol.
- Qué evidencias son exclusivamente sin conexión y cuáles requirieron el emulador aprobado.

Usa [PLANTILLA.md](PLANTILLA.md) como punto de partida. Consulta el
[índice de evidencias](../README.md) para conocer las reglas de redacción y recopilación.

## Estado de los borradores

El 2026-12-15 se crearon los borradores `I1/evidencia.md` a `I6/evidencia.md`
con los comandos ejecutados, resultados observados y explicación para la
defensa. La revisión personal, la fecha y la firma del responsable siguen
pendientes en cada archivo.
