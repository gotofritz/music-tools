"""The browser tests reach the app at all."""

from playwright.sync_api import Page, expect


def test_e2e_the_studio_of_the_generated_set_opens(page: Page, base_url: str, studio_set: int):
    page.goto(f"{base_url}/studio/{studio_set}")

    expect(page.locator("h1")).to_contain_text("le freak")
    assert page.locator("#markers-list .marker-row").count() == 500
