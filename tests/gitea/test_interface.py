import io
import os
from pathlib import Path

import pytest
from axe_playwright_python.sync_playwright import Axe  # type: ignore[import-untyped]
from PIL import Image, ImageChops
from playwright.sync_api import expect

from tests.gitea.issues import IssuePage

pytestmark = [pytest.mark.regression, pytest.mark.gitea]
BASELINE = Path(__file__).with_name("baselines") / "new-issue.png"


def test_key_issue_controls_have_accessible_names(issues: IssuePage) -> None:
    issues.open_form()
    expect(issues.body).to_be_visible()
    expect(issues.title).to_be_visible()
    expect(issues.submit_button).to_be_visible()
    result = Axe().run(
        issues.page,
        context=[
            "#new-issue input[name=title]",
            "#new-issue textarea[name=content]",
            "#new-issue button[type=submit]",
        ],
        options={
            "runOnly": {
                "type": "rule",
                "values": ["label", "button-name", "aria-valid-attr-value"],
            },
            "resultTypes": ["violations"],
        },
    )

    assert result.violations_count == 0, result.generate_report()


@pytest.mark.visual
def test_new_issue_form_matches_baseline(
    issues: IssuePage, browser_name: str, output_path: str, pytestconfig: pytest.Config
) -> None:
    if browser_name != "chromium" or os.getenv("GITEA_VISUAL") != "1":
        pytest.skip("The baseline is for Chromium in the Linux test image.")

    issues.open_form()
    expect(issues.body).to_be_visible()
    issues.page.evaluate("document.fonts.ready.then(() => null)")
    form = issues.page.locator("#new-issue")
    screenshot = form.screenshot(
        animations="disabled", caret="hide", mask=[form.locator("img")], mask_color="#ddd"
    )
    directory = Path(output_path)
    if pytestconfig.getoption("--update-visual"):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / BASELINE.name).write_bytes(screenshot)
        return

    with Image.open(io.BytesIO(screenshot)) as rendered, Image.open(BASELINE) as reference:
        if rendered.size == reference.size:
            diff = ImageChops.difference(rendered.convert("RGB"), reference.convert("RGB"))
            red, green, blue = diff.split()
            changed = ImageChops.lighter(ImageChops.lighter(red, green), blue)
            mismatch = sum(changed.histogram()[25:]) / (rendered.width * rendered.height)
            if mismatch <= 0.002:
                return
            directory.mkdir(parents=True, exist_ok=True)
            diff.save(directory / "visual-diff.png")
            reason = f"{mismatch:.2%} of pixels changed"
        else:
            reason = f"image size changed from {reference.size} to {rendered.size}"

    directory.mkdir(parents=True, exist_ok=True)
    (directory / "actual.png").write_bytes(screenshot)
    pytest.fail(reason)
