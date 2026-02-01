from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from ..core.models import Tender

log = logging.getLogger(__name__)

# Máscara informada no manual: CNPJ-1-sequencial/ano (contratação)
# Ex.: 99999999999999-1-999999/9999
_RX_CONTROLE = re.compile(r"^(?P<cnpj>\d{14})-(?P<tipo>\d)-(?P<seq>\d{1,6})/(?P<ano>\d{4})$")

def _yyyymmdd(d: date) -> str:
    return d.strftime("%Y%m%d")

def build_pncp_link_from_numero_controle(numero_controle_pncp: str) -> Optional[str]:
    """Gera um link navegável no PNCP quando possível.
    Para 'contratações' (tipo=1), o padrão de URL pública de editais no PNCP é:
        https://pncp.gov.br/app/editais/{cnpj}/{ano}/{sequencial}
    """
    m = _RX_CONTROLE.match(numero_controle_pncp or "")
    if not m:
        return None
    tipo = m.group("tipo")
    cnpj = m.group("cnpj")
    ano = m.group("ano")
    seq = str(int(m.group("seq")))  # remove zeros à esquerda, se houver
    if tipo == "1":
        return f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{seq}"
    # Para outros tipos (PCA=0, contrato=2), você pode implementar depois.
    return None

@dataclass(frozen=True)
class PNCPClient:
    base_url: str
    timeout_s: int = 30

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def _get(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "licitacoes-ms-bot/0.1 (+requests)",
        }
        r = requests.get(url, params=params, headers=headers, timeout=self.timeout_s)

        # 204 = Sucesso sem conteúdo (body vazio) -> não dá pra fazer r.json()
        if r.status_code == 204 or not (r.text or "").strip():
            return {
                "data": [],
                "totalRegistros": 0,
                "totalPaginas": 0,
                "numeroPagina": int(params.get("pagina", 1)),
                "paginasRestantes": 0,
                "empty": True,
            }

        r.raise_for_status()

        # Se por algum motivo veio HTML/texto, melhor dar erro explícito
        ct = (r.headers.get("content-type") or "").lower()
        if "json" not in ct:
            raise ValueError(f"Resposta não-JSON do PNCP. status={r.status_code} content-type={ct} body_start={r.text[:200]!r}")

        return r.json()


    def list_contratacoes_publicacao(
        self,
        data_inicial: date,
        data_final: date,
        codigo_modalidade: int,
        uf: str = "MS",
        pagina: int = 1,
        tamanho_pagina: int = 50,
    ) -> Dict[str, Any]:
        """Consulta /v1/contratacoes/publicacao."""
        params: Dict[str, Any] = {
            "dataInicial": _yyyymmdd(data_inicial),
            "dataFinal": _yyyymmdd(data_final),
            "codigoModalidadeContratacao": codigo_modalidade,
            "uf": uf,
            "pagina": pagina,
            "tamanhoPagina": tamanho_pagina,
        }
        return self._get("/v1/contratacoes/publicacao", params=params)

    def list_contratacoes_proposta_aberta(
        self,
        data_final: date,
        codigo_modalidade: int,
        uf: str = "MS",
        pagina: int = 1,
        tamanho_pagina: int = 50,
    ) -> Dict[str, Any]:
        """Consulta /v1/contratacoes/proposta (período de recebimento de propostas em aberto)."""
        params: Dict[str, Any] = {
            "dataFinal": _yyyymmdd(data_final),
            "codigoModalidadeContratacao": codigo_modalidade,
            "uf": uf,
            "pagina": pagina,
            "tamanhoPagina": tamanho_pagina,
        }
        return self._get("/v1/contratacoes/proposta", params=params)

def _safe_get(d: Dict[str, Any], *keys: str) -> Optional[Any]:
    cur: Any = d
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur

def _to_float(v: Any) -> Optional[float]:
    try:
        if v is None:
            return None
        if isinstance(v, (int, float)):
            return float(v)
        # strings: "1234,56" ou "1234.56"
        s = str(v).strip().replace(".", "").replace(",", ".")
        return float(s)
    except Exception:
        return None

def _as_text(v):
    """Converte valores (str/dict/etc.) em texto seguro."""
    if v is None:
        return None
    if isinstance(v, str):
        return v

    # Se vier um dict (objeto), tenta achar um campo "nome" comum
    if isinstance(v, dict):
        for k in ("nome", "razaoSocial", "nomeOrgao", "nomeEntidade", "descricao", "sigla"):
            val = v.get(k)
            if isinstance(val, str) and val.strip():
                return val.strip()
        # fallback: pelo menos transforma em string (pra não quebrar)
        return str(v)

    # Qualquer outro tipo (int, bool, etc.)
    return str(v)


def map_contratacao_to_tender(item: Dict[str, Any]) -> Optional[Tender]:
    numero = item.get("numeroControlePNCP") or item.get("numeroControlePncp") or item.get("numeroControle")
    if not numero:
        return None

    objeto = item.get("objetoCompra") or item.get("objeto") or item.get("descricao") or None
    modalidade_codigo = item.get("codigoModalidadeContratacao") or item.get("modalidadeId") or None
    modalidade_nome = _safe_get(item, "modalidade", "descricao") or item.get("modalidade") or None

    orgao = _as_text(item.get("nomeOrgao") or item.get("orgaoEntidade") or item.get("orgao"))
    unidade = _as_text(item.get("nomeUnidade") or item.get("unidadeAdministrativa") or item.get("unidade"))


    valor = (
        item.get("valorTotalEstimado") or
        item.get("valorEstimado") or
        _safe_get(item, "valor", "estimado")
    )

    data_publicacao = item.get("dataPublicacaoPncp") or item.get("dataPublicacao") or None
    data_inicio_prop = item.get("dataInicioRecebimentoProposta") or item.get("dataInicioPropostas") or None
    data_fim_prop = item.get("dataFimRecebimentoProposta") or item.get("dataFimPropostas") or None

    uf = item.get("uf") or _safe_get(item, "unidade", "uf") or None
    municipio_ibge = item.get("codigoMunicipioIbge") or item.get("municipioIbge") or None

    link = item.get("link") or item.get("linkSistemaOrigem") or item.get("url") or None
    if not link:
        link = build_pncp_link_from_numero_controle(numero)

    return Tender(
        numero_controle_pncp=numero,
        orgao=orgao,
        unidade=unidade,
        municipio_ibge=municipio_ibge,
        uf=uf,
        modalidade_codigo=int(modalidade_codigo) if modalidade_codigo is not None else None,
        modalidade_nome=str(modalidade_nome) if modalidade_nome is not None else None,
        objeto=objeto,
        valor_estimado=_to_float(valor),
        data_publicacao=str(data_publicacao) if data_publicacao is not None else None,
        data_inicio_propostas=str(data_inicio_prop) if data_inicio_prop is not None else None,
        data_fim_propostas=str(data_fim_prop) if data_fim_prop is not None else None,
        link=link,
        raw=item,
    )

def fetch_publicacoes(
    client: PNCPClient,
    data_inicial: date,
    data_final: date,
    uf: str,
    modalidade_codes: List[int],
) -> List[Tender]:
    """Busca contratações publicadas no período, varrendo modalidades.
    O endpoint exige o código da modalidade (conforme manual), então iteramos.
    """
    out: List[Tender] = []
    for cod in modalidade_codes:
        pagina = 1
        while True:
            payload = client.list_contratacoes_publicacao(
                data_inicial=data_inicial,
                data_final=data_final,
                codigo_modalidade=cod,
                uf=uf,
                pagina=pagina,
            )
            data = payload.get("data") or payload.get("dados") or []
            if not data:
                break
            for item in data:
                t = map_contratacao_to_tender(item)
                if t:
                    out.append(t)

            total_paginas = payload.get("totalPaginas")
            if total_paginas is not None and pagina >= int(total_paginas):
                break
            pagina += 1

    # Dedup por numeroControlePNCP
    uniq: Dict[str, Tender] = {}
    for t in out:
        uniq[t.numero_controle_pncp] = t
    return list(uniq.values())
