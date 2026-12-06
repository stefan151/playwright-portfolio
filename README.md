# Testing pretix with Playwright

A small Python test suite for the pretix ticket shop and REST API. The main test books the last two seats in a free workshop, checks the paid order through the API, and goes back to the shop to see that it’s fully booked. [pretix source and license](https://github.com/pretix/pretix/blob/master/LICENSE)

## Run the suite

From this folder, run the commands below with Docker Compose and Python 3.12. The host Python command creates the test organizer and saves its API token in `.pretix-token`. The test image installs Chromium, Firefox, and WebKit for headless runs. [Playwright browser installation](https://playwright.dev/python/docs/browsers)

```sh
docker compose up -d --wait --wait-timeout 180
python infra/seed.py
docker compose run --build --rm tests
```

Use `python3` if that’s how Python 3.12 is installed on your machine.

Compose runs pretix 2026.10.0 on a private network with PostgreSQL, Redis, and Mailpit. Each test creates a fresh event in test mode and removes its orders and event on cleanup. Mailpit catches the checkout emails.

After the first build, run just the API or smoke tests with either command.

```sh
docker compose run --rm tests tests/api
docker compose run --rm tests -m smoke
```

Open `artifacts/report.html` for the results. If a browser test fails, look under `artifacts/playwright/` for the screenshot and trace. Use `docker compose down` when you’re done. [Playwright Trace Viewer](https://playwright.dev/python/docs/trace-viewer)

## Test an existing pretix instance

Use a dedicated test instance with the `playwright-portfolio` organizer. Set these in your shell using the values shown in [the example env file](.env.example). Compose fills in its own URL and uses the generated token file.

| Variable | Used for |
| --- | --- |
| `PRETIX_BASE_URL` | The pretix URL. Defaults to `http://127.0.0.1:8345` when running pytest on the host. |
| `PRETIX_API_TOKEN` | A token for the test organizer. Pytest reads `.pretix-token` if the variable is empty. |

Run these commands in an active Python 3.12 virtual environment.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest
```

## Where to look

- [Browser tests](tests/e2e/) and [API tests](tests/api/) show the scenarios and their expected outcomes.
- [Page objects](tests/pages/) hold the locators and checkout actions. The [pretix client](tests/clients/pretix.py) holds the API calls.
- [Validators](tests/validators/) check the UI, JSON schemas, and rules such as how many seats an order uses.
- [Fixtures](tests/conftest.py) set up and clean up the test event. [GitHub Actions](.github/workflows/ci.yml) runs the same Compose commands and uploads the reports.
