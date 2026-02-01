from __future__ import annotations

import csv
import logging
import os
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from typing import List, Tuple

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..core.models import Tender

log = logging.getLogger(__name__)

def load_recipients(csv_path: str) -> List[str]:
    if not os.path.exists(csv_path):
        return []
    emails: List[str] = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            enabled = str(row.get("enabled", "true")).strip().lower() in ("1", "true", "yes", "y", "on")
            if not enabled:
                continue
            email = (row.get("email") or "").strip()
            if email:
                emails.append(email)
    # dedup mantendo ordem
    out: List[str] = []
    seen = set()
    for e in emails:
        if e not in seen:
            out.append(e)
            seen.add(e)
    return out

@dataclass(frozen=True)
class SMTPSettings:
    host: str
    port: int
    user: str
    password: str
    tls: bool
    email_from: str

def render_email_html(tenders: List[Tender], uf: str, period: str) -> str:
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    env = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(["html", "xml"]),
    )
    tpl = env.get_template("email.html")
    return tpl.render(
        tenders=tenders[:15],  # mostra top 15 no corpo
        total=len(tenders),
        uf=uf,
        period=period,
    )

def send_email(
    smtp: SMTPSettings,
    to_emails: List[str],
    subject: str,
    html_body: str,
    attachment_path: str | None = None,
) -> None:
    if not to_emails:
        log.warning("Nenhum destinatário configurado.")
        return

    msg = EmailMessage()
    msg["From"] = smtp.email_from
    msg["To"] = ", ".join(to_emails)
    msg["Subject"] = subject
    msg.set_content("Seu cliente de e-mail não suporta HTML.")
    msg.add_alternative(html_body, subtype="html")

    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            data = f.read()
        filename = os.path.basename(attachment_path)
        msg.add_attachment(
            data,
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=filename,
        )

    if smtp.tls:
        server = smtplib.SMTP(smtp.host, smtp.port)
        server.starttls()
    else:
        server = smtplib.SMTP(smtp.host, smtp.port)

    try:
        if smtp.user:
            server.login(smtp.user, smtp.password)
        server.send_message(msg)
        log.info("E-mail enviado para %d destinatário(s).", len(to_emails))
    finally:
        server.quit()
