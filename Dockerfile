FROM python:3.12-slim-bookworm

ARG PLAYWRIGHT_BROWSERS="chromium firefox webkit"
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
WORKDIR /suite

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install --with-deps --only-shell $PLAYWRIGHT_BROWSERS \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home tester \
    && chown tester:tester /suite

COPY pytest.ini pyproject.toml ./
COPY conftest.py diagnostics.py settings.py ./
COPY pages/ pages/
COPY validators/ validators/
COPY tests/ tests/

USER tester
ENTRYPOINT ["python", "-m", "pytest"]
