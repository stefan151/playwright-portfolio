import pytest

from diagnostics import scrub_report

pytestmark = pytest.mark.regression


def test_redaction_keeps_traceback_and_captured_output():
    report = pytest.TestReport(
        nodeid="test_case",
        location=("test_case.py", 1, "test_case"),
        keywords={},
        outcome="failed",
        longrepr="test_case.py:2: AssertionError: private-value",
        when="call",
        sections=[("Captured log", "credential=private-value")],
    )

    scrub_report(report, {"private-value"})

    assert report.longreprtext == "test_case.py:2: AssertionError: [redacted]"
    assert report.sections == [("Captured log", "credential=[redacted]")]
