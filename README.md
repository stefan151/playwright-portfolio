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
scripts/run_docker.py      Run pytest in Docker and copy out the HTML report
conftest.py                Shared fixtures, browser contexts and failure handling
settings.py                Demo accounts and customer data
diagnostics.py             Mask screenshots and redact sensitive text
pages/                     Locators and actions for each screen
validators/                Price, tax and order total checks
tests/
├── e2e/                   Shopper journeys in the browser
└── unit/                  Money and reporting checks without a browser
artifacts/report.html      Latest run, ignored by Git
```

**[Checkout](tests/e2e/test_checkout.py)** · Add two products → remember the cheaper price → remove the other product → check the remaining item and totals. The [validator](validators/ui.py) uses Decimal and the [shop’s 8% tax rule](https://github.com/saucelabs/sample-app-web/blob/53e742c15295d1463c39ad92bb00b817691f0f00/src/utils/orderCalculations.js), rounded to cents.

Each browser test starts in a fresh session. The [login fixture](conftest.py) opens the sign-in page. Tests that ask for `catalog` also sign in and wait for the Products heading. The cart isolation test signs in twice with the same account and checks that the second cart is empty.

The [unit tests](tests/unit/) check price parsing, tax rounding and redaction of sensitive values in failure messages. Run them with `python -m pytest tests/unit` without visiting the shop.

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
| `--base-url` | Override the shop URL. | pytest-playwright and the [base_url fixture](conftest.py) |
| `--html` | Choose a different report path for a native run. | [pytest.ini](pytest.ini) under `addopts` |

Run `python -m pytest --help` for all flags. Edit `addopts` for persistent defaults. URL flags take precedence over shell variables, then the local `.env` file.

SauceDemo publishes its demo accounts on the login page. For a custom deployment, copy [.env.example](.env.example) to `.env`, set `SAUCEDEMO_BASE_URL` and fill in the three login values. `--base-url` overrides the URL. The optional `CHECKOUT_*` settings take synthetic customer data.

### Docker

With Docker Compose and Python 3 installed, run a quick smoke check or the full suite. The runner builds the image, runs pytest and copies the HTML report out before removing the container.

```sh
python scripts/run_docker.py -- --browser firefox -m smoke
python scripts/run_docker.py -- --browser chromium -n 2
```

Everything after `--` goes to pytest.

In [Compose](compose.yaml), the [image](Dockerfile) installs all three engines unless `PLAYWRIGHT_BROWSERS` is set to a single engine. For example, run `PLAYWRIGHT_BROWSERS=chromium python scripts/run_docker.py -- -m smoke` in a POSIX shell.

## Reports and CI

Open `artifacts/report.html` after a local or Docker run. Each run replaces that file. Expand a failed browser test to see the assertion and a masked screenshot of each open page. The images are embedded, so you can open the report offline. Failures before a page opens and unit test failures have text only.

```text
Pull request, main push or manual run
  └─ Quality (5 min) → dependencies, Ruff, mypy, test collection
      ├─ Every run → smoke in Chromium, Firefox and WebKit (15 min each)
      └─ Main push or manual regression → full Chromium suite (20 min)
```

Times are job limits. The two branches run independently after quality passes. Each browser job uploads one HTML report even on test failure. No private credentials are needed.

In [Actions](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml), choose **Run workflow → suite → smoke or regression**. Edit [ci.yml](.github/workflows/ci.yml) to change triggers (`on`), engines (`smoke.strategy.matrix.browser`), workers (`-n`) or full-suite conditions (`regression.if`). For local quality checks, install `requirements-dev.txt` and run the commands under `quality.steps`. [pyproject.toml](pyproject.toml) holds the Ruff and mypy rules.

**Passing run**

![HTML summary from a completed run](docs/report-summary.png)

**Failure report**

![HTML report with a failed assertion and its traceback](docs/report-failure.png)

The failure example is from an intentional assertion failure used to verify the embedded screenshot.

## Keeping failures useful

Playwright waits for visible UI changes. There are no fixed sleeps or test retries. Availability and behavior of the public demo can still change. Linux Docker is the reference cross-browser environment. In local verification, native Windows Firefox sometimes reported a navigation error on the hosted demo.

Form fields and published login details are masked in screenshots. The report filters known credentials from failure messages. Use synthetic checkout data.
