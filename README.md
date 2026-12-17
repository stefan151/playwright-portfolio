# Playwright automation portfolio

[![Playwright tests](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml)

[SauceDemo](https://www.saucedemo.com/) makes it easy to see the browser suite in action, and Sauce Labs publishes the [app source](https://github.com/saucelabs/sample-app-web). [Gitea](https://github.com/go-gitea/gitea) gives the suite a real API and database for checks that need to inspect more than the page.

## What the suite covers

| Target | Examples |
| --- | --- |
| SauceDemo | Valid, invalid and locked-out logins, logout, product sorting, cart isolation and persistence, checkout cancellation, required fields and a two-item order |
| Gitea | API-created repositories, a browser-submitted issue checked through the API, an intercepted submission that returns HTTP 503, collaborator permissions, issue storage in SQLite, a visual comparison and a small axe check |

I chose Gitea because the official [Docker image](https://docs.gitea.com/1.25/installation/install-with-docker/) runs the web app, REST API and SQLite in one service. Repositories have permissions that can be checked both in the UI and through the API. The pinned app version also gives the visual and database tests something stable to run against.

## Project map

```text
.github/workflows/ci.yml   When to run, which browsers and what to upload
docs/                      Screenshots from actual reports
scripts/run_docker.py      Build the runner, run pytest, copy reports, clean up
tests/
├── conftest.py            Shared fixtures, browser contexts and custom flags
├── settings.py            Environment variables and checkout data
├── e2e/                   SauceDemo scenarios
├── pages/                 SauceDemo locators and actions
├── validators/            Price, tax and total checks
├── gitea/                 API helpers, fixtures, issue page and tests
│   └── baselines/         Reference screenshot for the issue form
├── support/               Mask screenshots and filter traces and reports
└── unit/                  Check money and diagnostics without opening a browser
artifacts/                 Generated reports and failure files (ignored by Git)
```

**[Checkout](tests/e2e/test_checkout.py)** · Add two products → remember the cheaper price → remove the other product → check the remaining item and totals. The [validator](tests/validators/ui.py) uses Decimal and the [shop’s 8% tax rule](https://github.com/saucelabs/sample-app-web/blob/53e742c15295d1463c39ad92bb00b817691f0f00/src/utils/orderCalculations.js), rounded to cents.

**[Gitea](tests/gitea/test_issues.py)** · Create a private repo by API → submit an issue in the browser → check the request and response → read the saved issue by API → delete the repo. Each worker has its own accounts. Both suites reuse login state in memory and open a fresh context per browser test.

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
python -m pytest -m "regression and not gitea" -n 2
```

### Where to change a run

| Option | What it changes | Where it comes from |
| --- | --- | --- |
| `--browser firefox`, `--headed` | Engine and visible window. Defaults to headless Chromium. | pytest-playwright |
| `-m smoke`, `-m regression`, `-m gitea`, `-m visual` | Select marked tests. Omit the filter for all groups. | Decorators on tests, registered in [pytest.ini](pytest.ini) |
| `-k removed`, `-x`, `--collect-only -q` | Match names, stop on first failure or list selected tests. | pytest |
| `-n 2`, `-n auto`, `-n 0` | Two workers, automatic count or serial execution. | pytest-xdist |
| `--base-url`, `--gitea-url`, `--update-visual` | Choose hosts or write a candidate screenshot. | pytest-base-url and [fixtures](tests/conftest.py) |
| `--html`, `--junitxml`, `--output` | Report paths and browser output directory. | [pytest.ini](pytest.ini) under `addopts` |

Run `python -m pytest --help` for all flags. Edit `addopts` for persistent defaults. URL flags take precedence over shell variables, then the local `.env` file.

SauceDemo publishes its demo accounts on the login page. For a custom deployment, copy [.env.example](.env.example) to `.env`, set `SAUCEDEMO_BASE_URL` and fill in the three login values. `--base-url` overrides the URL. The optional `CHECKOUT_*` settings take synthetic customer data. Use `--gitea-url` or `GITEA_BASE_URL` for a disposable Gitea instance and `GITEA_DB_PATH` if the SQLite file is available to the runner.

### Docker

With Docker Compose and Python 3 installed, run smoke against the hosted demo. Use `python` if that’s your Python 3 command. Before `--`, the script accepts `--artifacts PATH` for the destination. Everything after it goes to pytest.

```sh
python3 scripts/run_docker.py -- --browser chromium -m smoke
```

For the full Chromium run, start the disposable server first. The runner mounts its SQLite volume read-only.

```sh
docker compose up -d --wait --wait-timeout 90 gitea
python3 scripts/run_docker.py -- --browser chromium -n 2
docker compose down --volumes
```

The Gitea server is also available on `http://localhost:3310` while it runs. To run just its API and browser scenarios directly, use `python -m pytest tests/gitea --gitea-url http://localhost:3310 -n 2`. The database and visual checks require the Compose runner by default. In [Compose](compose.yaml), the [image](Dockerfile) installs all three engines unless `PLAYWRIGHT_BROWSERS` is set to a single engine. For example, run `PLAYWRIGHT_BROWSERS=chromium python3 scripts/run_docker.py -- -m smoke` in a POSIX shell.

## Reports and CI

Local runs save HTML and JUnit XML under `artifacts/`. The Docker runner copies reports into a separate directory under `artifacts/docker/` before removing the test container, including when pytest fails. Open a saved trace with `python -m playwright show-trace path/to/trace.zip`.

```text
Pull request, main push or manual run
  └─ Quality (5 min) → dependencies, Ruff, strict mypy, test collection
      ├─ Every run → smoke in Chromium, Firefox and WebKit (15 min each)
      └─ Main push or manual regression → Gitea + full Chromium suite (20 min)
```

Times are job limits. The two branches run independently after quality passes. Each browser job uploads reports even on test failure. No private credentials are needed.

In [Actions](https://github.com/stefan151/playwright-portfolio/actions/workflows/ci.yml), choose **Run workflow → suite → smoke or regression**. Edit [ci.yml](.github/workflows/ci.yml) to change triggers (`on`), engines (`smoke.strategy.matrix.browser`), workers (`-n`) or full-suite conditions (`regression.if`). For local quality checks, install `requirements-dev.txt` and run the commands under `quality.steps`. [pyproject.toml](pyproject.toml) holds the Ruff and mypy rules.

**Passing run**

![HTML summary from a completed run](docs/report-summary.png)

**Failure report**

![HTML report with a failed assertion and its traceback](docs/report-failure.png)

The failure example is from an intentional assertion failure used to verify report retention.

## Keeping failures useful

Playwright waits for UI conditions and the specific network response that a test needs. Tests use independent carts and repos, so they can run in any order. There are no fixed sleeps or test retries. Availability and behavior of the public demo can still change. Linux Docker is the reference cross-browser environment. In local verification, native Windows Firefox sometimes reported a navigation error on the hosted demo.

Authentication setup stays outside trace capture. The login tests save a masked screenshot on failure. The browser diagnostic archives keep the action timeline and stack locations. Screenshots mask form values and login details. Reports redact known credentials, and the traces omit screen and DOM snapshots, network records and action arguments. API-only failures use the text reports. Use synthetic data and a disposable server with this suite.

The Gitea visual baseline is for Linux Chromium at the viewport and color scheme set in its fixture. To review a new baseline, run `python3 scripts/run_docker.py -- --browser chromium -m visual --update-visual` with Gitea running and inspect the candidate in the copied artifacts. The axe test checks a few rules on the issue form controls. The database query targets the schema of the pinned SQLite deployment. Gitea keeps generated accounts until the disposable volume is removed.
