"""Real-browser layout checks for review pages (no PostgreSQL needed).

Pages are rendered by the app with a fake database, then laid out in a
headless browser with the real stylesheet. Skipped when Playwright or a
browser (Microsoft Edge or Playwright's Chromium) isn't available.
"""

from pathlib import Path

import pytest

from tests.conftest import FakeDatabase
from tests.test_unit import SAMPLE

CSS = (Path(__file__).resolve().parent.parent / "bitelog" / "static" / "css" / "bitelog.css")
WIDTHS = [320, 390, 820, 1440]
LONG_WORD = "y" * 600
ORDINARY = "Great broth and friendly staff, I would happily come back again."


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        for options in ({"channel": "msedge"}, {}):
            try:
                instance = playwright.chromium.launch(**options)
                break
            except sync_api.Error:
                continue
        else:
            pytest.skip("no Microsoft Edge or Playwright Chromium browser installed")
        yield instance
        instance.close()


def render(make_client, path):
    """A logged-in author's view of a page whose reviews contain long words."""
    reviews = [
        {"review_id": i, "user_id": 1, "rating": 4, "review_text": text,
         "visit_date": None, "display_name": "W" * 50, "username": "w" * 30}
        for i, text in enumerate([LONG_WORD, "https://example.com/" + "a" * 300, ORDINARY], 1)
    ]
    client = make_client(FakeDatabase(rows={
        "FROM users WHERE user_id": [{"user_id": 1, "display_name": "W" * 50}],
        "FROM restaurants r": [SAMPLE],
        "FROM reviews rv": reviews,
    }))
    with client.session_transaction() as session:
        session["user_id"] = 1
    response = client.get(path)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    link = '<link rel="stylesheet" href="/static/css/bitelog.css">'
    assert link in html
    return html.replace(link, "<style>" + CSS.read_text(encoding="utf-8") + "</style>")


@pytest.mark.parametrize("path", ["/restaurants/7", "/restaurants/7/reviews"])
@pytest.mark.parametrize("width", WIDTHS)
def test_long_review_text_never_scrolls_sideways(browser, make_client, path, width):
    page = browser.new_page(viewport={"width": width, "height": 800})
    try:
        page.set_content(render(make_client, path))
        layout = page.evaluate("""() => {
            const root = document.documentElement;
            const panel = document.querySelector('#reviews-h').closest('section');
            const edge = panel.getBoundingClientRect().right;
            const dialog = document.querySelector('#review-dialog');
            dialog.showModal();
            return {
                pageOverflow: root.scrollWidth - root.clientWidth,
                outsidePanel: [...panel.querySelectorAll('.review p')]
                    .filter(p => p.scrollWidth > p.clientWidth + 1
                                 || p.getBoundingClientRect().right > edge + 1).length,
                reviews: panel.querySelectorAll('.review').length,
                dialogOverflow: dialog.scrollWidth - dialog.clientWidth,
            };
        }""")
        assert layout["reviews"] == 3
        assert layout["pageOverflow"] <= 0, layout
        assert layout["outsidePanel"] == 0, layout
        assert layout["dialogOverflow"] <= 0, layout
    finally:
        page.close()
