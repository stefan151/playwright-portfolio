FROM python:3.12-slim-bookworm

WORKDIR /suite
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install --with-deps --only-shell
COPY pytest.ini .
COPY tests/ tests/

ENTRYPOINT ["python", "-m", "pytest"]
CMD ["--browser", "chromium", "--browser", "firefox", "--browser", "webkit"]
