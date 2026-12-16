# Playwright tests for SauceDemo checkout

[![Playwright tests](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml?query=branch%3Amain)

If a shopper adds two items and removes the more expensive one, what should appear at checkout? The [checkout test](tests/e2e/test_checkout.py) saves the remaining item’s price before removal. It then checks the product name, item count, subtotal and final amount on the next screen.

**[Six Chromium tests passed in Docker](https://github.com/stefan151/playwright-portfolio/actions/runs/49801492629)** on 16 December 2026 with Python 3.12 and Playwright 1.64.0. Both smoke tests also passed in a separate local run. The smoke tests are part of the six.

## Scenarios

| Area | What the browser verifies |
| --- | --- |
| [Login](tests/e2e/test_login.py) | A standard account reaches the catalog. A locked account sees an error and stays on the login form. |
| [Cart](tests/e2e/test_cart.py) | Removing the last product clears the cart and updates the cart button’s accessible name. |
| [Checkout](tests/e2e/test_checkout.py) | A two-item order reaches confirmation. A missing postal code blocks checkout. A removed product disappears from the order and its subtotal. |

## Test design

[Fixtures](tests/conftest.py) configure Playwright to use the shop’s `data-test` attributes. Each test gets a fresh browser context. The `catalog` fixture signs in for tests that need a shopper, while login tests start on the form.

[Page objects](tests/pages/) hold locators and actions. Scenarios use Playwright’s retrying assertions for visible state. The [price validator](tests/validators/ui.py) converts cart prices to `Decimal`, sums them and checks the subtotal. It adds the displayed tax to check the final total. An incorrect tax rate could still pass if the arithmetic is consistent.

## Run locally

Use Python 3.12 in a virtual environment. From the repository root, install the dependencies and Chromium.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Copy [.env.example](.env.example) to `.env`. Fill in `SAUCEDEMO_USERNAME`, `SAUCEDEMO_LOCKED_OUT_USERNAME` and `SAUCEDEMO_PASSWORD` using the demo values published on the [SauceDemo login page](https://www.saucedemo.com/). Shell variables take precedence. Keep the filled file local.

```sh
python -m pytest -m smoke
python -m pytest
python -m pytest tests/e2e/test_checkout.py -k removed --headed
```

Open `artifacts/report.html` after a run. To inspect a browser failure, add `--tracing=retain-on-failure` and open the saved archive with `python -m playwright show-trace path/to/trace.zip`. Traces and reports can contain form values. Keep them in the ignored `artifacts/` directory.

## Docker and CI

```sh
docker build -t playwright-portfolio .
docker run --rm --init --shm-size=512m --env-file .env playwright-portfolio
```

The [image](Dockerfile) contains headless Chromium and the test suite. Both local and Docker runs need network access to the hosted demo. Docker prints results to the terminal and removes the container after the run.

[GitHub Actions](.github/workflows/ci.yml) runs the checks below on pull requests, pushes to `main` and manual runs. The Docker browser job runs on pushes to `main` and manual dispatches, with demo credentials supplied through repository secrets.

```sh
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check .
python -m mypy
python -m pytest --collect-only -q -o addopts=
```

The suite exercises the [shop](https://github.com/saucelabs/sample-app-web) through its public UI. The scenario table describes functional coverage. The runner has no instrumentation inside the hosted application.
