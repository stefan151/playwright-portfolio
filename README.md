# SauceDemo tests with Playwright

I use [SauceDemo](https://www.saucedemo.com/) to test a small shopping flow with Python, pytest, and Playwright. Sauce Labs hosts the demo and puts the test credentials right on the login page. The [app source](https://github.com/saucelabs/sample-app-web) is available under the MIT license.

## What I test

- A standard user can reach the catalog and a locked-out user sees an error.
- Removing the last item empties the cart.
- Checkout requires a postal code.
- A customer can buy two products and see an order confirmation. Before placing the order I check that the subtotal matches the prices from the cart and that the total includes tax.

## Run the tests

With a Python 3.12 virtual environment active, run these commands from the repo root. The tests use the live demo, so setup takes Python, Chromium, and an internet connection.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest
```

For a quick run, use `python -m pytest -m smoke`. Add `--headed` to watch the browser. The demo URL is set in [pytest.ini](pytest.ini) and can be overridden with `--base-url`.

## Where to look

- [Tests](tests/e2e/) read in the order a shopper would use the site.
- [Page objects](tests/pages/) hold the locators and browser actions.
- The [checkout validator](tests/validators/ui.py) checks the order totals with `Decimal` so price comparisons stay exact.
- [Fixtures](tests/conftest.py) handle opening the app and logging in when a test needs it. Playwright starts each test in a fresh browser context, so the cart starts empty.

Open `artifacts/report.html` for the test results. Failed tests keep a screenshot and a Playwright trace under `artifacts/playwright/`. The [GitHub Actions workflow](.github/workflows/ci.yml) runs the same suite and uploads the reports.
