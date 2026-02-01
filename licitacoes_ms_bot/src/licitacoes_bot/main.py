from __future__ import annotations

import logging
import os
from datetime import date, timedelta

from .config import get_settings
from .logging_config import setup_logging
from .connectors.pncp import PNCPClient, fetch_publicacoes
from .core.filters import filter_works
from .output.excel import build_excel
from .output.emailer import SMTPSettings, load_recipients, render_email_html, send_email
from .storage.state import StateStore

log = logging.getLogger(__name__)

def main() -> None:
    s = get_settings()
    setup_logging(s.log_level)

    os.makedirs(os.path.dirname(s.recipients_csv) or ".", exist_ok=True)
    os.makedirs(os.path.dirname(s.state_db) or ".", exist_ok=True)

    # Período
    today = date.today()
    start = today - timedelta(days=max(s.lookback_days, 1))
    end = today

    client = PNCPClient(base_url=s.pncp_base_url)
    tenders = fetch_publicacoes(
        client=client,
        data_inicial=start,
        data_final=end,
        uf=s.uf,
        modalidade_codes=s.modalidade_codes,
    )
    log.info("Total capturado do PNCP (bruto): %d", len(tenders))

    # Filtro de obras (MVP)
    tenders = filter_works(tenders)
    log.info("Após filtro de obras: %d", len(tenders))

    # Dedup + não reenviar
    state = StateStore(s.state_db)
    new_items = [t for t in tenders if not state.already_sent(t.numero_controle_pncp)]
    log.info("Novos (não enviados ainda): %d", len(new_items))

    # Gerar planilha
    excel_path = build_excel(new_items, s.output_dir) if new_items else None

    # Montar e-mail
    recipients = load_recipients(s.recipients_csv)
    period = f"{start.strftime('%d/%m/%Y')} a {end.strftime('%d/%m/%Y')}"
    html = render_email_html(new_items, uf=s.uf, period=period)
    subject = f"{s.email_subject_prefix} {len(new_items)} nova(s) - {period}"

    smtp = SMTPSettings(
        host=s.smtp_host,
        port=s.smtp_port,
        user=s.smtp_user,
        password=s.smtp_pass,
        tls=s.smtp_tls,
        email_from=s.email_from,
    )

    # Enviar (só se SMTP host configurado)
    if not smtp.host:
        log.warning("SMTP_HOST não configurado. Gerado Excel em: %s", excel_path)
        return

    send_email(
        smtp=smtp,
        to_emails=recipients,
        subject=subject,
        html_body=html,
        attachment_path=excel_path,
    )

    # Marcar como enviado
    if new_items:
        state.mark_sent_many([t.numero_controle_pncp for t in new_items])

if __name__ == "__main__":
    main()
