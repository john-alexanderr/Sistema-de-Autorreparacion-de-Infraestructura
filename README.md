# Fénix: autorreparación local de infraestructura

<p align="center">
  <a href="https://drive.google.com/drive/u/3/folders/1mXls_MVoQLPhjPhOenVS-MUtHWAyVb6I">
    <img src="https://img.shields.io/badge/Abrir_carpeta_de_evidencias-Google_Drive-1a73e8?style=for-the-badge&logo=googledrive&logoColor=white" alt="Abrir carpeta de evidencias en Google Drive">
  </a>
</p>

Fénix recibe eventos de infraestructura autenticados, los valida frente a un inventario propiedad del grupo, repara un recurso autorizado de LocalStack, registra el progreso y envía una notificación por Telegram. Es un laboratorio académico, no un controlador de nube de producción ni un sistema con garantía de procesamiento exactamente una vez.

Material de exposición en GitHub Pages: [la historia de un dato que no se pierde nunca](https://john-alexanderr.github.io/Sistema-de-Autorreparacion-de-Infraestructura/historia.html).

## Inicio rápido: clonar y probar en terminal

Estas instrucciones son para WSL2, Linux o macOS y se ejecutan desde la raíz del repositorio.

### 1. Clonar e instalar

```bash
git clone https://github.com/john-alexanderr/Sistema-de-Autorreparacion-de-Infraestructura.git
cd Sistema-de-Autorreparacion-de-Infraestructura
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
```

### 2. Probar sin Docker, sin LocalStack y sin Telegram

```bash
python -m pytest -m "not integracion" -q
```

Resultado esperado: `119 passed, 6 deselected`. Esta suite no necesita credenciales ni servicios externos; cubre contratos, CLI, webhook, ledger, logging, DLQ, `inject_fault` y un stub de notificaciones con dobles de prueba.

### 3. Demo completa en terminal con LocalStack

Requisitos adicionales: Docker Desktop iniciado (en WSL2) y la imagen y `LOCALSTACK_AUTH_TOKEN` aprobados para el curso. Para esta demo manual dejá `NOTIFY_PROVIDER=console`, así no dependés de Telegram.

1. Creá y completá el archivo local de entorno:

   ```bash
   cp .env.example .env
   ```

   Editá `.env` y definí `WEBHOOK_SECRET` (mínimo 16 caracteres; por ejemplo, generá uno con `openssl rand -hex 24`), `LOCALSTACK_AUTH_TOKEN` (el token de la cátedra) y `LOCALSTACK_IMAGE` (la imagen aprobada; la última corrida de referencia usó `localstack/localstack:2026.10`). Dejá `NOTIFY_PROVIDER=console` y las credenciales ficticias `test` de AWS tal como están.

2. Iniciá LocalStack y esperá a que responda:

   ```bash
   docker compose up -d localstack
   curl -fsS http://localhost:4566/_localstack/health
   ```

   Repetí el `curl` hasta que el JSON muestre `sqs`, `s3` y `ec2` en `"running"`. Si el contenedor no levanta, revisá `docker compose logs --tail=50 localstack`.

3. Inicializá las colas y los recursos de demostración:

   ```bash
   python -m fenix.cli init-queues
   python -m fenix.cli setup-demo
   ```

4. Abrí dos terminales nuevas, activá `.venv` en cada una e iniciá el receptor y el worker:

   ```bash
   # Terminal 1: receptor HTTP
   source .venv/bin/activate
   uvicorn fenix.services.receiver:app --host 127.0.0.1 --port 8000
   ```

   ```bash
   # Terminal 2: worker de SQS
   source .venv/bin/activate
   python -m fenix.cli worker
   ```

5. En una tercera terminal, simulá la falla y enviá el evento nominal:

   ```bash
   source .venv/bin/activate
   python -m fenix.cli fault node-01
   python scripts/inspect_resources.py   # Debe mostrar la EC2 en state=stopped
   python -m fenix.cli send examples/node-event.json
   sleep 2
   python scripts/inspect_resources.py   # Debe mostrar state=running y Verdict: OK
   python -m json.tool data/events.json  # Buscá evt-node-001 con status=complete
   ```

   Si repetís la demo, usá un `event_id` nuevo (copiá `examples/node-event.json` a `/tmp` y cambialo) para que el ledger lo trate como otro evento.

6. Probá la DLQ con un evento que falla siempre:

   ```bash
   python - <<'PY'
   import json

   with open("examples/node-event.json", encoding="utf-8") as source:
       event = json.load(source)
   event["event_id"] = "evt-dlq-demo-001"
   event["simulate_failures"] = 5
   with open("/tmp/fenix-dlq.json", "w", encoding="utf-8") as target:
       json.dump(event, target)
   PY
   python -m fenix.cli send /tmp/fenix-dlq.json
   ```

   Esperá a que el worker agote los 3 intentos (unos 20–30 segundos) y leé la DLQ sin borrar el mensaje:

   ```bash
   python scripts/check_dlq.py --peek --require-message
   ```

   El comando debe terminar con `Verdict: True` y un `ApproximateReceiveCount` mayor que 3: cada lectura `--peek` lo incrementa en uno sin eliminar el mensaje (la corrida del 2026-12-18 observó 4, 5 y 6). Si todavía no hay mensaje, esperá unos segundos y repetí el comando.

7. Detené el laboratorio: `Ctrl+C` en las terminales del worker y del receptor, y luego en la terminal operadora:

   ```bash
   docker compose down
   ```

   `data/` y `logs/` quedan solo en tu copia local y están ignorados por Git. Para otra sesión, levantá LocalStack, ejecutá `init-queues` y `setup-demo`, y usá eventos con `event_id` nuevos. No borres `data/` mientras existan recursos del inventario.

### 4. Pruebas de integración con LocalStack (opcional)

Requieren aprobación expresa de la cátedra. Con LocalStack levantado y el `.env` configurado:

```bash
FENIX_CATEDRA_APPROVED=1 FENIX_RUN_LOCALSTACK=1 python -m pytest -m integracion -v
```

Las pruebas crean recursos con grupos únicos `it-...`, los eliminan al terminar y no envían mensajes reales de Telegram.

## Responsabilidades del equipo y del curso

La asignación actual del equipo es que Juan Alejandro Rastellini cubre los seis roles (I1–I6); el nombre y el correo de la segunda persona siguen pendientes.

| Integrante del equipo | Correo electrónico | Estado |
|---|---|---|
| `JUAN ALEJANDRO RASTELLINI` | `juanrastellini90@gmail.com` | asignado a I1–I6 |

| Rol obligatorio del curso | Enfoque del módulo y resumen de evidencias | Persona responsable |
|---|---|---|
| I1 Entradas y Excepciones | `receiver.py`, `events.py`, validación y gestión de firmas; rechazo de entradas firmadas y evidencia de errores HTTP (F04–F07, F13). | `JUAN ALEJANDRO RASTELLINI` |
| I2 Mensajería e Inventario Cloud | `sqs.py`, `demo.py` y configuración; comportamiento de la cola/DLQ, inventario propiedad del grupo y evidencias de conciliación (F01, F08, F10). | `JUAN ALEJANDRO RASTELLINI` |
| I3 Webhooks y Reparación | Aceptación de webhooks y remediación verificada de EC2/S3 en `receiver.py` y `remediation.py` (F02–F07). | `JUAN ALEJANDRO RASTELLINI` |
| I4 Observabilidad y Comunicación | Evidencias de entrega y reintentos de Telegram, y registros rotativos con datos redactados en `notifications.py` y `logging_json.py` (F02, F14, F16). | `JUAN ALEJANDRO RASTELLINI` |
| I5 Integración y Worker | Procesamiento durable, reintentos mediante cambios del tiempo de visibilidad en SQS, recuperación y confirmación en `worker.py`, `state.py` y `sqs.py` (F08–F12). | `JUAN ALEJANDRO RASTELLINI` |
| I6 Pruebas y Diagnóstico | Informes de pruebas y evidencias de diagnóstico vinculados con la matriz de verificación (F01–F16), diferenciando los resultados sin conexión de la ejecución de integración de referencia. | `JUAN ALEJANDRO RASTELLINI` |

## Requisitos previos

- Python 3.12.3 es la versión objetivo seleccionada por el equipo del proyecto y está verificada en el entorno `.venv` de esta copia.
- Docker Desktop con su motor WSL2, Docker Compose y la imagen y configuración de autorización de LocalStack aprobadas para el curso.
- Un bot y un chat de Telegram configurados por el equipo fuera del control de versiones.
- La guía aprobada del curso y las reglas para nombrar recursos.

`requirements.txt` declara las dependencias directas; `requirements-lock.txt` registra las versiones de paquetes instaladas en el entorno `.venv` verificado con Python 3.12.3, incluida una referencia portable al proyecto editable (`-e .`). El archivo de bloqueo no usa una ruta específica de una máquina. No uses una imagen de LocalStack no aprobada ni copies un token de autorización de ejemplo en un artefacto compartido. El cliente del SDK de AWS rechaza los endpoints que no sean el puerto de loopback 4566 y requiere credenciales ficticias de LocalStack proporcionadas mediante el entorno.

## Instalación desde una copia limpia

1. Crea y activa un entorno virtual:

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   python --version  # Must report Python 3.12.3
   python -m pip install -r requirements-lock.txt
   ```

2. Crea el archivo local de entorno, que está ignorado por el control de versiones, e introduce solo la configuración local aprobada para el curso:

   ```bash
   cp .env.example .env
   ```

    Los nombres de variables obligatorios o admitidos son `AWS_ENDPOINT_URL`, `AWS_DEFAULT_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `GROUP_ID`, `QUEUE_PREFIX`, `WEBHOOK_SECRET`, `NOTIFY_PROVIDER`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `LOCALSTACK_IMAGE` y `LOCALSTACK_AUTH_TOKEN`. Define tanto `AWS_ACCESS_KEY_ID` como `AWS_SECRET_ACCESS_KEY` exactamente en `test`; se rechazan otros valores. Nunca uses credenciales reales de AWS; el cliente proporciona explícitamente estos valores a Boto3 y no usa perfiles ni cadenas de credenciales de AWS. Aquí no se documenta ningún valor.

3. Después de confirmar la imagen y el token aprobados para el curso, inicia el emulador local:

   ```bash
   docker compose up -d localstack
   ```

4. Inicializa las colas y los recursos de demostración etiquetados del grupo:

   ```bash
   python -m fenix.cli init-queues
   python -m fenix.cli setup-demo
   ```

5. Inicia el receptor y el worker en terminales separados:

   ```bash
   uvicorn fenix.services.receiver:app --host 127.0.0.1 --port 8000
   python -m fenix.cli worker
   ```

Estos comandos describen el flujo de configuración manual. La ejecución más reciente de integración con pytest y activación explícita sí llamó al endpoint local aprobado de LocalStack; los comandos de configuración anteriores no constituyen evidencia de esa ejecución. No se realizaron llamadas a AWS. La evidencia redactada de un envío real a Telegram está en `evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`.

## Flujo de eventos

```mermaid
flowchart LR
    S[Signed event sender] --> R[FastAPI receiver]
    R --> V[HMAC, JSON, schema, inventory validation]
    V -->|valid| Q[(SQS standard work queue)]
    Q --> W[Single-message worker]
    W --> L[(Atomic per-event JSON ledger)]
    W --> C[Convergent EC2 or S3 repair]
    C --> L
    L --> T[Telegram sendMessage]
    T --> L
    L -->|repair and notification durably complete| A[Delete with current ReceiptHandle]
    W -->|failure: keep message, change visibility| Q
    Q -->|maxReceiveCount reached| D[(SQS dead-letter queue)]
```

## Contrato del webhook

El receptor acepta `POST /webhook` con el formato exacto de encabezado que aparece a continuación. La firma es HMAC-SHA256 sobre los bytes ASCII de la marca de tiempo, un punto y los bytes originales del cuerpo. La marca de tiempo debe estar dentro de un intervalo de 300 segundos. Los encabezados de firma duplicados o ambiguos se rechazan antes de analizar el JSON.

```text
X-Webhook-Signature: t=<epoch>,v1=<64 hexadecimal characters>
```

El cuerpo está limitado a 16 KiB y debe ser un objeto JSON cerrado con exactamente estos campos:

```json
{
  "schema_version": 1,
  "event_id": "evt-node-001",
  "event_type": "instance.stopped",
  "resource_id": "node-01",
  "occurred_at": "2026-10-22T18:00:00Z",
  "simulate_failures": 0
}
```

`event_id` y `resource_id` deben coincidir con `[a-z0-9-]{3,32}`. Los únicos tipos de evento son `instance.stopped` para `node-01` y `bucket.tags_missing` para `bucket-01`. `simulate_failures` es un entero entre 0 y 5; los valores booleanos no son válidos. Las marcas de tiempo deben indicar explícitamente UTC (`Z` o `+00:00`). La solicitud no puede incluir identificadores de recursos ni destinos de nube.

| Estado HTTP | Significado |
|---|---|
| `202` | SQS confirmó el envío; el cuerpo contiene `status`, `event_id` y `message_id`. |
| `400` | El cuerpo firmado no es UTF-8 o JSON válido. |
| `401` | La firma falta, está mal formada, duplicada, no es válida o está fuera de la ventana de tiempo. |
| `413` | El cuerpo supera los 16 KiB. |
| `422` | El JSON es válido, pero incumple el contrato del evento o del inventario. |
| `503` | El inventario o SQS no están disponibles; el receptor no afirma haber aceptado el evento. |

## Inventario de recursos

`data/inventory.json` usa como claves los alias de evento. Cada recurso guarda su identificador de nube bajo la única clave canónica `id`; los eventos del webhook siguen incluyendo únicamente `node-01` o `bucket-01` en `resource_id`.

El inventario siguiente es solo un ejemplo sintético de documentación. Sus alias,
valores de grupo y etiquetas e identificadores de nube son ilustrativos; no son
valores reales de cuentas ni de recursos.

```json
{
  "node-01": {
    "type": "ec2",
    "group_id": "grupo-01",
    "id": "i-0123456789abcdef0",
    "security_group_id": "sg-0123456789abcdef0",
    "expected_tags": {
      "ManagedBy": "ppa2",
      "Project": "fenix",
      "GroupId": "grupo-01",
      "Owner": "grupo-01",
      "Name": "fenix-grupo-01-node"
    },
    "status": "ready"
  },
  "bucket-01": {
    "type": "s3",
    "group_id": "grupo-01",
    "id": "fenix-grupo-01-demo",
    "expected_tags": {
      "ManagedBy": "ppa2",
      "Project": "fenix",
      "GroupId": "grupo-01",
      "Owner": "grupo-01"
    },
    "status": "ready"
  }
}
```

Para operar, cada recurso del inventario debe incluir `status` con valor `ready`; un registro sin ese campo o con otro estado se rechaza. El comando de configuración guarda ese estado junto con `group_id`, y puede conservar metadatos de aprovisionamiento como `image_id` y `client_token` de EC2, y `security_group_expected_tags`. El receptor resuelve el alias mediante este inventario y no acepta un identificador de nube en el webhook.

## Escritor único y recuperación de LocalStack

Ejecuta un solo proceso que escriba en un directorio `data/` determinado. Los archivos de estado se reemplazan de forma atómica, pero el proyecto no proporciona bloqueo entre procesos ni transacciones. Detén el worker antes de ejecutar una operación de CLI o hacer una edición manual que modifique un manifiesto. Nunca elimines `data/` mientras sigan existiendo recursos propiedad del inventario; el inventario es el registro de pertenencia necesario para una conciliación segura.

Después de un reinicio aprobado de LocalStack, considera obsoletos todos los ID de nube guardados previamente:

1. Detén el worker de Fénix y cualquier otro proceso que pueda escribir en `data/`. Conserva `data/` intacto.
2. Reinicia únicamente el entorno de LocalStack aprobado para el curso, siguiendo el procedimiento establecido. No uses credenciales reales de AWS ni elimines el inventario de Fénix como atajo para reiniciar.
3. Concilia con `python -m fenix.cli setup-demo`. La configuración vuelve a consultar el grupo de seguridad y la instancia mediante las etiquetas de pertenencia del grupo y, cuando está disponible, el `ClientToken` anterior de EC2 (incluido el token heredado estable); no usa un ID guardado de instancia o grupo de seguridad como prueba de pertenencia. Si la imagen mock anterior ya no está disponible, la configuración selecciona una imagen mock disponible y no reutiliza un token de idempotencia con parámetros de lanzamiento distintos. La imagen y el token seleccionados se guardan antes del lanzamiento, y el ID canónico devuelto para la instancia se guarda antes de la llamada posterior de verificación. Los recursos existentes solo se adoptan después de verificar sus etiquetas de pertenencia.
4. Verifica con Boto3 el inventario conciliado antes de iniciar el worker:

   ```bash
   python - <<'PY'
   from fenix.config.settings import client
   from fenix.utils.state import load

   inventory = load("data/inventory.json")
   node = inventory["node-01"]
   bucket = inventory["bucket-01"]
   assert node["status"] == bucket["status"] == "ready"

   ec2 = client("ec2")
   response = ec2.describe_instances(InstanceIds=[node["id"]])
   instances = [
       instance
       for reservation in response.get("Reservations", [])
       for instance in reservation.get("Instances", [])
   ]
   assert len(instances) == 1 and instances[0]["InstanceId"] == node["id"]
   instance_tags = {tag["Key"]: tag["Value"] for tag in instances[0].get("Tags", [])}
   assert all(instance_tags.get(key) == value for key, value in node["expected_tags"].items())
   assert node["security_group_id"] in {
       group["GroupId"] for group in instances[0].get("SecurityGroups", [])
   }

   group = ec2.describe_security_groups(GroupIds=[node["security_group_id"]])["SecurityGroups"]
   assert len(group) == 1
   group_tags = {tag["Key"]: tag["Value"] for tag in group[0].get("Tags", [])}
   assert all(
       group_tags.get(key) == value
       for key, value in node["security_group_expected_tags"].items()
   )

   s3 = client("s3")
   bucket_tags = {
       tag["Key"]: tag["Value"]
       for tag in s3.get_bucket_tagging(Bucket=bucket["id"]).get("TagSet", [])
   }
   assert all(bucket_tags.get(key) == value for key, value in bucket["expected_tags"].items())
   print("Boto3 ownership and inventory verification passed")
   PY
   ```

`cloud_support.create_instance` se usa después del punto de control de imagen y token; `setup-demo` conserva el ID devuelto y realiza las verificaciones finales mediante una nueva lectura. Las otras recetas no se usan intencionalmente para los flujos completos de recursos: `create_group` no concilia nombres duplicados con las etiquetas de pertenencia, `create_bucket` combina la creación y el etiquetado, por lo que no puede conservar los puntos de control anteriores y posteriores a la creación, y `mock_inputs` no filtra las imágenes mock disponibles en ese momento. El flujo de configuración mantiene la secuencia directa de EC2/S3 con verificación de pertenencia cuando se requieren esos puntos de control.

## Latencia observada del webhook

Después de que SQS confirma la publicación, el receptor registra `latency_ms`, medido con un reloj monotónico desde la entrada al controlador de solicitudes hasta la confirmación del envío. Es un valor observado, no un objetivo estricto de éxito de `<100 ms`. Registra la medición real y su evidencia durante la ejecución aprobada de LocalStack; este repositorio no afirma contar con una medición de latencia de LocalStack.

## CLI y escenarios de fallos

| Comando | Propósito |
|---|---|
| `python -m fenix.cli init-queues` | Asegurar que existan la cola estándar de trabajo y la DLQ, y conciliar sus atributos. |
| `python -m fenix.cli setup-demo` | Conciliar los recursos EC2 y S3 etiquetados del grupo actual, registrar el ID de la imagen mock seleccionada y guardar `data/inventory.json`. |
| `python -m fenix.cli fault node-01` | Detener únicamente la instancia EC2 propiedad del inventario. |
| `python -m fenix.cli fault bucket-01` | Quitar únicamente la etiqueta `Owner` del bucket propiedad del inventario. |
| `python -m fenix.cli send examples/node-event.json` | Firmar los bytes exactos del archivo y enviar la solicitud al webhook. |
| `python -m fenix.cli worker --once` | Consultar una vez y procesar como máximo un lote recibido; es útil para una verificación controlada. |
| `python -m fenix.cli worker` | Ejecutar el worker hasta interrumpirlo con Ctrl+C. |

### Herramientas de diagnóstico de solo lectura

Estos scripts comparan lo que el sistema afirma contra lo que realmente existe en LocalStack. Nunca crean, modifican ni eliminan recursos; son los testigos independientes de la demostración. Ambos aceptan `--json` para guardar evidencia y devuelven un código de salida distinto de cero cuando la verificación no se cumple.

| Comando | Propósito | Salida clave |
|---|---|---|
| `python scripts/inspect_resources.py` | Comparar `data/inventory.json` contra la instancia EC2, el bucket S3 y el grupo de seguridad reales del grupo, verificando sus etiquetas de pertenencia. | `state=stopped` antes de una falla, `state=running` después de la reparación; `ownership_ok` y `Verdict: OK/FAILED`. |
| `python scripts/check_dlq.py` | Auditar la cola de trabajo y la DLQ: redirección hacia la DLQ correcta, `maxReceiveCount=3`, tiempo de visibilidad y períodos de retención sin redrive anidado en la DLQ. | `maxReceiveCount is 3`, `targets DLQ`, contadores aproximados y `Verdict: True/False`. |
| `python scripts/check_dlq.py --peek --require-message` | Leer un mensaje de la DLQ sin eliminarlo (`VisibilityTimeout=0`) y exigir que haya uno disponible; falla si la DLQ está vacía. Muestra solo metadatos seguros y nunca el cuerpo del mensaje. | Cada `--peek` con `VisibilityTimeout=0` no elimina el mensaje e incrementa `ApproximateReceiveCount` en uno; la captura del 2026-12-18 observó 4, 5 y 6 con el mensaje aún visible. `Verdict: False` si no hay mensaje. |

En la demostración, `fault` rompe el recurso, `inspect_resources.py` prueba que estaba roto y que quedó reparado, y `check_dlq.py --peek --require-message` prueba que un mensaje fallido llega a la DLQ sin perderse. La lectura real de la DLQ quedó capturada el 2026-12-18 en `evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.log` y `evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.json`; el mensaje siguió visible después de varias lecturas `--peek`. Los registros históricos de configuración de colas y recursos siguen siendo `evidencias/ejecuciones/2026-11-21_check-dlq.log` y `evidencias/ejecuciones/2026-11-21_inspect-resources.log`.

El adaptador de notificaciones por consola es solo para desarrollo. La evidencia redactada de un envío real con el adaptador de Telegram quedó capturada en `evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`; no incluye el token, el ID del chat ni el contenido del mensaje.

## Decisiones sobre reintentos, DLQ e idempotencia

- El tipo de cola es estándar, con un tiempo de visibilidad de 45 segundos, sondeo prolongado de 10 segundos, un mensaje por recepción y `maxReceiveCount=3` en la política de redirección.
- Ante un fallo, el worker conserva el mensaje original y cambia su visibilidad usando el identificador de recepción vigente. Los retrasos son `min(30, 2 ** ApproximateReceiveCount)`; `Retry-After` de Telegram puede aumentar el retraso, con un máximo de 30 segundos. El worker nunca vuelve a publicar un reintento.
- Un mensaje problemático no se confirma. SQS, no un bucle de reintentos de la aplicación, lo mueve a la DLQ después de las recepciones configuradas. No se garantiza un plazo exacto de reloj.
- `data/events.json` se reemplaza de forma atómica y almacena el contenido del evento, el número de intentos, la etapa y el resultado de la reparación, el estado de la notificación, el estado general y el contenido en conflicto. Si se repite un `event_id` con contenido distinto, se conserva el primer contenido, se registra el conflicto, no se repara el evento en conflicto y este queda sin confirmar para que SQS lo gestione mediante la DLQ.
- Las etapas de reparación y notificación completadas se reanudan en vez de repetirse cuando su estado es durable. Un fallo después de que un proveedor acepte una notificación, pero antes de que el registro la guarde, todavía puede producir un duplicado. JSON, las API de nube, Telegram y SQS no comparten una transacción; no se afirma que el procesamiento sea exactamente una vez.
- La reparación de EC2 solo inicia una instancia detenida, nunca la reinicia y verifica que esté `running`. La reparación de S3 combina las etiquetas esperadas, conserva las no relacionadas, escribe solo después de comprobar la pertenencia y vuelve a leer las etiquetas para verificarlas.

## Matriz de verificación

El conjunto de pruebas sin conexión aprobó 119 pruebas y la ejecución de integración de referencia aprobó los seis escenarios con LocalStack, para un total de 125 pruebas. No se realizaron llamadas a AWS; en las pruebas, F02 usó un transporte de Telegram simulado y el envío real de Telegram quedó capturado por separado en la [evidencia redactada de Telegram](evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json).
La ejecución sin conexión actual está en [2026-12-18_pruebas-diagnostico-offline.log](evidencias/ejecuciones/2026-12-18_pruebas-diagnostico-offline.log). La matriz completa F01–F16, con el comando, la evidencia y el responsable de cada fila, está en [evidencias/matriz-verificacion.md](evidencias/matriz-verificacion.md); todas las filas están en PASS y conserva los registros de integración del 2026-11-21. El registro de funciones probadas y la separación entre logs de la aplicación y consultas Boto3 están en [evidencias/registro-funciones-probadas.md](evidencias/registro-funciones-probadas.md).

Un suplemento del 2026-12-18 con LocalStack (imagen aprobada `localstack/localstack:2026.10`) agregó evidencia nominal y de fallo: [2026-12-18_F02-log-nominal.json](evidencias/ejecuciones/2026-12-18_F02-log-nominal.json), [2026-12-18_F02-inspect-resources.json](evidencias/ejecuciones/2026-12-18_F02-inspect-resources.json), [2026-12-18_F10-log-fallo.json](evidencias/ejecuciones/2026-12-18_F10-log-fallo.json), las capturas de `--peek` [2026-12-18_F10-check-dlq-peek.log](evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.log) y [.json](evidencias/ejecuciones/2026-12-18_F10-check-dlq-peek.json), los archivos gzip de F16 [part1](evidencias/ejecuciones/2026-12-18_F16-log-history-part1.jsonl.gz) y [part2](evidencias/ejecuciones/2026-12-18_F16-log-history-part2.jsonl.gz) con su [verificación](evidencias/ejecuciones/2026-12-18_F16-gzip-rotation.log), y el [registro de limpieza](evidencias/ejecuciones/2026-12-18_cleanup.log). La reejecución de F10 del 2026-12-18 con verificación Boto3 de la DLQ real quedó en [2026-12-18_F10-repro-dlq.log](evidencias/ejecuciones/2026-12-18_F10-repro-dlq.log); el log de la aplicación (`F10-log-fallo.json`) se distingue de esa consulta independiente en [evidencias/registro-funciones-probadas.md](evidencias/registro-funciones-probadas.md).

### Instantánea verificada

- Entorno: Python 3.12.3 en `.venv`; versión objetivo del equipo seleccionada y verificada. Falta confirmar el entorno de la segunda persona.
- Comando sin conexión: `./.venv/bin/python -m pytest -m "not integracion" -q` — **119 passed, 6 `integracion` tests deselected in 3.26s**.
- Comando de LocalStack con activación explícita: `./.venv/bin/python -m pytest -m "integracion" -q --tb=short` — **6 passed** (ejecución de referencia del 2026-11-21, con la configuración de LocalStack aprobada y la activación del curso para ese proceso).
- `./.venv/bin/python -m pip check` informó `No broken requirements found.`; `git diff --check` se aprobó.
- Se aprobó la aserción de origen de importaciones locales para la copia actual.
- No se realizaron llamadas a AWS; F02 usó un transporte de Telegram simulado y el envío real de Telegram se capturó por separado en la [evidencia redactada de Telegram](evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json).
- Un análisis no encontró marcadores `TODO` ni `NotImplementedError` en Python.

Las 119 pruebas sin conexión aprobadas incluyen controles de cumplimiento del repositorio, comprobaciones explícitas de configuración de credenciales locales, pruebas de límites de CLI y bytes sin procesar, el contrato de `ttl_seconds` como helper independiente, cobertura del vaciado de registros en cola, gestión de reintentos de Telegram, recuperación de ventanas de fallo, gestión de `ClientError` de ACK/visibilidad del worker, trazas saneadas de excepciones en los registros JSON, el veredicto estricto de `check_dlq`, puntos de control del inventario de configuración, conciliación tras reinicios, cobertura de las ramas de reparación de EC2 y S3 (pertenencia, fusión de etiquetas, límite de etiquetas, no convergencia y reanudación del bucket S3 tras un fallo de punto de control), rechazo de credenciales de AWS no ficticias y el contrato de inventario con `status: ready` explícito. La revisión de Pruebas y Diagnóstico sumó 18 pruebas offline en `tests/test_fenix.py` y `tests/test_localstack_integration.py`: ramas de `demo.inject_fault` para EC2/S3 (alias, estado, pertenencia, idempotencia y polling acotado), un stub `tests/stubs.py` que simula 429 y fallo permanente de `notifications.notify` sin HTTP real, y dos guardas de limpieza que impiden borrar colas o recursos de otro grupo. El conjunto de LocalStack con activación explícita aprobó F01, F02, F03, F08, F10 y la parte de F13 correspondiente a LocalStack. La evidencia del envío real a Telegram está capturada en `evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`; las evidencias de cada rol y de la defensa del curso siguen pendientes.

`tests/test_compliance.py` comprueba los patrones de excepciones y bloques `finally` prohibidos por la consigna; `tests/test_cli.py` comprueba el rechazo anticipado de argumentos, los bytes exactos del archivo firmado y la limpieza del listener; `tests/test_logging.py` verifica que los registros en cola se vacíen al detener el listener y que la traza saneada no exponga mensajes, argumentos ni rutas absolutas; `tests/test_inspection_scripts.py` comprueba que `check_dlq --require-message` sea opt-in y falle con la DLQ vacía; `tests/test_remediation.py` cubre sin conexión las ramas de `_repair_bucket` y `_repair_instance`, y la convergencia del bucket S3 cuando falla el guardado del punto de control del registro. La prueba de integración F01 con activación explícita comprueba que la cola de trabajo apunte a la DLQ configurada, use `maxReceiveCount=3` y que la DLQ no tenga una política de redirección anidada; se aprobó en la ejecución de integración.

Para activar las pruebas de integración, primero prepara la configuración aprobada del emulador local; luego define `FENIX_CATEDRA_APPROVED` y `FENIX_RUN_LOCALSTACK` en el entorno de pruebas. La ejecución más reciente con activación explícita aprobó los seis escenarios de integración. Las pruebas crean recursos para grupos únicos `it-...` y solo limpian los recursos cuyas etiquetas de pertenencia coinciden con el grupo generado. No envían mensajes reales por Telegram.

## Limitaciones y limpieza

- El registro usa el reemplazo atómico de archivos, no una transacción entre servicios, un bloqueo de procesos ni un protocolo de procesamiento exactamente una vez. Ejecuta un solo proceso worker por directorio de datos del proyecto.
- La remediación en la nube y el comportamiento de las colas se limitan al puerto de loopback 4566. No se admiten endpoints ni credenciales de cuentas de AWS.
- La conciliación de recursos depende de la compatibilidad de LocalStack con imágenes mock y VPC de EC2, y de la versión del emulador aprobada para el curso; se aprobaron los escenarios locales de integración, pero esto no verifica el comportamiento con servicios de nube reales.
- La entrega de Telegram no es transaccional con el registro; un resultado HTTP incierto puede producir una notificación duplicada.
- La aplicación no tiene una CLI para destruir recursos. Detén el laboratorio local aprobado con `docker compose down` después de guardar las evidencias requeridas. No uses comandos de limpieza sobre el endpoint o inventario de otro grupo.
- La limpieza ejecutada el 2026-12-18 verificó la pertenencia contra `data/inventory.json` y siguió este orden: terminar la instancia EC2, vaciar y eliminar el bucket S3, eliminar el security group cuando quedó sin uso, eliminar las colas `...-events` y `...-dlq` solo después de documentar la DLQ, y finalmente ejecutar `docker compose down`; el registro está en [2026-12-18_cleanup.log](evidencias/ejecuciones/2026-12-18_cleanup.log). La advertencia anterior sigue vigente: no ejecutes esta limpieza contra el endpoint o inventario de otro grupo.

## Artefactos obligatorios para la defensa

- Asignación de roles: `JUAN ALEJANDRO RASTELLINI` cubre I1–I6; las evidencias completas de cada rol em video.
- Evidencia de Telegram: capturada en `evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`; nunca incluir el token del bot ni el ID del chat.
- Video: [Parte 1](https://youtu.be/vo7W40ds5j8).
- Marcas de tiempo del video: `[Pending: marca de tiempo — tema]`.

## Declaración de asistencia de IA

Se utilizó asistencia de IA para los registros y pruebas/documentación. Se aprobó la aserción de origen de importaciones locales
para la copia actual. La ejecución sin conexión en `.venv` con Python 3.12.3
aprobó 119 pruebas y omitió 6 pruebas de integración; una ejecución independiente
de LocalStack con activación explícita aprobó los 6 escenarios de integración.
También se aprobaron `pip check` y `git diff --check` en Python. No se realizaron
llamadas a AWS; F02 usó un transporte de Telegram simulado en las pruebas. La
evidencia redactada de un envío real a Telegram está capturada en
`evidencias/telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`. Los
artefactos de defensa del curso y las evidencias individuales de roles siguen
pendientes; el video está enlazado y solo faltan sus marcas de tiempo. La
asignación de roles ya está definida (Juan Alejandro Rastellini cubre I1–I6). El
equipo debe revisar y comprender todos los cambios antes de la entrega.
