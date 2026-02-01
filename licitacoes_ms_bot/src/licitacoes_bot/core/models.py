from __future__ import annotations

from typing import Optional, Any, Dict
from pydantic import BaseModel, Field

class Tender(BaseModel):
    # Identidade
    numero_controle_pncp: str = Field(..., description="Número de controle PNCP da contratação")

    # Resumo
    orgao: Optional[str] = None
    unidade: Optional[str] = None
    municipio_ibge: Optional[str] = None
    uf: Optional[str] = None
    modalidade_codigo: Optional[int] = None
    modalidade_nome: Optional[str] = None

    objeto: Optional[str] = None
    valor_estimado: Optional[float] = None

    # Datas (strings do payload; normalização posterior se desejar)
    data_publicacao: Optional[str] = None
    data_inicio_propostas: Optional[str] = None
    data_fim_propostas: Optional[str] = None

    # Link oficial
    link: Optional[str] = None

    # Payload completo (para auditoria / evolução)
    raw: Dict[str, Any] = Field(default_factory=dict)
