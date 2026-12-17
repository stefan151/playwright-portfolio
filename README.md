# Playwright tests for SauceDemo

[![Playwright tests](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml)

These tests follow a shopper through [SauceDemo](https://www.saucedemo.com/), from signing in to placing an order. The suite runs against the public demo. You need internet access, but no account or local server.

## What the suite covers

| Area | What the tests check |
| --- | --- |
| [Login](tests/e2e/test_login.py) | Successful sign-in, incorrect passwords, locked accounts and access after logout |
| [Catalog](tests/e2e/test_catalog.py) | Sorting by name and price keeps every product in the list |
| [Cart](tests/e2e/test_cart.py) | Removing items, refreshing the page, returning from inventory and keeping carts separate |
| [Checkout](tests/e2e/test_checkout.py) | Buying two items, required fields, cancellation and totals after removing an item |

## Project map

```text
.github/workflows/ci.yml   When to run, which browsers and what to upload
docs/                      Screenshots from actual reports
scripts/run_docker.py      Build the runner, run pytest, copy reports, clean up
tests/
├── conftest.py            Shared fixtures, browser contexts and failure hooks
├── settings.py            Environment variables and checkout data
├── e2e/                   SauceDemo scenarios
├── pages/                 SauceDemo locators and actions
├── validators/            Price, tax and total checks
├── support/               Mask screenshots and filter traces and reports
└── unit/                  Check money and diagnostics without opening a browser
artifacts/                 Generated reports and failure files (ignored by Git)
```

**[Checkout](tests/e2e/test_checkout.py)** · Add two products → remember the cheaper price → remove the other product → check the remaining item and totals. The [validator](tests/validators/ui.py) uses Decimal and the [shop’s 8% tax rule](https://github.com/saucelabs/sample-app-web/blob/53e742c15295d1463c39ad92bb00b817691f0f00/src/utils/orderCalculations.js), rounded to cents.

Login tests start on the sign-in page. Other browser tests reuse a signed-in session from memory. Each test gets a fresh browser context so changes to one cart stay in that test.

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
python -m pytest tests/e2e/test_checkout.py -k removed --browser firefox --headed
python -m pytest -m regression -n 2
```

### Where to change a run

| Option | What it changes | Where it comes from |
| --- | --- | --- |
| `--browser firefox`, `--headed` | Engine and visible window. Defaults to headless Chromium. | pytest-playwright |
| `-m smoke`, `-m regression` | Select marked tests. Omit the filter for all groups. | Decorators on tests, registered in [pytest.ini](pytest.ini) |
| `-k removed`, `-x`, `--collect-only -q` | Match names, stop on first failure or list selected tests. | pytest |
| `-n 2`, `-n auto`, `-n 0` | Two workers, automatic count or serial execution. | pytest-xdist |
| `--base-url` | Override the shop URL. | pytest-base-url and [fixtures](tests/conftest.py) |
| `--html`, `--junitxml`, `--output` | Report paths and browser output directory. | [pytest.ini](pytest.ini) under `addopts` |

Run `python -m pytest --help` for all flags. Edit `addopts` for persistent defaults. URL flags take precedence over shell variables, then the local `.env` file.

SauceDemo publishes its demo accounts on the login page. For a custom deployment, copy [.env.example](.env.example) to `.env`, set `SAUCEDEMO_BASE_URL` and fill in the three login values. `--base-url` overrides the URL. The optional `CHECKOUT_*` settings take synthetic customer data.

### Docker

With Docker Compose and Python 3 installed, run a quick smoke check or the full suite. The runner builds the image, runs pytest and copies the reports out before removing the container.

```sh
python scripts/run_docker.py -- --browser firefox -m smoke
python scripts/run_docker.py -- --browser chromium -n 2
```

Use `--artifacts PATH` before `--` to choose the destination. Everything after `--` goes to pytest.

In [Compose](compose.yaml), the [image](Dockerfile) installs all three engines unless `PLAYWRIGHT_BROWSERS` is set to a single engine. For example, run `PLAYWRIGHT_BROWSERS=chromium python scripts/run_docker.py -- -m smoke` in a POSIX shell.

## Reports and CI

Local runs save HTML and JUnit XML under `artifacts/`. The Docker runner copies reports into a separate directory under `artifacts/docker/` before removing the test container, including when pytest fails. Open a saved trace with `python -m playwright show-trace path/to/trace.zip`.

```text
Pull request, main push or manual run
  └─ Quality (5 min) → dependencies, Ruff, strict mypy, test collection
      ├─ Every run → smoke in Chromium, Firefox and WebKit (15 min each)
      └─ Main push or manual regression → full Chromium suite (20 min)
```

Times are job limits. The two branches run independently after quality passes. Each browser job uploads reports even on test failure. No private credentials are needed.

In [Actions](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml), choose **Run workflow → suite → smoke or regression**. Edit [ci.yml](.github/workflows/ci.yml) to change triggers (`on`), engines (`smoke.strategy.matrix.browser`), workers (`-n`) or full-suite conditions (`regression.if`). For local quality checks, install `requirements-dev.txt` and run the commands under `quality.steps`. [pyproject.toml](pyproject.toml) holds the Ruff and mypy rules.

**Passing run**

![HTML summary from a completed run](docs/report-summary.png)

**Failure report**

![HTML report with a failed assertion and its traceback](docs/report-failure.png)

The failure example is from an intentional assertion failure used to verify report retention.

## Keeping failures useful

Playwright waits for visible UI changes. There are no fixed sleeps or test retries. Availability and behavior of the public demo can still change. Linux Docker is the reference cross-browser environment. In local verification, native Windows Firefox sometimes reported a navigation error on the hosted demo.

Authentication setup stays outside trace capture. The login tests save a masked screenshot on failure. The browser diagnostic archives keep the action timeline and stack locations. Screenshots mask form values and login details. Reports redact known credentials, and the traces omit screen and DOM snapshots, network records and action arguments. Use synthetic checkout data.
