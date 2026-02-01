from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List
from dotenv import load_dotenv

load_dotenv()

def _get_bool(name: str, default: bool = False) -> bool:
    v = os.getenv(name, str(default)).strip().lower()
    return v in ("1", "true", "yes", "y", "on")

def _get_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default

def _get_list_int(name: str) -> List[int]:
    raw = (os.getenv(name, "") or "").strip()
    if not raw:
        return []
    out: List[int] = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            out.append(int(part))
        except ValueError:
            continue
    return out

@dataclass(frozen=True)
class Settings:
    # PNCP
    pncp_base_url: str = os.getenv("PNCP_BASE_URL", "https://pncp.gov.br/api/consulta").rstrip("/")
    uf: str = os.getenv("UF", "MS").strip().upper()
    lookback_days: int = _get_int("LOOKBACK_DAYS", 1)
    modalidade_codes: List[int] = None  # type: ignore

    # Output / state
    output_dir: str = os.getenv("OUTPUT_DIR", "./out")
    recipients_csv: str = os.getenv("RECIPIENTS_CSV", "./data/recipients.csv")
    state_db: str = os.getenv("STATE_DB", "./data/state.sqlite3")

    # SMTP
    smtp_host: str = os.getenv("SMTP_HOST", "")
    smtp_port: int = _get_int("SMTP_PORT", 587)
    smtp_user: str = os.getenv("SMTP_USER", "")
    smtp_pass: str = os.getenv("SMTP_PASS", "")
    smtp_tls: bool = _get_bool("SMTP_TLS", True)
    email_from: str = os.getenv("EMAIL_FROM", "Licitacoes Bot <licitacoes-bot@localhost>")
    email_subject_prefix: str = os.getenv("EMAIL_SUBJECT_PREFIX", "[Licitações MS]")

    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    def __post_init__(self):
        if self.modalidade_codes is None:
            codes = _get_list_int("MODALIDADE_CODES")
            object.__setattr__(self, "modalidade_codes", codes or list(range(1, 14)))

def get_settings() -> Settings:
    return Settings()
