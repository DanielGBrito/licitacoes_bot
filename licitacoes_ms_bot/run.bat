\
    @echo off
    setlocal
    if not exist .venv (
      python -m venv .venv
    )
    call .venv\Scripts\activate
    pip install -r requirements.txt
    if not exist .env (
      copy .env.example .env
      echo Created .env from .env.example - please edit it.
      exit /b 0
    )
    python -m licitacoes_bot.main
