"""Run against an empty, disposable local test server on port 8139."""

from playwright.sync_api import sync_playwright
import os

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("BROWSER_BIN"))
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(4000)
    page.goto("http://127.0.0.1:8139")
    page.click("#demo")
    page.wait_for_selector("input[name=actor]")
    page.fill("[name=actor]", "Test")
    page.click("button[value=Approved]")
    page.wait_for_selector("#toast:visible")
    assert "owner" in page.inner_text("#toast")
    page.fill("[name=owner]", "Mira Chen")
    page.click("button[value=Approved]")
    page.wait_for_selector("text=Approved locally")
    page.locator(".item").nth(1).click()
    page.fill("[name=actor]", "Test")
    page.fill("[name=note]", "Please use ISO date")
    page.click("button[value=Rejected]")
    page.wait_for_selector("#detail .Rejected")
    page.click("#open")
    page.set_input_files(
        "#file", dict(name="demo.txt", mimeType="text/plain", buffer=b"Project: Test")
    )
    page.click("#upload .primary")
    page.wait_for_selector('h2:text("demo.txt")')
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth<=390")
    assert not errors, errors
    print("Chromium review, validation, rejection, upload and mobile width passed")
    browser.close()
