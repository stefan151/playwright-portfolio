from base64 import b64decode
from pathlib import Path
from unittest.mock import Mock

import pytest

from diagnostics import failure_screenshots, scrub_report

pytestmark = pytest.mark.regression


def test_redaction_keeps_traceback_and_captured_output(tmp_path: Path):
    report = pytest.TestReport(
        "test_case",
        (str(tmp_path / "test_case.py"), 1, "test_case"),
        {},
        "failed",
        "test_case.py:2: AssertionError: private-value",
        "call",
        sections=[("Captured log", "credential=private-value")],
    )

    scrub_report(report, {"private-value"})

    assert report.longreprtext == "test_case.py:2: AssertionError: [redacted]"
    assert report.sections == [("Captured log", "credential=[redacted]")]


def test_failure_image_is_embedded_without_saving_a_file():
    page = Mock()
    page.screenshot.return_value = b"sample screenshot"
    browser = Mock(contexts=[Mock(pages=[page])])

    (image,) = failure_screenshots(browser, {"private-value"})

    assert image["mime_type"] == "image/png"
    assert b64decode(image["content"]) == b"sample screenshot"
    options = page.screenshot.call_args.kwargs
    assert "path" not in options
    assert page.get_by_text("private-value", exact=True) in options["mask"]
