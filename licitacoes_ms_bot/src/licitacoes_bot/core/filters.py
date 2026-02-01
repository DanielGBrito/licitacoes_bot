from __future__ import annotations

import re
from typing import Iterable
from .models import Tender

# Heurística (MVP) para "obras": ajuste conforme sua necessidade.
WORKS_KEYWORDS = [
    "obra", "obras", "reforma", "construção", "construcao", "ampliação", "ampliacao",
    "pavimentação", "pavimentacao", "asfalto", "drenagem", "galeria", "ponte", "viaduto",
    "escola", "creche", "ubs", "hospital", "prédio", "predio", "telhado", "alvenaria",
    "engenharia", "recapeamento", "saneamento", "rede de esgoto", "estação", "estacao",
]

_rx = re.compile("|".join(re.escape(k) for k in WORKS_KEYWORDS), re.IGNORECASE)

def is_works(t: Tender) -> bool:
    if not t.objeto:
        return False
    return bool(_rx.search(t.objeto))

def filter_works(items: Iterable[Tender]) -> list[Tender]:
    return [t for t in items if is_works(t)]
