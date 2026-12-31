"""Verify client-side navigation in the real Control Plane behind simulated HA Ingress."""

from playwright.sync_api import sync_playwright


def check_ingress(origin, ui_key):
    base = origin + "/api/hassio_ingress/test-session"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(locale="en-US")
        failures = []

        def observe(response):
            if response.url.startswith(origin) and not response.url.startswith(base + "/"):
                failures.append(("outside Ingress", response.url))
            elif response.status >= 400 and response.status != 401:
                failures.append((response.status, response.url))

        page.on("response", observe)
        page.on("pageerror", lambda error: failures.append(str(error)))
        assert page.request.get(base + "/api/health").ok
        assert page.request.get(base + "/api/banks").status == 401
        page.goto(base + "/")
        page.locator("input[type=password]").fill(ui_key)
        page.keyboard.press("Enter")
        bank = base + "/banks/release-check"
        page.locator('a[href$="/banks/release-check"]').first.click()
        page.wait_for_url(bank)
        page.locator('a[href*="view=documents"]').first.click()
        page.wait_for_url(bank + "?view=documents")
        page.reload()
        page.get_by_text("release-note", exact=False).first.wait_for()
        assert page.request.get(base + "/api/banks").ok
        browser.close()
        assert not failures, failures[:5]
        print("Ingress login, bank navigation, document list and reload passed")
