# Verification matrix F01-F16

This matrix records the real LocalStack and offline runs captured on 2026-11-21
in this checkout. Do not add a result that was not produced by a command or test
run. The responsible-person column records Juan Alejandro Rastellini for all six
roles, per the team's current assignment.

> **Real Telegram evidence is captured.** Video timestamps and final owner
> sign-off of the individual role evidence remain pending. Drafts for I1–I6 are
> under `roles/I1/`–`roles/I6/`. F02 and F14 still use a mocked Telegram transport
> in their automated tests; the live send is recorded separately in
> `telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`.

## How to complete or refresh a row

1. Run the listed pytest test or command from the repository root.
2. Save the sanitized output under `ejecuciones/` and any screenshot under
   `capturas/`.
3. Replace the observed result only when a newer run supersedes this one.
4. The responsible person is Juan Alejandro Rastellini for all six roles, per the confirmed team assignment.
5. Keep the status `PASS`, `FAIL`, or `PENDING` aligned with the captured log.

## Matrix

| ID | Date | Scenario | Command / pytest test | Expected | Observed | Evidence file | Responsible | Status |
|---|---|---|---|---|---|---|---|---|
| F01 | 2026-11-21 | Run queue and demo setup twice for a unique `it-*` group. | `test_localstack_integration.py::test_f01_queue_and_demo_setup_are_idempotent` | One owned resource set; work queue targets the DLQ; `maxReceiveCount=3`; no nested DLQ redrive policy. | PASS: repeated setup reused the same resources; queue redrive verified. | `ejecuciones/2026-11-21_final-verification.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F02 | 2026-11-21 | Signed `evt-node-001` repairs `node-01`; mocked Telegram and real ACK. | `test_localstack_integration.py::test_f02_verified_ec2_repair_durable_ledger_mocked_telegram_and_real_ack` | EC2 `running` verified; ledger complete; mocked Telegram success; current SQS receipt acknowledged. | PASS: EC2 running, ledger complete, mocked Telegram accepted, real SQS ACK observed. Live Telegram confirmation captured in `telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`. | `ejecuciones/2026-11-21_integration-tests-verbose.log`; `telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F03 | 2026-11-21 | Signed `bucket-01` event with missing `Owner` and an unrelated tag. | `test_localstack_integration.py::test_f03_bucket_repair_preserves_unrelated_tags` | Restore required tags and preserve unrelated tags. | PASS: required `Owner` restored; unrelated `Department` tag preserved. | `ejecuciones/2026-11-21_final-verification.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F04 | 2026-11-21 | Synthetic body with missing, malformed, stale, or invalid signature. | `test_fenix.py::test_signature_failures_return_401_without_publishing` | HTTP 401 and no SQS publish. | PASS for missing, malformed, wrong, and stale signatures; no publish. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F05 | 2026-11-21 | Same JSON value serialized to different raw bytes after signing; ambiguous headers. | `test_fenix.py::test_signature_authenticates_raw_bytes_and_rejects_ambiguous_headers` | HMAC fails; HTTP 401 and no publish. | PASS: raw-byte HMAC and ambiguous-header rejection verified. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F06 | 2026-11-21 | Signed malformed JSON and signed JSON array. | `test_fenix.py::test_signed_invalid_json_is_400_and_signed_list_is_422` | HTTP 400 and 422 respectively; no publish. | PASS: signed malformed JSON returned 400; signed array returned 422. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F07 | 2026-11-21 | Synthetic unknown alias and event with an extra key. | `test_fenix.py::test_bad_alias_and_extra_event_fields_return_422_without_publish` | HTTP 422; no cloud operation. | PASS: bad alias and extra fields returned 422; no cloud operation. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F08 | 2026-11-21 | Corrupt synthetic message published directly to the work queue. | `test_localstack_integration.py::test_f08_corrupt_direct_sqs_message_reaches_real_dlq_without_stopping_worker` | Worker continues; original message reaches the real DLQ. | PASS: corrupt body reached the real DLQ; worker continued. | `ejecuciones/2026-11-21_final-verification.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F09 | 2026-11-21 | Synthetic event with `simulate_failures=2`. | `test_scenarios.py::test_simulated_failures_persist_across_attempts_then_complete` | Persist attempts; visibility backoff; complete on the third execution. | PASS: attempts persisted and completion occurred on the third execution. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F10 | 2026-11-21 | Synthetic event with `simulate_failures=5`. | `test_localstack_integration.py::test_f10_persistent_handler_failure_reaches_real_dlq_without_ack` | No repair or ACK; SQS moves the message to the real DLQ. | PASS: persistent failure reached the real DLQ without ACK or repair. | `ejecuciones/2026-11-21_final-verification.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F11 | 2026-11-21 | Repeat a completed synthetic event after reloading its ledger. | `test_scenarios.py::test_duplicate_after_restart_does_not_repeat_completed_stages` | No repeated repair or notification. | PASS: completed stages were not repeated after restart. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F12 | 2026-11-21 | Synthetic repair followed by notification/checkpoint failure. | `test_scenarios.py::test_restart_after_repair_resumes_notification_only`; `test_scenarios.py::test_repair_converges_when_ledger_checkpoint_save_fails` | Resume notification only; if the repair checkpoint fails, re-query and converge without repeating EC2 start. | PASS: notification resumed only; checkpoint failure converged without repeating EC2 start. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F13 | 2026-11-21 | Valid synthetic event with a missing local queue; mocked SQS failure. | `test_localstack_integration.py::test_f13_missing_local_queue_returns_503_without_acceptance`; `test_fenix.py::test_sqs_failure_returns_503_without_false_acceptance` | HTTP 503; no false acceptance. | PASS: missing queue returned 503; mocked SQS failure returned 503 without acceptance. | `ejecuciones/2026-11-21_final-verification.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F14 | 2026-11-21 | Mocked Telegram 429, timeout, and 5xx with `Retry-After`. | `test_scenarios.py::test_f14_rate_limit_and_timeout_resume_notification_without_repair_repeat`; `test_scenarios.py::test_telegram_5xx_retry_after_is_propagated_and_bounded` | Retry notification only; bounded wait; do not repeat confirmed repair. | PASS with mocked Telegram retry behavior; live Telegram confirmation captured separately in `telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`. | `ejecuciones/2026-11-21_offline-tests-verbose.log`; `telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F15 | 2026-11-21 | Same synthetic event ID with different content. | `test_scenarios.py::test_conflicting_event_id_preserves_first_content_and_never_repairs_again` | Preserve original ledger; record conflict; do not repair conflicting event. | PASS: first content preserved; conflict recorded; no conflicting repair. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |
| F16 | 2026-11-21 | Synthetic JSON log messages with small rotation threshold. | `test_logging.py::test_small_threshold_rotates_to_readable_gzip_json_without_secrets` | Readable gzip JSONL, UTC context, redacted secrets. | PASS: gzip JSONL readable; UTC context; secrets redacted. | `ejecuciones/2026-11-21_offline-tests-verbose.log` | `JUAN ALEJANDRO RASTELLINI` | PASS |

## 2026-12-18 supplement (LocalStack run)

This supplement records the LocalStack run performed on 2026-12-18 with the
approved `localstack/localstack:2026.10` image. Historical F01-F16 rows above are
unchanged.

| ID | Date | Scenario and anonymized input | Command | Expected | Observed | Evidence | Responsible |
|---|---|---|---|---|---|---|---|
| F02 | 2026-12-18 | Signed `evt-nom-20261218-01` (`instance.stopped`, `node-01`, `simulate_failures=0`) after `fault node-01`. | `python -m fenix.cli fault node-01`; `python -m fenix.cli send` to the running receiver (`ejecuciones/2026-12-18_F02-input.json`). | HTTP 202; EC2 repaired to `running`; ledger complete on attempt 1; ownership verified. | PASS: HTTP 202 accepted; ledger `status=complete`, `attempts=1`, `repair_done=true`, `repair_result=repaired`, `notified=true`; receiver `webhook_published` (accepted, `latency_ms=148.76990500010834`); worker `message_acknowledged` (attempt 1); Boto3 inspection `ok=true`, EC2 `running`, `ownership_ok` for EC2/S3/SG, owned 1 / foreign 0 / missing 0. | `ejecuciones/2026-12-18_F02-input.json`; `ejecuciones/2026-12-18_F02-send.log`; `ejecuciones/2026-12-18_F02-log-nominal.json`; `ejecuciones/2026-12-18_F02-inspect-resources.json` | `JUAN ALEJANDRO RASTELLINI` |
| F10 | 2026-12-18 | Signed `evt-dlq-20261218-01` (`instance.stopped`, `node-01`, `simulate_failures=5`) sent through receiver/worker. | Receiver/worker run (`ejecuciones/2026-12-18_F10-input.json`); `python scripts/check_dlq.py --peek --require-message --json`. | No ACK, repair, or notification; message reaches the real DLQ; peek reads it without deleting it. | PASS: HTTP 202 accepted; ledger `status=retrying`, `attempts=3`, `repair_done=false`, `repair_result=null`, `notified=false`; three `message_processing_failed` entries retained for 2/4/8 seconds; DLQ visible=1 after ~10 s (poll 5); peek exited 0 with `Verdict: True`, `compliant=true`, `peek.available=true`, body 168 chars, sent `2026-12-18T20:36:32.612000+00:00`; repeated peeks observed receive counts 4, 5, and 6 while the DLQ visible count remained 1. Work queue redrive `maxReceiveCount=3` targets the DLQ; DLQ has no redrive policy. | `ejecuciones/2026-12-18_F10-input.json`; `ejecuciones/2026-12-18_F10-send.log`; `ejecuciones/2026-12-18_F10-log-fallo.json`; `ejecuciones/2026-12-18_F10-check-dlq-peek.log`; `ejecuciones/2026-12-18_F10-check-dlq-peek.json` | `JUAN ALEJANDRO RASTELLINI` |
| F16 | 2026-12-18 | Forced log rotation with the real app logger `fenix.utils.logging_json.setup("fenix-rotation-evidence", max_bytes=900, backup_count=6)` and INFO/WARNING/ERROR records with UTC timestamps, context, and a synthetic private URL/signature. | Real Python run of the app logger; verification captured in `ejecuciones/2026-12-18_F16-gzip-rotation.log`. | Readable gzip JSONL archives; every line valid JSON with UTC timestamps and context; no secrets or absolute paths. | PASS: 2 rotated archives (3 and 2 lines); each line valid JSON, timestamp ends `+00:00`, context fields present, no secrets or absolute paths; `verification: PASS`. | `ejecuciones/2026-12-18_F16-log-history-part1.jsonl.gz`; `ejecuciones/2026-12-18_F16-log-history-part2.jsonl.gz`; `ejecuciones/2026-12-18_F16-gzip-rotation.log` | `JUAN ALEJANDRO RASTELLINI` |
| CLEANUP | 2026-12-18 | Ownership-checked cleanup from `data/inventory.json` after documenting the DLQ. | Ownership-checked cleanup sequence; `docker compose down`. | Remove only owned resources; delete queues after DLQ documentation; leave no containers or Fénix processes. | PASS: EC2 terminated (`state=terminated`); SG deleted and verified absent; S3 bucket emptied and deleted (verified absent); `...-events` and `...-dlq` deleted and verified absent after DLQ documentation; `docker compose down` exited 0; no containers or Fénix processes remained; no real cloud IDs or secrets in the log. | `ejecuciones/2026-12-18_cleanup.log` | `JUAN ALEJANDRO RASTELLINI` |

## 2026-12-18 Pruebas y Diagnóstico supplement

Ejecutado el 2026-12-18 con la suite offline y la reejecución explícita de F10
contra LocalStack aprobado. El registro de funciones ejercitadas y la distinción
entre logs de la aplicación y consultas Boto3 están en
`registro-funciones-probadas.md`.

| ID | Date | Scenario | Command / test | Expected | Observed | Evidence | Responsible |
|---|---|---|---|---|---|---|---|
| F02/F03 | 2026-12-18 | Ramas offline de `demo.inject_fault` para EC2 y S3: alias no autorizado, inventario no `ready`, etiquetas propias/ajenas, idempotencia, estado terminal y polling acotado; el bucket conserva etiquetas no relacionadas. | `./.venv/bin/python -m pytest -m "not integracion" -q` (tests `tests/test_fenix.py::test_f02_inject_fault_*` y `test_f03_inject_fault_*`) | PASS: 14 casos offline con `FakeEC2`/`FakeS3`; ningún recurso ni HTTP real. | PASS: los 14 casos pasaron dentro de la corrida offline (119 passed, 6 deselected in 3.26s). | `ejecuciones/2026-12-18_pruebas-diagnostico-offline.log` | `JUAN ALEJANDRO RASTELLINI` |
| F14 | 2026-12-18 | Stub de `notify` sin Telegram real: 429 con `Retry-After` acotado y fallo permanente 400. | `./.venv/bin/python -m pytest -m "not integracion" -q` (tests `tests/test_fenix.py::test_f14_notify_stub_*`) | PASS: `RetryableError` con `retry_after=30` y `PermanentError` sin reintento; una llamada al stub por caso. | PASS: ambos casos pasaron dentro de la corrida offline; `tests/stubs.py` reemplaza `notifications.requests.post` y no se envió ningún mensaje. | `ejecuciones/2026-12-18_pruebas-diagnostico-offline.log` | `JUAN ALEJANDRO RASTELLINI` |
| CLEANUP | 2026-12-18 | Revisión de aislamiento: `_delete_owned_resources` rechaza prefijos de cola ajenos y omite recursos EC2/S3/SG con etiquetas de otro grupo. | `./.venv/bin/python -m pytest -m "not integracion" -q` (tests `tests/test_localstack_integration.py::test_cleanup_*`) | PASS: sin clientes de nube ni borrados cuando la pertenencia no coincide con el grupo del fixture. | PASS: las dos guardas offline pasaron dentro de la corrida offline. | `ejecuciones/2026-12-18_pruebas-diagnostico-offline.log` | `JUAN ALEJANDRO RASTELLINI` |
| F10 | 2026-12-18 | Reejecución del evento con `simulate_failures=5` hasta la DLQ real; el test observa la DLQ con Boto3 `receive_message` y exige que el worker no confirme el mensaje. | `FENIX_CATEDRA_APPROVED=1 FENIX_RUN_LOCALSTACK=1 ./.venv/bin/python -m pytest tests/test_localstack_integration.py::test_f10_persistent_handler_failure_reaches_real_dlq_without_ack -v` | PASS: 1 test de integración; cuerpo original en la DLQ real y ledger con `attempts >= 1`, `repair_done=false`, `notified=false`. | PASS: 1 passed in 28.63s con imagen `localstack/localstack:2026.10`; la verificación del cuerpo en la DLQ proviene de Boto3, no de un log de la aplicación. | `ejecuciones/2026-12-18_F10-repro-dlq.log` | `JUAN ALEJANDRO RASTELLINI` |

## Status note

The current test tree collects 125 tests: 119 offline plus 6 integration tests.
`ejecuciones/2026-12-18_pruebas-diagnostico-offline.log` records the current
offline run (119 passed, 6 deselected); `ejecuciones/2026-12-17_offline-tests.log`
(101 passed, 6 deselected); `ejecuciones/2026-12-15_offline-tests-remediation.log`
(99 passed, 6 deselected) and `ejecuciones/2026-12-15_offline-tests.log`
(79 passed, 6 deselected) are prior snapshots. `ejecuciones/2026-11-21_final-verification.log` records
the earlier 77 + 6 split and predates the live Telegram send and the two offline
tests added in the previous revision. The earlier
`ejecuciones/2026-11-21_all-tests.log` (78 passed) and the verbose logs (72 + 6)
are historical snapshots from an earlier revision. The two earlier offline tests
cover the sanitized exception trace and the opt-in strict DLQ peek verdict. The
20 offline tests added in this revision cover the `ttl_seconds` helper contract,
S3 ownership and tag-merge branches, EC2 state branches, and S3 crash-resume;
F03, F09, F11, and F12 now have that additional coverage, and the historical PASS
evidence above is unchanged. The two offline tests added in `2761ccf` cover the
explicit `status: ready` inventory contract and its rejection during remediation.
The manual CLI demo is in `ejecuciones/2026-11-21_manual-demo.log`, and
queue/resource inspection logs are in `ejecuciones/2026-11-21_check-dlq.log` and
`ejecuciones/2026-11-21_inspect-resources.log`. The 2026-12-18 supplement above
captures the real DLQ `--peek` in
`ejecuciones/2026-12-18_F10-check-dlq-peek.log` and
`ejecuciones/2026-12-18_F10-check-dlq-peek.json`, together with the nominal,
failure, F16 rotation, and cleanup evidence listed in that section.

A real Telegram message was sent and confirmed on 2026-11-21T06:01:38Z; the
redacted capture is `telegram/2026-11-21T060138Z_a9b1da_F02_telegram-evidence.json`.
F02 and F14 tests still use a mocked Telegram transport. Video timestamps, owner
sign-off of the role evidence drafts, and course-defense artifacts remain
pending; responsible assignments are recorded above. Fill the remaining fields
only from captured, sanitized artifacts listed in [README.md](README.md).
