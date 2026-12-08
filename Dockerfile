FROM python:3.12-slim-bookworm

ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
WORKDIR /suite

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home tester \
    && chown tester:tester /suite

COPY pytest.ini .
COPY tests/ tests/

USER tester
ENTRYPOINT ["python", "-m", "pytest"]
