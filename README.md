# Playwright automation portfolio

This is a Python and pytest project for testing two applications. [SauceDemo](https://www.saucedemo.com/) makes it easy to see the browser suite in action, and Sauce Labs publishes the [app source](https://github.com/saucelabs/sample-app-web). [Gitea](https://github.com/go-gitea/gitea) gives the suite a real API and database for checks that need to inspect more than the page.

## What the suite covers

| Target | Examples |
| --- | --- |
| SauceDemo | Valid, invalid and locked-out logins, logout, product sorting, cart isolation and persistence, checkout cancellation, required fields and a two-item order |
| Gitea | API-created repositories, a browser-submitted issue checked through the API, an intercepted submission that returns HTTP 503, collaborator permissions, issue storage in SQLite, a visual comparison and a small axe check |

I chose Gitea because the official [Docker image](https://docs.gitea.com/1.25/installation/install-with-docker/) runs the web app, REST API and SQLite in one service. Repositories have permissions that can be checked both in the UI and through the API. The pinned app version also gives the visual and database tests something stable to run against.

## How the tests are organized

- [SauceDemo scenarios](tests/e2e/) use [page objects](tests/pages/) for locators and actions. The [checkout validator](tests/validators/ui.py) works with `Decimal`. It uses the prices from the cart to calculate the subtotal, the demo's 8% tax rounded to cents, and the total. The rate comes from the published checkout calculation. [SauceDemo tax calculation](https://github.com/saucelabs/sample-app-web/blob/53e742c15295d1463c39ad92bb00b817691f0f00/src/utils/orderCalculations.js)
- [Gitea scenarios](tests/gitea/) use Playwright's request context to create repositories, manage collaborators and read back issues. [The browser-to-API test](tests/gitea/test_issues.py) checks the fields submitted by the form, the server response and the issue saved by Gitea.
- [Fixtures](tests/conftest.py) keep authentication state in memory. Each test gets a new browser context. Gitea workers register their own accounts and create a private repository per test. The repository is deleted at teardown.
- [Diagnostics](tests/support/diagnostics.py) save masked screenshots and action traces for browser failures. The unit tests cover money parsing and the filtering used for reports and traces.

## Run the tests

Use Python 3.12 in a virtual environment. Install the tools and browser engines from the repo root.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium firefox webkit
python -m pytest -m smoke
```

A fresh Linux host may also need `python -m playwright install --with-deps`. Chromium is the default. Pass `--browser` once per engine. The native runner also supports `--headed`.

```sh
python -m pytest tests/e2e --browser chromium --browser firefox --browser webkit -n 2
python -m pytest tests/e2e/test_checkout.py --browser firefox --headed
python -m pytest -m "regression and not gitea" -n 2
```

SauceDemo publishes its demo accounts on the login page. For a custom deployment, copy [.env.example](.env.example) to `.env`, set `SAUCEDEMO_BASE_URL` and fill in the three login values. `--base-url` overrides the URL. The optional `CHECKOUT_*` settings take synthetic customer data. Use `--gitea-url` or `GITEA_BASE_URL` for a disposable Gitea instance and `GITEA_DB_PATH` if the SQLite file is available to the runner.

### Docker

With Docker Compose and Python 3 installed, run smoke tests against the hosted demo.

```sh
python3 scripts/run_docker.py -- --browser chromium -m smoke
```

For the full Chromium run, start the disposable server first. The runner mounts its SQLite volume read-only.

```sh
docker compose up -d --wait --wait-timeout 90 gitea
python3 scripts/run_docker.py -- --browser chromium -n 2
docker compose down --volumes
```

The Gitea server is also available on `http://localhost:3310` while it runs. To run just its API and browser scenarios directly, use `python -m pytest tests/gitea --gitea-url http://localhost:3310 -n 2`. The database and visual checks require the Compose runner by default. The image builds all three engines unless `PLAYWRIGHT_BROWSERS` is set to a single engine. For example, run `PLAYWRIGHT_BROWSERS=chromium python3 scripts/run_docker.py -- -m smoke` in a POSIX shell.

## Reports and CI

Local runs save HTML and JUnit XML under `artifacts/`. The Docker runner copies reports into a separate directory under `artifacts/docker/` before removing the test container, including when pytest fails. Open a saved trace with `python -m playwright show-trace path/to/trace.zip`.

[GitHub Actions](.github/workflows/ci.yml) checks Ruff formatting and linting, dependency compatibility and test collection. A Linux browser matrix runs smoke on pull requests, pushes to main and manual runs. The wider Chromium job runs on pushes to main or when `regression` is selected in the manual workflow. Each browser job has a time limit and uploads its reports even when a test fails. The workflow uses public demo accounts and generated Gitea accounts.

**Passing run**

![HTML summary from a completed run](docs/report-summary.png)

**Failure report**

![HTML report with a failed assertion and its traceback](docs/report-failure.png)

The failure example is from an intentional assertion failure used to verify report retention.

## Keeping failures useful

Playwright waits for UI conditions and the specific network response that a test needs. Tests use independent carts and repos, so they can run in any order. There are no fixed sleeps or test retries. Availability and behavior of the public demo can still change. Linux Docker is the reference cross-browser environment. In local verification, native Windows Firefox sometimes reported a navigation error on the hosted demo.

Authentication setup stays outside trace capture. The login tests save a masked screenshot on failure. The browser diagnostic archives keep the action timeline and stack locations. Screenshots mask form values and login details. Reports redact known credentials, and the traces omit screen and DOM snapshots, network records and action arguments. API-only failures use the text reports. Use synthetic data and a disposable server with this suite.

The Gitea visual baseline is for Linux Chromium at the viewport and color scheme set in its fixture. To review a new baseline, run `python3 scripts/run_docker.py -- --browser chromium -m visual --update-visual` with Gitea running and inspect the candidate in the copied artifacts. The axe test checks a few rules on the issue form controls. The database query targets the schema of the pinned SQLite deployment. Gitea keeps generated accounts until the disposable volume is removed.
