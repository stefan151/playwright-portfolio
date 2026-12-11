import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from playwright.sync_api import BrowserContext, Error

log = logging.getLogger(__name__)
FAILED = pytest.StashKey[bool]()
SECRETS = pytest.StashKey[set[str]]()
MASK = (
    "input:not([type=submit]):not([type=button]), textarea, [contenteditable],"
    " [data-test=login-credentials-container]"
)

# The timeline can describe an action without its arguments or returned data.
TRACE_FIELDS = {
    "context-options": (
        "version",
        "origin",
        "browserName",
        "playwrightVersion",
        "platform",
        "wallTime",
        "monotonicTime",
        "sdkLanguage",
        "testIdAttributeName",
    ),
    "before": ("callId", "startTime", "class", "method", "pageId", "parentId", "stepId"),
    "after": ("callId", "endTime", "pageId"),
    "input": ("callId", "point", "box"),
}


def remember_secrets(config: pytest.Config, *values: str) -> None:
    config.stash.setdefault(SECRETS, set()).update(filter(None, values))


def scrub_report(report: pytest.TestReport, secrets: set[str]) -> None:
    def scrub(text: str) -> str:
        for secret in sorted(secrets, key=len, reverse=True):
            text = text.replace(secret, "[redacted]")
        return text

    if report.longrepr:
        original = str(report.longrepr)
        redacted = scrub(original)
        if original != redacted:
            report.longrepr = redacted
    report.sections = [(name, scrub(contents)) for name, contents in report.sections]


def write_action_trace(raw: Path, destination: Path) -> None:
    """Keep the timing and action list. Drop DOM, network and typed values."""
    with ZipFile(raw) as source, ZipFile(destination, "w", ZIP_DEFLATED) as clean:
        for name in source.namelist():
            if name.endswith(".trace") and "/" not in name:
                events = (json.loads(line) for line in source.read(name).splitlines())
                safe = [
                    {"type": event["type"], **{key: event[key] for key in fields if key in event}}
                    for event in events
                    if (fields := TRACE_FIELDS.get(event["type"])) is not None
                ]
                for event in safe:
                    if event["type"] == "context-options":
                        event["options"] = {}
                    elif event["type"] == "before":
                        event["params"] = {}
                clean.writestr(name, "\n".join(map(json.dumps, safe)) + "\n")
                clean.writestr(name.removesuffix(".trace") + ".network", "")
            elif name.endswith(".stacks") and "/" not in name:
                clean.writestr(name, source.read(name))


def finish_context(
    context: BrowserContext, directory: Path, *, failed: bool, tracing: bool, sensitive: set[str]
) -> None:
    if not failed:
        if tracing:
            context.tracing.stop()
        return

    directory.mkdir(parents=True, exist_ok=True)
    for index, page in enumerate(context.pages, start=1):
        try:
            page.screenshot(
                path=directory / f"page-{index}.png",
                animations="disabled",
                caret="hide",
                mask=[
                    page.locator(MASK),
                    *(page.get_by_text(value, exact=True) for value in sensitive),
                ],
                mask_color="#222",
                timeout=3_000,
            )
        except Error:
            log.warning("artifact=screenshot status=unavailable page=%d", index)

    if tracing:
        # The raw archive stays in a private temporary directory during filtering.
        with TemporaryDirectory(prefix="playwright-trace-") as temp:
            raw = Path(temp) / "raw.zip"
            context.tracing.stop(path=raw)
            write_action_trace(raw, directory / "trace.zip")
