# Licitações MS Bot (MVP)

Este projeto consulta **APIs públicas do PNCP** para encontrar contratações recentes e enviar um e-mail com:
- resumo executivo das licitações (filtro inicial por palavras-chave de obras),
- link (hiperlink) para o item no PNCP,
- planilha Excel anexada com todas as linhas.

## Fontes
- PNCP (API de Consultas): https://pncp.gov.br/api/consulta (documentado no manual e no Swagger)
- CKAN (opcional): conectores incluídos para portais de dados abertos (ex.: dados.ms.gov.br)

## Como rodar (Windows / Linux)
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
copy .env.example .env  # Windows
# cp .env.example .env    # Linux/Mac

python -m licitacoes_bot.main
```

## Ajustes principais
- `.env`:
  - `UF=MS`
  - `LOOKBACK_DAYS=1` (últimas 24h; você pode aumentar)
  - SMTP: `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS`, etc.
- `data/recipients.csv`: lista editável de destinatários.
- `src/licitacoes_bot/core/filters.py`: palavras-chave para identificar “obras” (heurística do MVP).

## Saída
- Planilha `.xlsx` em `OUTPUT_DIR`
- Log em console
- E-mail com HTML + anexo `.xlsx`

## Evoluções recomendadas (V2)
- Baixar e analisar anexos (PDF) para extrair exigências (visita técnica, garantia, qualificação, etc.)
- Painel admin (FastAPI) para gerenciar destinatários e filtros
- Persistência mais rica (PostgreSQL) e monitoramento
