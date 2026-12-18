# Runbook de grabación: defensa Fénix (video ~10 min)

Compañero operativo de [`guion-narracion.md`](guion-narracion.md). Este archivo tiene **todo lo que se dice y todo lo que se tipea**, con la salida exacta esperada en pantalla. El guion tiene la justificación pedagógica; este runbook es la coreografía.

Formato de cada paso:

- 🗣️ **DECIR**: texto de narración, leer tal cual (voz en off o en vivo).
- ⌨️ **TECLEO**: comando exacto y en qué panel.
- 👀 **VER**: salida esperada. Si la pantalla no coincide, ver §6 Plan de recuperación.
- ⚠️ **OJO**: error típico de esta toma.

---

## 0. Preflight (T-45 min, antes de abrir OBS)

Checklist duro. Nada de esto entra al video, pero sin esto la grabación se cae.

| # | Verificación | Comando | Debe mostrar |
|---|---|---|---|
| 1 | Docker Desktop (Windows) con el engine **Running** | abrir la app y esperar | ícono verde; recién luego: |
| 2 | LocalStack vivo y sano | `docker compose up -d localstack && sleep 15 && curl -s http://localhost:4566/_localstack/health` | JSON con `"s3": "running"`, `"sqs": "running"`, `"ec2": "running"` |
| 3 | Intérprete correcto | `source .venv/bin/activate && python --version` | `Python 3.12.3` |
| 4 | `.env` completo (fuera de cámara) | `grep -c . .env` sin abrir el archivo | confirmar que `WEBHOOK_SECRET`, `GROUP_ID`, `QUEUE_PREFIX` están definidos; `NOTIFY_PROVIDER=telegram` + token y chat si se quiere mostrar el aviso real |
| 5 | Cola y recursos del grupo existentes | `python -m fenix.cli init-queues && python -m fenix.cli setup-demo` | un diccionario por comando con las URLs/IDs de recursos; termina sin traceback |
| 6 | Inventario legible | `python scripts/inspect_resources.py` | `Verdict: OK` |
| 7 | Paneles listos | `tmux attach -t fenix-demo` | 3 paneles titulados `1-RECEIVER`, `2-WORKER`, `3-OPERADOR` |
| 8 | Ocultar lo sensible | cerrar editor con `.env`, limpiar historial visible, fuentes 16–18pt, tema claro | nada de tokens en pantalla |
| 9 | IDs de evento frescos | ver §2 | todos los `event_id` del video son nuevos (prefijo `vid-`), nunca `evt-node-001` |

⚠️ Reglas del repo que hay que respetar en la grabación: **nunca** hacer `cat .env`, nunca exportar el `.env` en pantalla, nunca borrar `data/` mientras existen recursos del inventario, y un solo worker escribiendo `data/`.

---

## 1. Bloques 1–2 — Apertura y mapa (00:00 – 01:30)

**En pantalla**: título del proyecto + el principio en tres frases; luego `docs/assets/flujo.svg` o el diagrama del Bloque 2.

🗣️ **DECIR (00:00)**:

> Este es Fénix: un laboratorio que repara infraestructura sola. Cuando una instancia EC2 se apaga o a un bucket S3 le faltan etiquetas, alguien tiene que enterarse y actuar. Fénix lo hace con un principio corto: primero verificar, después actuar, y cada paso deja un rastro. La analogía es una oficina de correos con una lista de chequeo: un paquete llega, se revisa la dirección, se firma el recibo, y recién ahí entra a la sala de procesamiento. Si el paquete está mal, no se pierde: queda en una estantería de problemas donde alguien puede mirarlo después.

🗣️ **DECIR (00:45)**:

> Un dato recorre siete estaciones. Nace como un JSON en el webhook. El receptor lo valida y lo publica en una cola. El worker lo saca de la cola, lo procesa y lo repara. Si todo sale bien, se confirma y desaparece. Si falla, vuelve a la cola con una espera. Si falla tres veces, termina en la cola de mensajes muertos, donde se puede diagnosticar sin que se pierda.

Sin comandos todavía. Solo la lámina/diagrama.

---

## 2. Bloque 3 — Las seis puertas (01:30 – 03:00)

**En pantalla**: el diagrama de las seis puertas (Mermaid del guion) o el `receiver.py` abierto con folds mostrando solo el orden de validaciones.

🗣️ **DECIR** (narración completa del Bloque 3 del guion; resumen de los seis puntos en orden):

> El receptor es una puerta estrecha: tamaño, firma, JSON estricto, inventario, contrato cerrado y recién ahí la cola. El orden importa porque cada puerta es más barata que la anterior. Cuerpos de más de 16 KiB reciben 413 antes de gastar un ciclo de HMAC. La firma es HMAC-SHA256 sobre `timestamp.cuerpo` con ventana de ±300 segundos y comparación en tiempo constante: cualquier problema es 401. El JSON tiene que parsear estricto: claves duplicadas, NaN o Infinity no pasan, eso es 400. Si el inventario no está, es 503: no tenemos con qué validar. El contrato está cerrado a seis campos, 422 a cualquier desvío. Y solo cuando SQS confirma el envío respondemos 202, que significa "aceptado para procesar", no "procesado".

---

## 3. Bloques 4–6 — Colas, worker y ledger (03:00 – 06:15)

**En pantalla**: primero el diagrama de colas; después `check_dlq.py` real (esta es la primera toma de terminal que entra al video):

⌨️ **TECLEO (panel 3-OPERADOR)**:

```bash
python scripts/check_dlq.py
```

👀 **VER** (líneas reales del script):

```text
Work queue:
  Counts (approximate): visible=0 not_visible=0 delayed=0
  VisibilityTimeout: 45
  MessageRetentionPeriod: 345600
  RedrivePolicy present: True
  maxReceiveCount: 3
  maxReceiveCount is 3: True
  targets DLQ: True

DLQ:
  ...
  Has RedrivePolicy: False

Verdict: True
```

🗣️ **DECIR (03:00)**: narración del Bloque 4 del guion (cola estándar no FIFO, `VisibilityTimeout` 45 s, retención 4/14 días, `maxReceiveCount=3`, la deduplicación vive en el ledger).

🗣️ **DECIR (04:00)**: narración del Bloque 5 del guion (un mensaje a la vez, nunca re-publica, backoff `min(30, 2^recepción)`, "un error permanente también pasa por la misma cola de reintentos").

🗣️ **DECIR (05:15)**: narración del Bloque 6 del guion (ledger, fallo simulado, reparación EC2/S3, etapas durables `repair_done`/`notified`/`status`, notificación recién cuando la reparación está verificada).

**En pantalla durante el Bloque 6**: mostrar el ledger sin secretos:

⌨️ **TECLEO**:

```bash
python -m json.tool data/events.json | head -30
```

---

## 4. Bloque 7 — La demo en vivo (06:15 – 09:00). Núcleo del video

Panel `1-RECEIVER` ya corre:

```bash
uvicorn fenix.services.receiver:app --host 127.0.0.1 --port 8000
```

Panel `2-WORKER` ya corre:

```bash
python -m fenix.cli worker
```

Si todavía no corren, arrancarlos **antes** de grabar y mostrarlos funcionando, no el arranque.

### 4.1 Happy path — EC2 caído y reparado (06:15)

⌨️ **TECLEO (panel 3-OPERADOR)**:

```bash
python -m fenix.cli fault node-01
python scripts/inspect_resources.py
```

👀 **VER**: `fault` no imprime nada en el panel (escribe a `logs/`); el inspect muestra la línea de la instancia con `state=stopped` e `ownership_ok=True`.

🗣️ **DECIR**:

> Inyecto la falla real: la instancia del inventario queda detenida. La inspección de solo lectura confirma `stopped`.

⌨️ **TECLEO**:

```bash
sed 's/"evt-node-001"/"vid-node-001"/' examples/node-event.json > /tmp/v1.json
python -m fenix.cli send /tmp/v1.json
```

👀 **VER**: `202 {"status": "accepted", "event_id": "vid-node-001", "message_id": "..."}`.

⌨️ **TECLEO**:

```bash
sleep 8; python scripts/inspect_resources.py
```

👀 **VER**: ahora la instancia dice `state=running`.

🗣️ **DECIR**:

> Envío el evento firmado. El receptor responde 202: aceptado para procesar. El worker lo toma, arranca la instancia, verifica que quedó `running`, escribe el ledger, avisa por Telegram y recién entonces confirma el mensaje en SQS. Y la prueba independiente es esta: la inspección de solo lectura ahora dice `running`.

⚠️ **OJO**: si reusás un `event_id` ya procesado, el ledger lo toma como completo y no pasa nada en la cola. Todo `vid-*` del video es de un solo uso.

### 4.2 Firma inválida → 401 (07:00)

⌨️ **TECLEO**:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Signature: t=1700000000,v1=$(printf '0%.0s' $(seq 1 64))" \
  --data @examples/node-event.json
```

👀 **VER**: `401`.

🗣️ **DECIR**:

> Rompo la firma a propósito: mismo cuerpo, timestamp viejo. El receptor ni mira el JSON: falla en la segunda puerta y responde 401. Nada entró a la cola.

### 4.3 Cuerpo gigante → 413 (07:20)

⌨️ **TECLEO**:

```bash
head -c 20000 /dev/zero | tr '\0' 'x' | \
  curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8000/webhook \
  -H "Content-Type: application/json" -H "X-Webhook-Signature: t=1,v1=x" --data-binary @-
```

👀 **VER**: `413`.

🗣️ **DECIR**:

> Un cuerpo enorme se corta en la primera puerta: 413, antes de gastar un solo ciclo de HMAC.

### 4.4 Reintentos con backoff hasta el éxito (07:40)

⌨️ **TECLEO (panel 3; el panel 2 ya deja ver los logs si usás `tail` en el 3)**:

```bash
sed 's/"evt-node-001"/"vid-node-retry-001"/; s/"simulate_failures": 0/"simulate_failures": 2/' \
  examples/node-event.json > /tmp/v2.json
python -m fenix.cli send /tmp/v2.json
tail -f logs/fenix-worker-*.jsonl
```

👀 **VER** (en los JSONL, con ~2 s y ~4 s de separación): `message_retained_for_2_seconds` → `message_retained_for_4_seconds` → `message_acknowledged`. Ctrl+C para salir del `tail`.

🗣️ **DECIR**:

> Este evento declara `simulate_failures: 2`. El worker falla, devuelve el mensaje y le fija una espera de dos segundos. Vuelve a fallar: espera cuatro. Al tercer intento pasa y lo confirma. En los logs se ve la geometría del backoff. El ledger queda con `attempts: 3`.

### 4.5 Hasta la DLQ — el clímax (08:10)

⌨️ **TECLEO**:

```bash
sed 's/"evt-node-001"/"vid-node-dlq-001"/; s/"simulate_failures": 0/"simulate_failures": 5/' \
  examples/node-event.json > /tmp/v3.json
python -m fenix.cli send /tmp/v3.json
```

👀 **VER**: `202 ...`. Esperar **~15 s en cámara** (2+4+8) mientras el worker reintenta — narrar la espera, no cortarla.

⌨️ **TECLEO**:

```bash
python scripts/check_dlq.py --peek --require-message
```

👀 **VER**:

```text
DLQ peek (VisibilityTimeout=0; message not deleted):
  Body length (characters): ...
  ApproximateReceiveCount: 4
```

🗣️ **DECIR**:

> Este tiene `simulate_failures: 5`, más de los tres intentos que permite la cola. El worker reintenta con esperas de 2, 4 y 8 segundos. A la cuarta entrega el worker ya no lo recibe: la regla de redrive de SQS lo mandó a la DLQ. Y el peek lo confirma sin borrarlo: `ApproximateReceiveCount: 4` en la primera lectura real; cada peek siguiente suma uno. El mensaje sobrevivió, se puede diagnosticar y sigue ahí, conservado catorce días. No se perdió nada.

### 4.6 (Opcional, si sobra tiempo) Bucket → S3 (09:00)

```bash
python -m fenix.cli fault bucket-01
sed 's/"evt-bucket-001"/"vid-bucket-001"/' examples/bucket-event.json > /tmp/v4.json
python -m fenix.cli send /tmp/v4.json
sleep 6
python scripts/inspect_resources.py    # ownership_ok=True otra vez
```

🗣️ **DECIR**:

> Con S3 es el mismo ciclo: falta la etiqueta `Owner`, el evento llega firmado, la reparación fusiona solo las etiquetas esperadas, conserva las ajenas, y vuelve a leer para verificar que convergió.

---

## 5. Bloques 8–9 — Límites honestos y cierre (09:30 – 10:15)

🗣️ **DECIR (09:30)**: narración del Bloque 8 del guion, literal. Los cinco límites: no es AWS real; at-least-once, no exactly-once (la dedupe es el ledger); Telegram y el ledger no son una transacción (un aviso puede duplicarse); los logs van a `logs/*.jsonl`, no a la terminal; el `202` no certifica reparación.

🗣️ **DECIR (10:00)**: cierre del Bloque 9:

> El recorrido completo: un JSON entra por seis puertas, sale con un 202, espera en una cola, lo toma un worker que hace una cosa a la vez, repara, verifica, avisa y recién entonces confirma. Si algo falla, el mensaje no se pierde: espera, reintenta y a la tercera cae en una bandeja donde se puede mirar. Primero verificar, después actuar, y cada paso deja un rastro. Eso es Fénix.

**En pantalla final**: flujo del Bloque 2 + URL del sitio de GitHub Pages.

---

## 6. Plan de recuperación (si una toma falla en la grabación)

| Síntoma | Causa casi segura | Acción |
|---|---|---|
| `docker` no conecta / pipe error | Docker Desktop levantado después de entrar a WSL, o engine apagado | abrir Docker Desktop, esperar "Engine running", reintentar `curl .../_localstack/health` |
| `send` da `ConnectionError` | receptor o worker no corriendo en sus paneles | `ss -ltn \| grep 8000`; reiniciar `uvicorn` (panel 1) |
| El 202 aparece pero la instancia no cambia | worker caído o mensaje aún en visibilidad (45 s) | `tail -f logs/fenix-worker-*.jsonl`; si nada en 30 s, matar worker y relanzarlo |
| Reintento/DLQ no se ve | reusaste un `event_id` procesado | crear nuevo `vid-*`; nunca limpiar `data/` como atajo |
| `send` da 401 | `WEBHOOK_SECRET` del `.env` no coincide con el del receptor (se cambió a mitad) | reiniciar receptor y worker con el mismo `.env`, reprobar secreto fuera de cámara |
| Todo está roto para regrabar | — | mostrar en cámara los logs de referencia ya commiteados: `evidencias/ejecuciones/2026-11-21_final-verification.log`, `..._inspect-resources.log`, `..._check-dlq.log` y la evidencia de Telegram, y narrar sobre eso |

## 7. Después de grabar

1. Completar en el README: `Video: [Pending: enlace]` → enlace real.
2. Completar `Marcas de tiempo del video` con la columna 00:xx de este runbook, **ajustadas al minuto real** del archivo final (los timecodes de arriba son objetivo de edición).
3. Subir/citar evidencia de Telegram real si `NOTIFY_PROVIDER=telegram` estuvo activo.
4. Este runbook y la sesión tmux son temporales de producción:

```bash
tmux kill-session -t fenix-demo
rm evidencias/video/runbook-defensa.md
```
