# ohtuvarasto
[![main](https://github.com/MatiasOETamminen/ohtuvarasto/actions/workflows/main.yml/badge.svg)](https://github.com/MatiasOETamminen/ohtuvarasto/actions)
[![codecov](https://codecov.io/github/MatiasOETamminen/ohtuvarasto/graph/badge.svg?token=8KRB1D711A)](https://codecov.io/github/MatiasOETamminen/ohtuvarasto)

## Web interface

Install dependencies and start the Flask development server:

```sh
uv sync
uv run flask --app src/app run
```

Open http://127.0.0.1:5000 to create warehouses with a product name,
capacity and initial stock volume. The page lists every warehouse's stock
(saldo), capacity and available space, with forms to add or remove stock.
Volumes can be fractional. Adding more than the available space fills the
warehouse; removing more than its stock empties it. The confirmation shows
the amount actually added or removed.

Warehouses are shared by all visitors to the running app and stored **in
memory only**: restarting the server clears them. This is a local development
app, not an authenticated or production-ready inventory service.

The interface uses one Flask app in `src/app.py`, with routes registered
directly on it and a dictionary holding the warehouses. Flask is the only
runtime dependency; the tests use its built-in test client and `unittest`.

## Tests and lint

```sh
uv run coverage run --branch -m pytest
uv run coverage report
uv run pylint src
```
