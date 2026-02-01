from __future__ import annotations

import os
from datetime import datetime
from typing import List

import pandas as pd
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from ..core.models import Tender

def _autosize(ws: Worksheet, max_width: int = 80) -> None:
    for col in range(1, ws.max_column + 1):
        letter = get_column_letter(col)
        max_len = 0
        for cell in ws[letter]:
            if cell.value is None:
                continue
            max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[letter].width = min(max_len + 2, max_width)

def build_excel(tenders: List[Tender], output_dir: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(output_dir, f"licitacoes_ms_{ts}.xlsx")

    rows = []
    for t in tenders:
        rows.append({
            "Número controle PNCP": t.numero_controle_pncp,
            "Órgão": t.orgao,
            "Unidade": t.unidade,
            "UF": t.uf,
            "Município (IBGE)": t.municipio_ibge,
            "Modalidade": t.modalidade_nome or t.modalidade_codigo,
            "Objeto": t.objeto,
            "Valor estimado": t.valor_estimado,
            "Data publicação": t.data_publicacao,
            "Início propostas": t.data_inicio_propostas,
            "Fim propostas": t.data_fim_propostas,
            "Link": t.link,
        })

    df = pd.DataFrame(rows)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Resumo")
        ws = writer.book["Resumo"]

        # Transformar a coluna "Link" em hyperlink clicável
        link_col = None
        for idx, cell in enumerate(ws[1], start=1):
            if cell.value == "Link":
                link_col = idx
                break
        if link_col:
            for r in range(2, ws.max_row + 1):
                c = ws.cell(row=r, column=link_col)
                if c.value:
                    c.hyperlink = c.value
                    c.font = Font(color="0000FF", underline="single")

        _autosize(ws)

    return path
