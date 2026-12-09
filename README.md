# Staybook

Staybook is a small property management system. A property management company (a **client**) uses it to
follow its **owners**, their **properties** and **reservations**, the monthly **payouts** it sends to each
owner, and the **commission invoices** it sends them.

It is a plain Django app: server-rendered pages, Bootstrap 5, PostgreSQL. No front-end build.

## Run it

You need Docker.

```bash
docker compose up --build
```

Open http://127.0.0.1:8000 and log in with one of the two clients' users (password `takehome123`):

| Client | Email |
| --- | --- |
| Sunny Stays Lisbon | `anna@sunnystays.test` |
| Rive Gauche Rentals | `pierre@rivegauche.test` |

The Django admin is at http://127.0.0.1:8000/admin/ (user `admin`, same password).

The first start creates the tables and fills them with four months of reservations, payouts and invoices.
Port 8000 taken? Run `WEB_PORT=8001 docker compose up --build` and open port 8001.

## Tests

```bash
docker compose run --rm web python manage.py test
```

## Reset the data

```bash
docker compose down -v && docker compose up --build
```

## Without Docker

Python 3.12 and SQLite are enough:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate && python manage.py seed && python manage.py runserver
```

## Where things are

| Path | What |
| --- | --- |
| `accounts/` | Clients, their users, and `ClientScopedMixin`, which every page uses |
| `rentals/` | Owners, properties, reservations, the dashboard, and the `seed` command |
| `finance/` | Payouts and invoices; the calculations are in `finance/services.py` |
| `templates/` | All pages |

The house rules are in [CLAUDE.md](CLAUDE.md). Your task is in [TASK.md](TASK.md).
