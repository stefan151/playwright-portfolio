import logging
from base64 import b64encode

import pytest
from playwright.sync_api import Browser, Error
from pytest_html import extras  # type: ignore[import-untyped]

log = logging.getLogger(__name__)
SECRETS = pytest.StashKey[set[str]]()
MASK = (
    "input:not([type=submit]):not([type=button]), textarea, [contenteditable],"
    " [data-test=login-credentials-container]"
)


def remember_secrets(config: pytest.Config, *values: str):
    config.stash.setdefault(SECRETS, set()).update(filter(None, values))


def scrub_report(report: pytest.TestReport, secrets: set[str]):
    def scrub(text: str):
        for secret in sorted(secrets, key=len, reverse=True):
            text = text.replace(secret, "[redacted]")
        return text

    if report.longrepr:
        original = str(report.longrepr)
        redacted = scrub(original)
        if original != redacted:
            report.longrepr = redacted
    report.sections = [(name, scrub(contents)) for name, contents in report.sections]


def failure_screenshots(browser: Browser, secrets: set[str]):
    """Capture open pages before pytest closes the browser contexts."""
    images = []
    for context in browser.contexts:
        for page in context.pages:
            try:
                png = page.screenshot(
                    animations="disabled",
                    caret="hide",
                    mask=[
                        page.locator(MASK),
                        *(page.get_by_text(value, exact=True) for value in secrets),
                    ],
                    mask_color="#222",
                    timeout=3_000,
                )
                images.append(extras.png(b64encode(png).decode("ascii"), name="Failure screenshot"))
            except Error:
                log.warning("event=screenshot_unavailable")
    return images
