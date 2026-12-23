# Agendaí

API de agendamento para pequenos negócios de serviços (barbearias, salões, clínicas). O dono cadastra o negócio, os serviços, os profissionais e os horários de trabalho. O cliente consulta os horários livres e agenda.

Feita com **FastAPI**, **PostgreSQL** e **SQLAlchemy 2.0 assíncrono**, com 119 testes automatizados.

## Funcionalidades

- **Cadastro e login** com JWT (senhas com hash Argon2)
- **Negócios** com fuso horário próprio e slug único gerado a partir do nome
- **Serviços** com duração e preço, e **profissionais** que podem ser desativados
- **Expediente** por dia da semana, com mais de um turno por dia (ex.: manhã e tarde)
- **Folgas** com data e hora, que podem durar vários dias
- **Ligação profissional ↔ serviço**: cada profissional atende só os serviços que faz
- **Horários livres**: calcula os horários disponíveis de um dia, descontando folgas e agendamentos
- **Agendamentos**: o cliente agenda, lista os seus e cancela; o dono vê a agenda do negócio e também pode cancelar
- **Permissões**: só o dono altera os dados do negócio
- **Paginação** nas listagens

## Stack

- **Python 3.14** e **FastAPI**
- **PostgreSQL** com **SQLAlchemy 2.0 (async)** e **asyncpg**
- **Alembic** para as migrações
- **Pydantic v2** e **pydantic-settings** para validação e configuração
- **PyJWT** e **pwdlib (Argon2)** para autenticação
- **pytest**, **pytest-asyncio** e **httpx** para os testes
- **uv** para dependências, e **Ruff** para lint e formatação (com pre-commit)
- **Docker** e **Docker Compose** para rodar a API e o banco

## Como rodar

### Com Docker (recomendado)

Pré-requisito: Docker com o Docker Compose.

```bash
# 1. Configure as variáveis de ambiente
cp .env.example .env
# edite o .env e defina uma SECRET_KEY

# 2. Suba o banco e a API (as migrações rodam sozinhas)
docker compose up --build

# 3. (Opcional) Popule o banco com dados de exemplo
docker compose exec api python -m app.seed
```

A documentação interativa fica em **http://localhost:8000/docs**.

O seed cria a "Barbearia Slim", com três profissionais, três serviços e expediente de segunda a sábado. Login do dono: `dono@agendai.com` / `senha12345`.

### Sem Docker

Pré-requisitos: Python 3.14, [uv](https://docs.astral.sh/uv/) e PostgreSQL.

```bash
cp .env.example .env          # preencha com os dados do seu Postgres e uma SECRET_KEY
uv sync
uv run alembic upgrade head
uv run python -m app.seed     # opcional
uv run fastapi dev app/main.py
```

### Variáveis de ambiente

| Variável | Para que serve |
|---|---|
| `DATABASE_URL` | Conexão com o banco principal (no Docker, o compose já define) |
| `TEST_DATABASE_URL` | Conexão com o banco usado nos testes |
| `SECRET_KEY` | Chave para assinar os tokens JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do token, em minutos (padrão: 30) |
| `ENVIRONMENT` | `development` ou `production` |

## Testes

Os testes usam um banco separado (`TEST_DATABASE_URL`), com as tabelas recriadas a cada teste, para que um teste não interfira no outro.

```bash
uv run pytest
```

São dois tipos de teste:
- **Unitários**: testam o cálculo de horários livres como uma função pura, sem banco (almoço, bordas do expediente, fuso horário, horários que já passaram);
- **Integração**: testam as rotas de ponta a ponta (API + banco), incluindo permissões, conflitos de horário, cancelamento e validações.

## Principais rotas

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/auth/register` | Cria uma conta |
| `POST` | `/auth/login` | Faz login e devolve o token |
| `GET` | `/businesses/{business_id}/availability?service_id=&day=` | Horários livres do dia (pública; aceita `professional_id`) |
| `POST` | `/businesses/{business_id}/appointments` | Agenda um horário |
| `GET` | `/businesses/{business_id}/appointments` | Agenda do negócio (só o dono) |
| `GET` | `/me/appointments` | Meus agendamentos |
| `POST` | `/businesses/{business_id}/appointments/{appointment_id}/cancel` | Cancela (cliente ou dono) |

As rotas de cadastro (negócios, serviços, profissionais, expediente, folgas e a ligação profissional ↔ serviço) estão todas no `/docs`.

## Decisões técnicas

- **Datas em UTC.** O banco guarda instantes (`timestamptz`) e a API responde em UTC. O fuso de cada negócio é usado para montar o dia e o expediente: "9h" é 9h no horário do negócio, e não do servidor.
- **Entrada com fuso obrigatório.** Horários sem fuso (ex.: `2030-01-07T10:30:00`) são recusados com 422, para não haver dúvida sobre qual 9h o cliente quis dizer.
- **Horários livres como função pura.** O cálculo (expediente menos folgas e agendamentos, em passos de 15 minutos) fica separado do banco, em `app/services/availability.py`. Isso deixa a lógica fácil de testar e de reaproveitar: a rota de agendamento usa o mesmo cálculo para conferir se o horário escolhido está livre.
- **O servidor calcula o fim e o preço.** O cliente envia só o profissional, o serviço e o início. O preço é copiado para o agendamento, então um reajuste depois não muda agendamentos já feitos.
- **Cancelar não apaga.** O agendamento muda de status e o histórico fica no banco.
- **403 para quem não é dono.** Quem tenta alterar um recurso de outro negócio recebe 403.
- **Exclusão em cascata.** Apagar um negócio apaga os seus serviços, profissionais, expedientes e agendamentos, pelo `ON DELETE CASCADE` do banco.

## Próximos passos

- [ ] Bloquear agendamentos sobrepostos também no banco (*exclusion constraint* do PostgreSQL), para o caso de duas pessoas agendarem o mesmo horário ao mesmo tempo
- [ ] CI com GitHub Actions (Ruff + pytest)
- [ ] Papéis (dono e funcionário) e conta para o profissional
- [ ] Refresh token
- [ ] Avisar ou cancelar agendamentos quando uma folga é criada por cima deles
- [ ] Intervalo entre horários configurável por negócio

## Licença

MIT