import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from tests.support.diagnostics import scrub_report, write_action_trace

pytestmark = pytest.mark.regression


def test_trace_keeps_action_timing_without_the_recorded_data(tmp_path: Path) -> None:
    raw = tmp_path / "raw.zip"
    filtered = tmp_path / "trace.zip"
    events = [
        {"type": "context-options", "options": {"headers": "private-data"}},
        {
            "type": "before",
            "callId": "1",
            "method": "fill",
            "startTime": 2,
            "params": {"value": "private-data"},
        },
        {"type": "after", "callId": "1", "endTime": 4, "result": "private-data"},
        {"type": "log", "message": "private-data"},
    ]
    with ZipFile(raw, "w") as archive:
        archive.writestr("trace.trace", "\n".join(map(json.dumps, events)))
        archive.writestr("trace.network", "private-data")
        archive.writestr("resources/snapshot", "private-data")

    write_action_trace(raw, filtered)

    with ZipFile(filtered) as archive:
        assert set(archive.namelist()) == {"trace.trace", "trace.network"}
        lines = [json.loads(line) for line in archive.read("trace.trace").splitlines()]
        assert lines[1] == {
            "type": "before",
            "callId": "1",
            "method": "fill",
            "startTime": 2,
            "params": {},
        }
        assert lines[2]["endTime"] == 4
        assert all(b"private-data" not in archive.read(name) for name in archive.namelist())


def test_redaction_keeps_traceback_and_captured_output(tmp_path: Path) -> None:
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
