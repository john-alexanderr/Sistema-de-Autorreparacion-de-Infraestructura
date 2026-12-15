"""Firma y verificación HMAC-SHA256 con marca de tiempo."""

import hashlib
import hmac
import re
import time

from fenix.utils.errors import ValidationError


_HEADER = re.compile(r"t=([0-9]+),v1=([0-9a-fA-F]{64})\Z")


def _digest(secret: str, timestamp_bytes: bytes, body: bytes) -> str:
    signed = timestamp_bytes + b"." + body
    return hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()


def signature(secret: str, timestamp: int, body: bytes) -> str:
    """Firma la marca de tiempo decimal, un punto y los bytes exactos del cuerpo.

    Argumentos:
        secret: Secreto compartido de al menos 16 caracteres.
        timestamp: Marca de tiempo Unix en segundos.
        body: Bytes exactos del cuerpo recibido.
    Devuelve:
        El digest HMAC-SHA256 en hexadecimal.
    Errores:
        ValidationError: Si el secreto, la marca de tiempo o el cuerpo no son
            válidos.
    """
    if not isinstance(secret, str) or len(secret) < 16:
        raise ValidationError("WEBHOOK_SECRET must contain at least 16 characters")
    if type(timestamp) is not int or timestamp < 0 or not isinstance(body, bytes):
        raise ValidationError("Invalid signature input")
    return _digest(secret, str(timestamp).encode("ascii"), body)


def verify(secret: str, header: str, body: bytes, now: int | None = None) -> None:
    """Verifica de forma segura la sintaxis exacta del encabezado, la ventana de tiempo y el HMAC.

    Argumentos:
        secret: Secreto compartido de al menos 16 caracteres.
        header: Encabezado con el formato exacto ``t=<unix>,v1=<hex>``.
        body: Bytes exactos del cuerpo recibido.
        now: Marca de tiempo Unix para la ventana de 300 segundos; por defecto
            se usa el reloj actual.
    Devuelve:
        None.
    Errores:
        ValidationError: Si el encabezado, el secreto, el cuerpo o la ventana
            de tiempo no son válidos.
    """
    if not isinstance(secret, str) or len(secret) < 16:
        raise ValidationError("Webhook signature is invalid")
    if not isinstance(header, str) or not isinstance(body, bytes):
        raise ValidationError("Webhook signature is invalid")
    match = _HEADER.fullmatch(header)
    if match is None:
        raise ValidationError("Webhook signature is invalid")
    timestamp_text, supplied = match.groups()
    try:
        timestamp = int(timestamp_text)
    except ValueError as error:
        raise ValidationError("Webhook signature is invalid") from error
    current = int(time.time()) if now is None else now
    if type(current) is not int or abs(current - timestamp) > 300:
        raise ValidationError("Webhook signature is invalid")
    expected = _digest(secret, timestamp_text.encode("ascii"), body)
    if not hmac.compare_digest(expected, supplied.lower()):
        raise ValidationError("Webhook signature is invalid")
