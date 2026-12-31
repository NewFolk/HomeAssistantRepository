"""Verify client-side navigation in the real Control Plane behind simulated HA Ingress."""

from playwright.sync_api import sync_playwright


def check_ingress(origin, ui_key):
    prefix = "/api/hassio_ingress/test-session"
    base = origin + prefix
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
        assert page.request.post(base + "/api/auth/login", data={"key": "invalid"}).status == 401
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
        cookies = [c for c in page.context.cookies() if c["name"] == "hindsight_cp_access"]
        assert len(cookies) == 1 and cookies[0]["httpOnly"] and cookies[0]["path"] == prefix + "/"
        assert page.request.post(base + "/api/auth/logout").ok
        assert page.request.get(base + "/api/banks").status == 401
        page.reload()
        page.locator("input[type=password]").wait_for()
        browser.close()
        assert not failures, failures[:5]
        print("Ingress login, bank navigation, document list, reload, cookie scope and logout passed", flush=True)
