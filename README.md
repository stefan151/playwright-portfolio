# Testing pretix checkout with Playwright

[![Playwright tests](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml)

I used [pretix](https://github.com/pretix/pretix) as the app under test for this Python and pytest project. The main scenario books the last two seats for a free workshop, checks the order through the API, and goes back to the shop to see that it’s fully booked.

## What the tests cover

- [Browser tests](tests/e2e/test_registration.py) check that tickets are available, that an invalid email stops checkout, and that a completed booking uses the last two seats.
- [API tests](tests/api/test_orders.py) check the starting quota, reject orders over capacity, and verify that retrying with the same idempotency key creates one order.

The full run is 12 checks. Three browser scenarios run on Chromium, Firefox, and WebKit, and three scenarios use the REST API directly.

## A detail from the Docker run

The storefront can show available seats for a few seconds after the API reports zero. The last-seat test checks the order and quota first, then reopens the shop within a short limit to check for the `FULLY BOOKED` label. This keeps the browser check useful even with pretix’s availability cache turned on.

## Run it locally

From this folder, use Docker Compose and Python 3.12. The Python command creates the test organizer and saves its generated API token in the ignored `.pretix-token` file.

```sh
docker compose up -d --wait --wait-timeout 180
python infra/seed.py
docker compose run --build --rm tests
```

Use `python3` if that’s your Python command. The first build downloads the app and browsers. Each test creates its own event on pretix 2026.10.0 and cleans up the test orders and event afterward. Mailpit catches confirmation emails on the Compose network.

After the first build, you can run a smaller set of checks.

```sh
docker compose run --rm tests tests/api
docker compose run --rm tests -m smoke
```

Open `artifacts/report.html` for the results. Failed browser tests save a screenshot and trace under `artifacts/playwright/`. GitHub Actions runs the same Compose commands and uploads these files. Run `docker compose down` when you’re done. [Workflow](.github/workflows/ci.yml) · [Playwright Trace Viewer](https://playwright.dev/python/docs/trace-viewer)

## Where to look in the code

- [Page objects](tests/pages/) hold the locators and checkout actions.
- The [pretix client](tests/clients/pretix.py) sends the requests. The [validators](tests/validators/) check the UI, response schemas, and rules such as how many seats an order uses.
- The [pytest fixture](tests/conftest.py) creates and removes each workshop through the API so the tests can run independently.

## Use an existing pretix test instance

Set these in your shell if you already have a test instance and a token for the `playwright-portfolio` organizer. The [example env file](.env.example) shows the names.

| Variable | Default or fallback |
| --- | --- |
| `PRETIX_BASE_URL` | `http://127.0.0.1:8345` when pytest runs on the host. Compose uses `http://pretix`. |
| `PRETIX_API_TOKEN` | The generated `.pretix-token` file if the environment variable is empty. |

With a Python 3.12 virtual environment active, install the dependencies and run pytest.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest
```
