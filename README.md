# SauceDemo tests with Playwright

I built this suite to show how I organize browser tests in Python with pytest and Playwright. It runs against [SauceDemo](https://www.saucedemo.com/), a public shop demo hosted by Sauce Labs. The [app source](https://github.com/saucelabs/sample-app-web) is MIT-licensed.

## What I test

- A regular shopper can open the catalog, and a locked account gets an error.
- The cart is empty after the shopper removes its last item.
- Checkout requires a postal code.
- A shopper can buy two products and get an order confirmation. I check the subtotal against the prices from the cart and verify that the total includes the displayed tax.

## Where to start in the code

- [The checkout test](tests/e2e/test_checkout.py) reads in the order a shopper uses the site.
- [Page objects](tests/pages/) keep the locators next to the actions that use them. Most assertions stay in the tests.
- [The checkout validator](tests/validators/ui.py) checks the prices with `Decimal` so the comparisons are exact.
- [Fixtures](tests/conftest.py) handle the login setup. Playwright opens a fresh browser context for every test, so carts are independent.

## Running the tests

Copy [.env.example](.env.example) to `.env` and fill in the regular username, locked-out username, and shared password shown on the [demo login page](https://www.saucedemo.com/). Exporting those variables in your shell works too. Git ignores the filled-in file. [GitHub Actions](.github/workflows/ci.yml) supplies the same variables from repository secrets.

With Python 3.12 and a virtual environment active, run these commands from the repo root.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest
```

Use `python -m pytest -m smoke` for just login and checkout. Open `artifacts/report.html` for the results. If you need to see where a browser test went wrong, add `--tracing=retain-on-failure` and keep the resulting trace local because it can include what you typed.

### Docker

The container runs the tests against the same hosted shop. Use the filled-in `.env` file for this command.

```sh
docker build -t playwright-portfolio .
docker run --rm --init --shm-size=512m --env-file .env playwright-portfolio
```

The Docker run prints its results to the terminal. The image installs headless Chromium and its system dependencies.
