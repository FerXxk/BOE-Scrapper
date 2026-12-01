"""Envío opcional del informe por SMTP. Credenciales desde variables de entorno."""
from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage


def enviar(asunto: str, html: str) -> str:
    host = os.environ["SMTP_HOST"]
    puerto = int(os.environ.get("SMTP_PORT", "587"))
    usuario = os.environ.get("SMTP_USER")
    clave = os.environ.get("SMTP_PASSWORD")
    remitente = os.environ.get("MAIL_FROM", usuario or "")
    destino = os.environ["MAIL_TO"]

    msg = EmailMessage()
    msg["Subject"] = asunto
    msg["From"] = remitente
    msg["To"] = destino
    msg.set_content("Tu cliente de correo no muestra HTML. Abre el informe adjunto en el navegador.")
    msg.add_alternative(html, subtype="html")

    with smtplib.SMTP(host, puerto, timeout=30) as s:
        s.starttls(context=ssl.create_default_context())
        if usuario and clave:
            s.login(usuario, clave)
        s.send_message(msg)
    return destino
