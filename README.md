# Agendaí

API de agendamento para negócios de serviços (barbearias, salões, clínicas), feita com FastAPI, PostgreSQL e SQLAlchemy 2.0.

## Como rodar

1. `cp .env.example .env` e preencha os valores
2. `uv sync`
3. `uv run alembic upgrade head`
4. `uv run python -m app.seed`
5. `uv run fastapi dev app/main.py`, e abra http://localhost:8000/docs

Login de exemplo (criado pelo seed): `dono@agendai.com` / `senha12345`